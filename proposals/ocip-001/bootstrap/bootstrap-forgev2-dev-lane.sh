#!/usr/bin/env bash
# One bounded setup of a non-root ForgeV2 engine-development lane on the designated development host.
# The Product Owner runs it as root, one stage at a time. It creates two locked accounts, one SSH key
# and one checkout. It grants nothing on GitHub and never reads, copies or prints a credential.
#
#   bootstrap-forgev2-dev-lane.sh STAGE --expect-hostname H --expect-machine-id-sha256 D --base-sha S
#
#   check         read-only preflight
#   accounts      create forgedev and forgev2-pl (then log Claude Code in to each, as printed)
#   launch-check  prove Claude Code starts under each account; required before any key or checkout
#   key           create forgedev's repository key and print it for the one-time GitHub grant
#   checkout      after the grant: clone, then verify target, owner, mode and push access
#   rollback      remove only what this script created; refuses while there is unpreserved work
set -euo pipefail
umask 077
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
unset GIT_DIR GIT_WORK_TREE GIT_CONFIG GIT_CONFIG_COUNT GIT_CONFIG_GLOBAL GIT_CONFIG_SYSTEM GIT_SSH GIT_SSH_COMMAND

DEV=forgedev
PL=forgev2-pl
SRC=/srv/src
ROOT_DIR=$SRC/forgev2
ENGINE=/srv/forgev2
EVIDENCE=/root/forgev2-evidence/dev-lane
STATE=/var/lib/forgev2-bootstrap
REPO=git@github.com:maff0000/forgev2.git
SLUG=maff0000/forgev2
CLAUDE=/usr/local/bin/claude
SSH=/usr/bin/ssh
# GitHub's published ed25519 host key (https://api.github.com/meta).
HOSTKEY='github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl'
HOSTKEY_FP='SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU'

die() { say "BLOCKED: $*" >&2; exit 1; }
say() { printf '%s\n' "$*"; if [ -d "$EVIDENCE" ]; then printf '%s %s %s\n' "$(date -u +%FT%TZ)" "${STAGE:-?}" "$*" >>"$EVIDENCE/bootstrap.log"; fi; }

