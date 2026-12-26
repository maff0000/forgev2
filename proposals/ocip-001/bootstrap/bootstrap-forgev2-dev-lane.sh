#!/usr/bin/env bash
# One bounded setup of a non-root ForgeV2 engine-development lane on the designated development host.
# The Product Owner runs it as root. It creates two locked accounts, one SSH key and one checkout.
# It grants nothing on GitHub, and root never reads, copies or prints a credential.
#
#   bootstrap-forgev2-dev-lane.sh COMMAND --expect-hostname H --expect-machine-id-sha256 D --base-sha S
#
#   check     preflight only; writes nothing but its lock and a temporary directory under /run
#   run       the whole setup, safe to run again. It stops only for the two acts a person must do:
#             signing Claude Code in for each account, and adding the deploy key on GitHub.
#             Exit status 3 means paused for the key.
#   rollback  archive and compare what the accounts wrote, then remove only what this script created
#
# Repository protection of main must already exist: "run" creates no key without it.
# Limits: files of the two ids are searched for only on the file systems listed in SEARCH; other mounts are
# named in the log and not searched. Rollback deletes only the two accounts with their homes and mail, the
# workspace, /srv/src if this script created it and it is empty, the accounts' temporary files and its state.
set -euo pipefail
shopt -s inherit_errexit
umask 077
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
unset GIT_DIR GIT_WORK_TREE GIT_CONFIG GIT_CONFIG_COUNT GIT_CONFIG_GLOBAL GIT_CONFIG_SYSTEM GIT_SSH GIT_SSH_COMMAND CDPATH BASH_ENV ENV
exec 3<&0 </dev/null   # only the login and the key prompt may read the operator's input

DEV=forgedev
PL=forgev2-pl
declare -A IDS=([$DEV]=52001 [$PL]=52002)
SRC=/srv/src
ROOT_DIR=$SRC/forgev2
ENGINE=/srv/forgev2
PROTECTED=("$ENGINE" /srv/forge /srv/foundry)   # read and digested, never written
EVIDENCE_TOP=/root/forgev2-evidence
EVIDENCE=$EVIDENCE_TOP/dev-lane
STATE=/var/lib/forgev2-bootstrap
SLUG=maff0000/forgev2
REPO=git@github.com:$SLUG.git
API=https://api.github.com/repos/$SLUG
CANARY=ruleset-canary
CLAUDE=/usr/local/bin/claude
SSH=/usr/bin/ssh
# GitHub's published ed25519 host key (https://api.github.com/meta).
HOSTKEY='github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl'
HOSTKEY_FP='SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU'
KEY=/home/$DEV/.ssh/id_ed25519_forgev2
KNOWN=/home/$DEV/.ssh/known_hosts_github
SSH_ARGS=("$SSH" -F /dev/null -i "$KEY" -o IdentitiesOnly=yes -o IdentityAgent=none -o BatchMode=yes
  -o StrictHostKeyChecking=yes -o "UserKnownHostsFile=$KNOWN" -o GlobalKnownHostsFile=/dev/null)
# Names that hold credentials. They are never archived; rollback destroys them with the account.
CREDENTIALS=(-name '.credentials.json*' -o -name '.claude.json*' -o -path ./.claude/backups -o -path ./.config/claude
  -o -path ./.config/gh -o -name .git-credentials -o -path ./.config/git/credentials -o -name .netrc -o -path ./.aws
  -o -path ./.gnupg -o -path ./.docker/config.json -o -name '*.pem' -o -name '*.key' -o -name .env
  -o '(' -path './.ssh/*' '!' -name '*.pub' '!' -name 'known_hosts*' ')')

LOG=
TMP=
BEFORE=
INCOMPLETE=
PAUSED=
PUB=
RULESET=

say() {
  printf '%s\n' "$*"
  if [ -n "$LOG" ]; then printf '%s %s %s\n' "$(date -u +%FT%TZ)" "$STAGE" "$*" >>"$LOG"; fi
}
die() { say "BLOCKED: $*" >&2; exit 1; }

on_exit() {
  local rc=$?
  trap - EXIT
  if [ -n "$INCOMPLETE" ] && [ "$rc" -ne 0 ]; then rm -rf --one-file-system -- "$ROOT_DIR"; say "removed the incomplete checkout"; fi
  if [ "$rc" -ne 0 ] && [ -n "$BEFORE" ] && [ "$(snapshot)" != "$BEFORE" ]; then
    say "WARNING: existing identities or a protected installation changed during this run: investigate"
  fi
  if [ -n "$TMP" ]; then rm -rf --one-file-system -- "$TMP"; fi
  exit "$rc"
}

STAGE=${1:-}
[ $# -gt 0 ] && shift
EXPECT_HOST='' EXPECT_MID='' BASE=''
while [ $# -gt 0 ]; do
  [ $# -ge 2 ] || die "missing value for $1"
  case $1 in
    --expect-hostname) EXPECT_HOST=$2 ;;
    --expect-machine-id-sha256) EXPECT_MID=$2 ;;
    --base-sha) BASE=$2 ;;
    *) die "unknown argument $1" ;;
  esac
  shift 2
done

identity() {
  [ "$(id -u)" = 0 ] || die "run as root"
  [ -n "$EXPECT_HOST" ] && [ -n "$EXPECT_MID" ] || die "expected host identity not supplied"
  [[ $BASE =~ ^[0-9a-f]{40}$ ]] || die "--base-sha must be a full commit id"
  [ "$(uname -n)" = "$EXPECT_HOST" ] || die "host name is not the designated host"
  [ "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$EXPECT_MID" ] || die "machine identity is not the designated host"
}