STAGE=${1:-}; [ $# -gt 0 ] && shift
EXPECT_HOST= EXPECT_MID= BASE=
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

prerequisites() {
  local c real mode
  for c in git ssh-keygen useradd userdel runuser pgrep bwrap socat python3 sha256sum timeout; do
    command -v "$c" >/dev/null || die "missing command $c"
  done
  [ -x "$SSH" ] || die "$SSH missing"
  real=$(readlink -f "$CLAUDE") && [ -x "$real" ] || die "$CLAUDE missing"
  mode=$(stat -c %a "$real")
  [ "$(stat -c %U "$real")" = root ] && [ $((0$mode & 022)) -eq 0 ] || die "$CLAUDE must be root-owned and not group or world writable"
  if [ -e /proc/sys/kernel/unprivileged_userns_clone ]; then
    [ "$(cat /proc/sys/kernel/unprivileged_userns_clone)" = 1 ] || die "unprivileged user namespaces are disabled"
  fi
  [ "$(stat -c %U "$ENGINE")" = root ] || die "$ENGINE must be root-owned"
  [ "$(git -c safe.directory="$ENGINE" -C "$ENGINE" rev-parse HEAD)" = "$BASE" ] || die "installed engine is not at the base commit"
  if git config --system --get-regexp '^url\.' >/dev/null 2>&1; then die "system Git configuration rewrites URLs"; fi
}

home_of() { getent passwd "$1" | cut -d: -f6; }
as_user() {
  local u=$1 h; shift; h=$(home_of "$u"); [ -n "$h" ] || die "no account $u"
  (cd "$h" && runuser -u "$u" -- env -i HOME="$h" USER="$u" LOGNAME="$u" PATH="$PATH" LC_ALL=C DISABLE_AUTOUPDATER=1 "$@")
}
created() { [ -f "$STATE/created" ] && grep -qxF "$1" "$STATE/created"; }
own_accounts() { created "account $DEV" && created "account $PL" || die "accounts were not created by this script; run the accounts stage"; }
free_gib() { df -B1G --output=avail "$1" | tail -1 | tr -d ' '; }

stage_check() {
  prerequisites
  [ "$(free_gib /srv)" -ge 5 ] && [ "$(free_gib /home)" -ge 5 ] || die "less than 5 GiB free"
  local u
  for u in "$DEV" "$PL"; do
    if getent passwd "$u" >/dev/null; then created "account $u" || die "account $u already exists and is not ours"; say "account $u present"
    else say "account $u absent"; fi
  done
  if [ -e "$ROOT_DIR" ]; then created "dir $ROOT_DIR" || die "$ROOT_DIR already exists and is not ours"; fi
  say "preflight passed; base $BASE; claude $("$CLAUDE" --version)"
}

stage_accounts() {
  stage_check
  [ ! -e "$STATE" ] || die "bootstrap state already present; use rollback first"
  local u
  for u in "$DEV" "$PL"; do
    if getent passwd "$u" >/dev/null || getent group "$u" >/dev/null; then die "account or group $u already exists"; fi
  done
  install -d -m 0700 "$STATE" /root/forgev2-evidence "$EVIDENCE"
  for u in "$DEV" "$PL"; do
    useradd --create-home --user-group --shell /bin/bash "$u"
    printf 'account %s\n' "$u" >>"$STATE/created"
    chmod 0700 "$(home_of "$u")"
    [ "$(passwd -S "$u" | awk '{print $2}')" = L ] || die "$u password is not locked"
    [ "$(id -Gn "$u")" = "$u" ] || die "$u has supplementary groups"
    if command -v sudo >/dev/null; then sudo -n -l -U "$u" 2>&1 | grep -q 'is not allowed to run sudo' || die "$u may run sudo"; fi
    say "created $u: locked password, home 0700, no extra groups"
  done
  say "Product Owner: log in each account, then run launch-check:"
  for u in "$DEV" "$PL"; do say "  sudo -u $u -H sh -c 'cd && DISABLE_AUTOUPDATER=1 $CLAUDE auth login'"; done
}

stage_launch_check() {
  prerequisites; own_accounts
  rm -f "$STATE/launch-ok"
  local u status method out
  for u in "$DEV" "$PL"; do
    status=$(as_user "$u" "$CLAUDE" auth status --json 2>/dev/null) || die "$u is not logged in"
    method=$(printf '%s' "$status" | python3 -I -c 'import json,sys
d=json.load(sys.stdin); assert d.get("loggedIn") is True; print(d.get("authMethod","unknown"))') || die "$u is not logged in"
    out=$(as_user "$u" timeout 180 "$CLAUDE" -p 'Reply with the single word READY.' --output-format json --tools '' --strict-mcp-config --no-session-persistence </dev/null) \
      || die "Claude Code did not start under $u; create no credential or checkout"
    printf '%s' "$out" | python3 -I -c 'import json,sys
d=json.load(sys.stdin); assert d.get("type")=="result" and d.get("is_error") is False and "READY" in str(d.get("result",""))' \
      || die "unexpected Claude Code result under $u; create no credential or checkout"
    say "$u: logged in ($method), non-mutating start succeeded"
  done
  date -u +%FT%TZ >"$STATE/launch-ok"
}

key_paths() { H=$(home_of "$DEV"); KEY=$H/.ssh/id_ed25519_forgev2; KNOWN=$H/.ssh/known_hosts_github; }
key_checks() {
  [ "$(stat -c '%U %a' "$H/.ssh")" = "$DEV 700" ] || die ".ssh owner or mode"
  [ "$(stat -c '%U %a' "$KEY")" = "$DEV 600" ] || die "private key owner or mode"
  [ "$(cat "$KNOWN")" = "$HOSTKEY" ] || die "pinned host key file changed"
  [ "$(ssh-keygen -lf "$KNOWN" | awk '{print $2}')" = "$HOSTKEY_FP" ] || die "host key fingerprint mismatch"
}

stage_key() {
  prerequisites; own_accounts
  [ -f "$STATE/launch-ok" ] || die "launch-check has not passed"
  key_paths
  [ ! -e "$KEY" ] || die "key already exists"
  as_user "$DEV" sh -c 'umask 077; mkdir -p .ssh; chmod 700 .ssh'
  as_user "$DEV" ssh-keygen -q -t ed25519 -N '' -C forgedev-forgev2 -f "$KEY"
  as_user "$DEV" sh -c 'umask 077; printf "%s\n" "$1" > "$2"' sh "$HOSTKEY" "$KNOWN"
  key_checks
  say "fingerprint $(ssh-keygen -lf "$KEY.pub" | awk '{print $2}')"
  say "public key: $(cat "$KEY.pub")"
  say "STOP. Product Owner only: add this public key as a deploy key WITH write access on $SLUG. Grant nothing else."
}

stage_checkout() {
  prerequisites; own_accounts
  [ -f "$STATE/launch-ok" ] || die "launch-check has not passed"
  key_paths; [ -f "$KEY" ] || die "no key; run the key stage"
  key_checks
  [ ! -e "$ROOT_DIR" ] || die "$ROOT_DIR already exists"
  if as_user "$DEV" git config --get-regexp '^url\.' >/dev/null 2>&1; then die "Git configuration rewrites URLs for $DEV"; fi
  local sshcmd greeting f
  sshcmd="$SSH -F /dev/null -i $KEY -o IdentitiesOnly=yes -o IdentityAgent=none -o BatchMode=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=$KNOWN -o GlobalKnownHostsFile=/dev/null"
  # shellcheck disable=SC2086
  greeting=$(as_user "$DEV" $sshcmd -T git@github.com 2>&1 </dev/null) || true
  case $greeting in *"Hi $SLUG! You've successfully authenticated"*) say "key authenticates as $SLUG only" ;;
    *) die "key does not authenticate as the repository $SLUG" ;; esac
  trap 'rc=$?; if [ $rc -ne 0 ]; then rm -rf -- "$ROOT_DIR"; say "removed the incomplete checkout"; fi' EXIT
  if [ ! -d "$SRC" ]; then install -d -m 0755 "$SRC"; printf 'dir %s\n' "$SRC" >>"$STATE/created"; fi
  created "dir $ROOT_DIR" || printf 'dir %s\n' "$ROOT_DIR" >>"$STATE/created"
  install -d -o "$DEV" -g "$DEV" -m 0750 "$ROOT_DIR" "$ROOT_DIR/worktrees"
  as_user "$DEV" git -c core.sshCommand="$sshcmd" clone --quiet --no-recurse-submodules "$REPO" "$ROOT_DIR/main"
  local g=(git -C "$ROOT_DIR/main")
  as_user "$DEV" "${g[@]}" config core.sshCommand "$sshcmd"
  as_user "$DEV" "${g[@]}" config user.name "ForgeV2 engine development"
  as_user "$DEV" "${g[@]}" config user.email "forgedev@localhost.invalid"
  if as_user "$DEV" "${g[@]}" config --get-regexp '^url\.' >/dev/null 2>&1; then die "checkout rewrites URLs"; fi
  [ "$(as_user "$DEV" "${g[@]}" remote get-url --all origin)" = "$REPO" ] || die "fetch target differs"
  [ "$(as_user "$DEV" "${g[@]}" remote get-url --push --all origin)" = "$REPO" ] || die "push target differs"
  [ "$(as_user "$DEV" "${g[@]}" rev-parse HEAD)" = "$BASE" ] || die "default branch is not at the base commit; a new base needs approval"
  [ -z "$(as_user "$DEV" "${g[@]}" status --porcelain)" ] || die "checkout is not clean"
  for f in "$ROOT_DIR" "$ROOT_DIR/main" "$ROOT_DIR/main/.git" "$ROOT_DIR/worktrees"; do
    [ "$(stat -c %U "$f")" = "$DEV" ] && [ $((0$(stat -c %a "$f") & 027)) -eq 0 ] || die "owner or mode of $f"
  done
  as_user "$DEV" "${g[@]}" push --quiet --dry-run origin HEAD:refs/heads/preflight/dev-lane-dry-run || die "push access refused"
  say "checkout verified: $ROOT_DIR/main at $BASE, owned by $DEV; push accepted in dry run (nothing created)"
}

stage_rollback() {
  [ -f "$STATE/created" ] || die "no record of anything this script created"
  local u g
  for u in "$DEV" "$PL"; do
    if created "account $u" && getent passwd "$u" >/dev/null && pgrep -u "$u" >/dev/null; then die "$u has running processes"; fi
  done
  if created "dir $ROOT_DIR" && [ -d "$ROOT_DIR" ]; then
    [ -z "$(ls -A "$ROOT_DIR/worktrees" 2>/dev/null)" ] || die "worktrees present; preserve and remove them first"
    if [ -d "$ROOT_DIR/main/.git" ]; then
      g=(git -C "$ROOT_DIR/main")
      [ -z "$(as_user "$DEV" "${g[@]}" status --porcelain --ignored)" ] || die "checkout holds uncommitted or ignored files"
      [ -z "$(as_user "$DEV" "${g[@]}" log --oneline --branches --not --remotes)" ] || die "checkout holds unpushed commits"
      [ -z "$(as_user "$DEV" "${g[@]}" stash list)" ] || die "checkout holds stashes"
    fi
    rm -rf -- "$ROOT_DIR"; say "removed $ROOT_DIR"
  fi
  if created "dir $SRC"; then rmdir --ignore-fail-on-non-empty "$SRC"; fi
  for u in "$DEV" "$PL"; do
    if created "account $u" && getent passwd "$u" >/dev/null; then userdel -r "$u" 2>/dev/null || die "could not remove $u"; say "removed $u and its home"; fi
  done
  rm -rf -- "$STATE"
  say "rollback complete; evidence kept in $EVIDENCE. Product Owner: delete the deploy key on $SLUG if it was added."
}

identity
case $STAGE in
  check) stage_check ;;
  accounts) stage_accounts ;;
  launch-check) stage_launch_check ;;
  key) stage_key ;;
  checkout) stage_checkout ;;
  rollback) stage_rollback ;;
  *) die "stage must be check, accounts, launch-check, key, checkout or rollback" ;;
esac