# --- paths ---------------------------------------------------------------------------------------
# A trusted directory: reached through no symbolic link; it and every parent owned by root and
# writable by nobody else.
trusted_dir() {
  local p=$1 mode
  [ "$(realpath -e -- "$p" 2>/dev/null || true)" = "$p" ] || die "$p is missing, or reached through a symbolic link"
  while :; do
    [ -d "$p" ] && [ ! -L "$p" ] || die "$p is not a plain directory"
    [ "$(stat -c %u -- "$p")" = 0 ] || die "$p is not owned by root"
    mode=$(stat -c %a -- "$p")
    [ $((8#$mode & 8#022)) -eq 0 ] || die "$p is writable by group or others"
    [ "$p" != / ] || break
    p=$(dirname -- "$p")
  done
}
trusted_program() {
  local p=$1 real mode
  trusted_dir "$(dirname -- "$p")"
  [ "$(stat -c %u -- "$p")" = 0 ] || die "$p is not owned by root"
  real=$(realpath -e -- "$p") || die "$p is missing"
  trusted_dir "$(dirname -- "$real")"
  mode=$(stat -c %a -- "$real")
  [ -f "$real" ] && [ -x "$real" ] && [ "$(stat -c %u -- "$real")" = 0 ] && [ $((8#$mode & 8#022)) -eq 0 ] ||
    die "$p must be a root-owned program that is not group or world writable"
}
present() { [ -e "$1" ] || [ -L "$1" ]; }
evidence_dirs() {
  local d
  for d in "$EVIDENCE_TOP" "$EVIDENCE"; do
    if ! present "$d"; then trusted_dir "$(dirname -- "$d")"; mkdir -m 0700 -- "$d"; fi
    trusted_dir "$d"
  done
  [ ! -L "$EVIDENCE/bootstrap.log" ] || die "the log is a symbolic link"
  LOG=$EVIDENCE/bootstrap.log
}

# --- host ----------------------------------------------------------------------------------------
capacity() {
  local mem avg d free used
  mem=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)
  [ "$mem" -ge $((8 * 1024 * 1024)) ] || die "less than 8 GiB memory available"
  avg=$(sed -n 's/^full .*avg300=\([0-9.]*\).*/\1/p' /proc/pressure/memory)
  [ -n "$avg" ] && awk -v a="$avg" 'BEGIN { exit !(a < 1.0) }' || die "memory pressure is high or unreadable"
  for d in /srv /home; do
    free=$(df -B1G --output=avail "$d" | tail -1 | tr -dc '0-9')
    used=$(df --output=ipcent "$d" | tail -1 | tr -dc '0-9')
    [ "$free" -ge 20 ] && [ "${used:-0}" -lt 90 ] || die "less than 20 GiB free, or 90 % of inodes used, under $d"
  done
}
preflight() {
  local c d
  for c in git ssh-keygen useradd groupadd userdel groupdel passwd runuser setsid flock pgrep ps find findmnt realpath \
    mountpoint tar xargs curl bwrap socat python3 sha256sum timeout awk sed stat df; do
    command -v "$c" >/dev/null || die "missing command $c"
  done
  for d in /etc /srv /home /root /var/lib /usr/local/bin; do trusted_dir "$d"; done
  trusted_program "$SSH"
  trusted_program "$CLAUDE"
  if [ -e /proc/sys/kernel/unprivileged_userns_clone ]; then
    [ "$(cat /proc/sys/kernel/unprivileged_userns_clone)" = 1 ] || die "unprivileged user namespaces are disabled"
  fi
  [ "$(cat /proc/sys/fs/protected_symlinks)" = 1 ] && [ "$(cat /proc/sys/fs/protected_hardlinks)" = 1 ] ||
    die "kernel link protections are disabled"
  trusted_dir "$ENGINE"
  [ "$(git -c safe.directory="$ENGINE" -C "$ENGINE" rev-parse HEAD)" = "$BASE" ] || die "installed engine is not at the base commit"
  if git config --system --get-regexp '^url\.' >/dev/null 2>&1; then die "system Git configuration rewrites URLs"; fi
  for d in "$SRC" "$EVIDENCE_TOP" "$EVIDENCE" "$STATE"; do
    if present "$d"; then trusted_dir "$d"; fi
  done
  capacity
}
# Digest of what this script must never change. Its own two accounts are left out; password files are not read.
snapshot() {
  local f d
  {
    for f in /etc/passwd /etc/group /etc/subuid /etc/subgid; do
      echo "== $f"
      if [ -f "$f" ]; then grep -Ev "^($DEV|$PL):" "$f" || true; fi
    done
    for d in "${PROTECTED[@]}"; do
      echo "== $d"
      if [ -d "$d" ]; then
        find "$d" -xdev -printf '%y %m %U %G %s %p %l\n' | sort
        find "$d" -xdev -type f -print0 | sort -z | xargs -0 -r sha256sum
      else echo absent; fi
    done
  } | sha256sum | cut -d' ' -f1
}
# The file systems searched for files of an id: those holding the system, homes, workspace and temporary
# files, where mounted separately. Any other local mount is named in the log and not searched.
SEARCH=(/ /home /srv /var /tmp /var/tmp /run /run/lock /dev/shm)
unsearched() {
  { findmnt -rn -o TARGET -t ext2,ext3,ext4,xfs,btrfs,zfs,tmpfs || true; } |
    grep -vxF -f <(printf '%s\n' "${SEARCH[@]}") | sort -u | tr '\n' ' '
}
# NUL-separated paths belonging to a numeric id, skipping the given trees and directories the id cannot enter.
owned() {
  local id=$1 m x prune=()
  shift
  for x in "$@"; do prune+=(-path "$x" -prune -o); done
  for m in "${SEARCH[@]}"; do
    [ "$m" = / ] || mountpoint -q "$m" || continue
    timeout 600 find "$m" -xdev -ignore_readdir_race "${prune[@]}" \
      '(' -type d ! -perm -001 ! -uid "$id" ! -gid "$id" -prune ')' -o '(' -uid "$id" -o -gid "$id" ')' -print0 ||
      die "could not search $m"
  done
}
# Nothing this script creates may exist already, and neither numeric id may be in use by anything.
vacancy() {
  local u id
  for u in "$DEV" "$PL"; do
    id=${IDS[$u]}
    if getent passwd "$u" >/dev/null || getent group "$u" >/dev/null; then die "account or group $u already exists and is not ours"; fi
    if present "/home/$u" || present "/var/mail/$u"; then die "/home/$u or its mail file already exists"; fi
    if getent passwd "$id" >/dev/null || getent group "$id" >/dev/null; then die "id $id is already assigned"; fi
    [ -z "$(ps -eo uid=,gid= | awk -v i="$id" '$1 == i || $2 == i')" ] || die "a running process uses id $id"
    [ -z "$({ cat /etc/subuid /etc/subgid 2>/dev/null || true; } | awk -F: -v i="$id" '$2 <= i && i < $2 + $3')" ] ||
      die "id $id lies inside a subordinate id range"
    owned "$id" >"$TMP/owned"
    [ ! -s "$TMP/owned" ] || die "files on this host already belong to id $id"
  done
  if present "$ROOT_DIR"; then die "$ROOT_DIR already exists and is not ours"; fi
  say "no file of ids ${IDS[$DEV]} and ${IDS[$PL]} found; not searched: $(unsearched || true)"
}

# --- accounts ------------------------------------------------------------------------------------
home_of() { getent passwd "$1" | cut -d: -f6; }
IN_HOME='umask 077; cd "$HOME" && exec "$@"'
# Ordinary commands run in a new session, so an account never holds the operator's terminal.
as_user() {
  local u=$1
  shift
  setsid -w runuser -u "$u" -- env -i HOME="/home/$u" USER="$u" LOGNAME="$u" PATH="$PATH" LC_ALL=C DISABLE_AUTOUPDATER=1 \
    sh -c "$IN_HOME" sh "$@" 3<&- 9>&-
}
# The interactive login gets its own pseudo-terminal.
as_user_tty() {
  local u=$1
  shift
  runuser --pty -u "$u" -- env -i HOME="/home/$u" USER="$u" LOGNAME="$u" PATH="$PATH" LC_ALL=C TERM="${TERM:-dumb}" \
    DISABLE_AUTOUPDATER=1 sh -c "$IN_HOME" sh "$@" <&3 3<&- 9>&-
}
created() { [ -f "$STATE/created" ] && grep -qxF "$1" "$STATE/created"; }
note() { created "$1" || printf '%s\n' "$1" >>"$STATE/created"; }

verify_accounts() {
  local u p s
  for u in "$DEV" "$PL"; do
    [ "$(id -u "$u")" = "${IDS[$u]}" ] && [ "$(id -g "$u")" = "${IDS[$u]}" ] || die "$u does not have its assigned ids"
    [ "$(id -Gn "$u")" = "$u" ] || die "$u has supplementary groups"
    [ "$(home_of "$u")" = "/home/$u" ] || die "$u has an unexpected home"
    [ "$(stat -c '%F %u %a' -- "/home/$u")" = "directory ${IDS[$u]} 700" ] || die "/home/$u type, owner or mode"
    [ "$(passwd -S "$u" | awk '{print $2}')" = L ] || die "$u password is not locked"
    if command -v sudo >/dev/null; then
      p=$(sudo -n -l -U "$u" 2>&1 || true)
      [[ $p == *"is not allowed to run sudo"* ]] || die "$u may run sudo"
    fi
    for p in /etc /srv /usr/local/bin "$SRC" "${PROTECTED[@]}"; do
      if [ -e "$p" ]; then as_user "$u" test ! -w "$p" || die "$u can write $p"; fi
    done
    as_user "$u" test ! -r /root || die "$u can read /root"
    for s in /run/docker.sock /run/containerd/containerd.sock; do
      if [ -e "$s" ]; then as_user "$u" sh -c '[ ! -r "$1" ] && [ ! -w "$1" ]' sh "$s" || die "$u can use $s"; fi
    done
  done
}
phase_accounts() {
  local u
  if ! present "$STATE"; then
    vacancy
    mkdir -m 0700 -- "$STATE"
    for u in "$DEV" "$PL"; do
      groupadd --gid "${IDS[$u]}" "$u"
      note "group $u"
      useradd --uid "${IDS[$u]}" --gid "${IDS[$u]}" --home-dir "/home/$u" --create-home --shell /bin/bash "$u"
      note "account $u"
      chmod 0700 "/home/$u"
      say "created $u (id ${IDS[$u]}): locked password, home 0700, no extra groups"
    done
  fi
  created "account $DEV" && created "account $PL" || die "an earlier run stopped while creating accounts: run rollback"
  verify_accounts
}
logged_in() {
  local out
  out=$(as_user "$1" "$CLAUDE" auth status --json 2>/dev/null) || return 1
  printf '%s' "$out" | python3 -I -c 'import json,sys; sys.exit(0 if json.load(sys.stdin).get("loggedIn") is True else 1)' 2>/dev/null
}
phase_login() {
  local u
  for u in "$DEV" "$PL"; do
    if ! logged_in "$u"; then
      say "A person now signs Claude Code in for $u."
      as_user_tty "$u" "$CLAUDE" auth login || die "login for $u did not complete: run again"
      logged_in "$u" || die "$u is not logged in"
    fi
    say "$u: logged in"
  done
}
# A real, no-tool start under each account. It precedes any key or checkout on every run.
phase_launch() {
  local u out
  for u in "$DEV" "$PL"; do
    out=$(as_user "$u" timeout 180 "$CLAUDE" -p 'Reply with the single word READY.' --output-format json --tools '' \
      --strict-mcp-config --no-session-persistence) || die "Claude Code did not start under $u; no key or checkout is created"
    printf '%s' "$out" | python3 -I -c 'import json,sys
d=json.load(sys.stdin); assert d.get("type")=="result" and d.get("is_error") is False and "READY" in str(d.get("result",""))' \
      2>/dev/null || die "unexpected Claude Code result under $u; no key or checkout is created"
    say "$u: Claude Code start succeeded ($(as_user "$u" "$CLAUDE" --version))"
  done
}

# --- protection, key, grant ----------------------------------------------------------------------
api() { curl -q -fsS --proto '=https' --max-time 30 -H 'Accept: application/vnd.github+json' "$API/$1"; }
phase_protection() {
  local main canary
  main=$(api rules/branches/main) || die "could not read the rules of main"
  canary=$(api "rules/branches/$CANARY") || die "could not read the rules of $CANARY"
  api "git/ref/heads/$CANARY" >/dev/null || die "branch $CANARY does not exist: apply the protection step first"
  RULESET=$(python3 -I -c '
import json, sys
need = {"update", "deletion", "non_fast_forward"}
def covering(doc):
    sets = {}
    for rule in json.loads(doc):
        sets.setdefault(rule["ruleset_id"], set()).add(rule["type"])
    return {k for k, v in sets.items() if need <= v}
both = covering(sys.argv[1]) & covering(sys.argv[2])
if not both:
    sys.exit(1)
print(min(both))
' "$main" "$canary") || die "main and $CANARY are not both under one rule set restricting updates, deletion and force pushes: apply the protection step first"
  say "rule set $RULESET covers main and $CANARY"
}
# A file of the development account is checked and read only as that account.
dev_file() {
  as_user "$DEV" sh -c '[ -f "$1" ] && [ ! -L "$1" ] && [ "$(stat -c "%U %a %h" -- "$1")" = "$2 600 1" ]' sh "$1" "$DEV" ||
    die "$1 is not a plain private file owned by $DEV with one link (private key owner or mode)"
}
key_checks() {
  as_user "$DEV" sh -c '[ ! -L .ssh ] && [ "$(stat -c "%F %U %a" .ssh)" = "directory $1 700" ]' sh "$DEV" || die ".ssh type, owner or mode"
  dev_file "$KEY"
  dev_file "$KEY.pub"
  dev_file "$KNOWN"
  [ "$(as_user "$DEV" cat -- "$KNOWN")" = "$HOSTKEY" ] || die "pinned host key file changed"
  [ "$(as_user "$DEV" ssh-keygen -lf "$KNOWN" | awk '{print $2}')" = "$HOSTKEY_FP" ] || die "host key fingerprint mismatch"
  PUB=$(as_user "$DEV" cat -- "$KEY.pub")
  [[ $PUB =~ ^ssh-ed25519\ [A-Za-z0-9+/]{68}\ forgedev-forgev2$ ]] || die "the public key file does not hold exactly the expected public key"
  [ "$(as_user "$DEV" ssh-keygen -y -f "$KEY" | cut -d' ' -f1,2)" = "$(cut -d' ' -f1,2 <<<"$PUB")" ] || die "public and private key differ"
}
phase_key() {
  if ! as_user "$DEV" sh -c '[ -e "$1" ] || [ -L "$1" ]' sh "$KEY"; then
    as_user "$DEV" sh -c 'umask 077; [ ! -L .ssh ] && mkdir -p .ssh && chmod 700 .ssh' || die "could not prepare .ssh"
    as_user "$DEV" ssh-keygen -q -t ed25519 -N '' -C forgedev-forgev2 -f "$KEY"
    as_user "$DEV" sh -c 'umask 077; printf "%s\n" "$1" >"$2"' sh "$HOSTKEY" "$KNOWN"
    say "created one repository key for $DEV"
  fi
  key_checks
}
greets() {
  local g
  g=$(as_user "$DEV" "${SSH_ARGS[@]}" -T git@github.com 2>&1) || true
  [[ $g == *"Hi $SLUG! You've successfully authenticated"* ]]
}
fingerprint() { as_user "$DEV" ssh-keygen -lf "$KEY.pub" | awk '{print $2}'; }
phase_grant() {
  local answer=''
  if greets; then say "the key already authenticates as $SLUG only"; return; fi
  say "key fingerprint $(fingerprint)"
  say "public key: $PUB"
  say "Product Owner: add exactly this public key as a deploy key WITH write access on $SLUG. Grant nothing else."
  printf 'Type GRANTED when it is added (anything else pauses): '
  read -r answer <&3 || true
  if [ "$answer" != GRANTED ]; then PAUSED=1; return; fi
  greets || die "the key does not authenticate as the repository $SLUG"
  say "the key authenticates as $SLUG only"
}

# --- checkout ------------------------------------------------------------------------------------
# The new key must be refused by the rule set. The probe is a fast-forward of a branch under the same
# rules as main, so nothing but those rules can reject it, and main is never touched.
canary_refusal() {
  local g=(git -C "$ROOT_DIR/main") tip probe out
  as_user "$DEV" "${g[@]}" fetch --quiet origin "+refs/heads/$CANARY:refs/remotes/origin/$CANARY" || die "could not fetch $CANARY"
  tip=$(as_user "$DEV" "${g[@]}" rev-parse --verify "refs/remotes/origin/$CANARY") || die "$CANARY not fetched"
  probe=$(as_user "$DEV" "${g[@]}" commit-tree -p "$tip" -m 'branch protection probe' "$tip^{tree}") || die "could not build the probe"
  if out=$(as_user "$DEV" "${g[@]}" push --porcelain origin "$probe:refs/heads/$CANARY" 2>&1); then
    die "PROTECTION DOES NOT STOP THIS KEY: its push to $CANARY was accepted. Delete the deploy key on $SLUG now, then run rollback"
  fi
  grep -qiE 'GH013|repository rule violations' <<<"$out" ||
    die "the push to $CANARY failed for another reason, so protection against this key is unproven: $out"
  say "protection proven: this key's update of $CANARY was refused by a repository rule"
}
verify_checkout() {
  local g=(git -C "$ROOT_DIR/main") f
  if as_user "$DEV" "${g[@]}" config --get-regexp '^url\.' >/dev/null 2>&1; then die "checkout rewrites URLs"; fi
  for f in "$ROOT_DIR" "$ROOT_DIR/main" "$ROOT_DIR/main/.git" "$ROOT_DIR/worktrees"; do
    [ ! -L "$f" ] && [ "$(stat -c %U -- "$f")" = "$DEV" ] && [ $((8#$(stat -c %a -- "$f") & 8#027)) -eq 0 ] || die "owner or mode of $f"
  done
  [ "$(as_user "$DEV" "${g[@]}" remote get-url --all origin)" = "$REPO" ] || die "fetch target differs"
  [ "$(as_user "$DEV" "${g[@]}" remote get-url --push --all origin)" = "$REPO" ] || die "push target differs"
  as_user "$DEV" "${g[@]}" push --quiet --dry-run origin HEAD:refs/heads/preflight/dev-lane-dry-run || die "push access refused"
  canary_refusal
}
phase_checkout() {
  local g=(git -C "$ROOT_DIR/main")
  if as_user "$DEV" git config --get-regexp '^url\.' >/dev/null 2>&1; then die "Git configuration rewrites URLs for $DEV"; fi
  if created "checkout $ROOT_DIR"; then
    trusted_dir "$SRC"
    verify_checkout
    say "checkout already established and re-verified"
    return
  fi
  if present "$ROOT_DIR"; then die "$ROOT_DIR already exists"; fi
  if ! present "$SRC"; then trusted_dir /srv; mkdir -m 0755 -- "$SRC"; note "dir $SRC"; fi
  trusted_dir "$SRC"
  INCOMPLETE=1
  mkdir -m 0750 -- "$ROOT_DIR"
  note "dir $ROOT_DIR"
  chown --no-dereference "$DEV:$DEV" "$ROOT_DIR"
  as_user "$DEV" mkdir -m 0750 -- "$ROOT_DIR/worktrees"
  as_user "$DEV" git -c "core.sshCommand=${SSH_ARGS[*]}" clone --quiet --no-recurse-submodules "$REPO" "$ROOT_DIR/main"
  as_user "$DEV" "${g[@]}" config core.sshCommand "${SSH_ARGS[*]}"
  as_user "$DEV" "${g[@]}" config user.name "ForgeV2 engine development"
  as_user "$DEV" "${g[@]}" config user.email "forgedev@localhost.invalid"
  [ "$(as_user "$DEV" "${g[@]}" rev-parse HEAD)" = "$BASE" ] || die "default branch is not at the base commit; a new base needs approval"
  [ -z "$(as_user "$DEV" "${g[@]}" status --porcelain)" ] || die "checkout is not clean"
  verify_checkout
  note "checkout $ROOT_DIR"
  INCOMPLETE=''
  say "checkout verified: $ROOT_DIR/main at $BASE, owned by $DEV"
}

do_run() {
  local now
  preflight
  BEFORE=$(snapshot)
  evidence_dirs
  say "host and paths verified; digest of other identities and protected installations: $BEFORE"
  phase_accounts
  phase_login
  phase_launch
  phase_protection
  phase_key
  phase_grant
  if [ -z "$PAUSED" ]; then phase_checkout; fi
  now=$(snapshot)
  [ "$now" = "$BEFORE" ] || die "existing identities or a protected installation changed during this run (this script or another process): investigate"
  BEFORE=''
  say "other identities and protected installations unchanged"
  if [ -n "$PAUSED" ]; then say "PAUSED: add the key, then run the same command again"; exit 3; fi
  say "LANE READY: base $BASE; key $(fingerprint); rule set $RULESET"
}

# --- rollback ------------------------------------------------------------------------------------
# The account reads its own files, root only writes the archive, and the account compares them.
archive() {
  local u=$1 dir=$2 list=$3 out=$4
  as_user "$u" tar -C "$dir" --create --file=- --no-recursion --null --files-from=- <"$list" >"$out" ||
    die "could not archive $dir for $u; nothing removed"
  as_user "$u" tar -C "$dir" --compare --file=- <"$out" >/dev/null || die "archive of $dir for $u differs from the originals; nothing removed"
  [ "$(tar -tf "$out" | wc -l)" -eq "$(tr -cd '\0' <"$list" | wc -c)" ] || die "archive of $dir for $u is incomplete; nothing removed"
  sha256sum "$out" >>"${out%/*}/SHA256SUMS"
}
preserve() {
  local u=$1 dest=$2 p
  as_user "$u" find . -mindepth 1 '(' "${CREDENTIALS[@]}" -o -path ./.cache ')' -prune -o '!' -type s -print0 >"$dest/$u.list" ||
    die "could not list the home of $u; nothing removed"
  as_user "$u" find . -mindepth 1 '(' "${CREDENTIALS[@]}" -o -path ./.cache ')' -prune -print >"$dest/$u.not-archived.txt" ||
    die "could not list the home of $u; nothing removed"
  archive "$u" "/home/$u" "$dest/$u.list" "$dest/$u.home.tar"
  : >"$dest/$u.outside.list"
  while IFS= read -r -d '' p; do
    if [ -S "$p" ]; then continue; fi
    case ${p##*/} in
      .credentials.json* | .claude.json* | *.pem | *.key | .env | .netrc | .git-credentials) printf '%s\n' "$p" >>"$dest/$u.not-archived.txt" ;;
      *) printf '%s\0' "${p#/}" >>"$dest/$u.outside.list" ;;
    esac
  done <"$TMP/$u.outside"
  if [ -s "$dest/$u.outside.list" ]; then archive "$u" / "$dest/$u.outside.list" "$dest/$u.outside.tar"; fi
}
do_rollback() {
  local u d p dest accounts=() skip g=(git -C "$ROOT_DIR/main")
  for d in /etc /srv /home /root /var/lib; do trusted_dir "$d"; done
  present "$STATE" || die "no record of anything this script created"
  trusted_dir "$STATE"
  BEFORE=$(snapshot)
  evidence_dirs
  for u in "$DEV" "$PL"; do
    if created "account $u" && getent passwd "$u" >/dev/null; then
      [ "$(id -u "$u")" = "${IDS[$u]}" ] && [ "$(home_of "$u")" = "/home/$u" ] || die "$u is not the account this script created"
      accounts+=("$u")
    fi
  done
  # Every refusal comes before any removal.
  for u in "${accounts[@]}"; do
    if pgrep -u "$u" >/dev/null; then die "$u has running processes"; fi
    for d in "/var/spool/cron/crontabs/$u" "/var/lib/systemd/linger/$u"; do
      if present "$d"; then die "$d exists: remove it deliberately first"; fi
    done
  done
  if created "dir $ROOT_DIR" && present "$ROOT_DIR"; then
    trusted_dir "$SRC"
    [ ! -L "$ROOT_DIR" ] || die "$ROOT_DIR is a symbolic link"
    [ -z "$(find "$ROOT_DIR/worktrees" -mindepth 1 -print -quit 2>/dev/null || true)" ] || die "worktrees present; preserve and remove them first"
    if [ -d "$ROOT_DIR/main/.git" ]; then
      [ -z "$(as_user "$DEV" "${g[@]}" status --porcelain --ignored || echo unreadable)" ] || die "checkout holds uncommitted or ignored files"
      [ -z "$(as_user "$DEV" "${g[@]}" log --oneline HEAD --branches --not --remotes || echo unreadable)" ] || die "checkout holds unpushed commits"
      [ -z "$(as_user "$DEV" "${g[@]}" stash list || echo unreadable)" ] || die "checkout holds stashes"
    fi
  fi
  for u in "${accounts[@]}"; do
    skip=("/home/$u")
    if [ "$u" = "$DEV" ]; then skip+=("$ROOT_DIR"); fi
    owned "${IDS[$u]}" "${skip[@]}" >"$TMP/$u.outside"
    while IFS= read -r -d '' p; do
      case $p in
        /tmp/* | /var/tmp/* | /dev/shm/* | "/var/mail/$u") ;;
        *) die "$p belongs to $u outside the expected places: preserve or remove it deliberately first" ;;
      esac
    done <"$TMP/$u.outside"
  done
  dest=$EVIDENCE/rollback-$(date -u +%Y%m%dT%H%M%S.%NZ)
  mkdir -m 0700 -- "$dest"
  for u in "${accounts[@]}"; do preserve "$u" "$dest"; done
  say "account records archived and compared: $dest"
  say "not searched, so anything the accounts left there stays: $(unsearched || true)"
  # Only now is anything removed.
  if created "dir $ROOT_DIR" && [ -d "$ROOT_DIR" ]; then rm -rf --one-file-system -- "$ROOT_DIR"; say "removed $ROOT_DIR"; fi
  if created "dir $SRC" && [ -d "$SRC" ]; then rmdir --ignore-fail-on-non-empty -- "$SRC"; fi
  for u in "${accounts[@]}"; do
    { grep -zE '^(/tmp|/var/tmp|/dev/shm)/' "$TMP/$u.outside" || true; } | sort -z -r |
      as_user "$u" xargs -0 -r rm -f -d -- || die "could not remove temporary files of $u"
    userdel -r "$u" 2>/dev/null || die "could not remove $u"
    say "removed $u and its home"
  done
  for u in "$DEV" "$PL"; do
    if created "group $u" && getent group "$u" >/dev/null; then groupdel "$u"; fi
  done
  rm -rf --one-file-system -- "$STATE"
  [ "$(snapshot)" = "$BEFORE" ] || die "existing identities or a protected installation changed during rollback: investigate"
  BEFORE=''
  say "rollback complete; evidence kept in $dest. Product Owner: delete the deploy key on $SLUG if it was added. Branch protection stays."
}

identity
trap on_exit EXIT
TMP=$(mktemp -d /run/forgev2-bootstrap.XXXXXX)
exec 9>/run/forgev2-bootstrap.lock
flock -n 9 || die "another run is in progress"
case $STAGE in
  check)
    preflight
    if present "$STATE"; then say "bootstrap state present"; else vacancy; say "accounts, ids and checkout path are free"; fi
    say "preflight passed; base $BASE"
    ;;
  run) do_run ;;
  rollback) do_rollback ;;
  *) die "command must be check, run or rollback" ;;
esac
