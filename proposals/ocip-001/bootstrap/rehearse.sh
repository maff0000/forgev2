#!/usr/bin/env bash
# Runs inside a disposable container. GitHub (SSH, API, gh) and Claude Code are stand-ins;
# accounts, files, permissions, terminals, Git and the ForgeV2 engine are real.
# /in holds this file, drive.py, the bootstrap and operator-run-sheet.template.sh, read-only:
#   docker run --rm --memory 1g --cpus 2 --pids-limit 256 -v <dir>:/in:ro -v /usr/local/bin/gitleaks:/usr/local/bin/gitleaks:ro \
#     python:3.12-slim-bookworm bash /in/rehearse.sh
# SKIP_BASELINE=1 omits the engine unit-test baseline.
set -u
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null && apt-get install -y -qq git openssh-client bubblewrap socat procps python3 curl sudo shellcheck ca-certificates >/dev/null ||
  { echo "setup failed"; exit 2; }
echo "image: $(. /etc/os-release; echo "$PRETTY_NAME"), $(git --version), bash ${BASH_VERSION}, $(sudo -V | head -1), shellcheck $(shellcheck --version | awk '/^version/{print $2}')"
head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n' >/etc/machine-id; echo >>/etc/machine-id
mkdir -p /fixture; chmod 755 /fixture

ENGINE_SHA=adb89037ea1f166720659e188cf4e0d5e9f4482a
git clone -q https://github.com/maff0000/forgev2.git /srv/forgev2 && git -C /srv/forgev2 reset -q --hard "$ENGINE_SHA" || { echo "engine fetch failed"; exit 2; }
chmod -R go+rX /srv/forgev2
mkdir /srv/forge; echo engine >/srv/forge/engine.txt; chmod 775 /srv/forge
git clone -q --bare --no-hardlinks /srv/forgev2 /fixture/forgev2.git
git -C /fixture/forgev2.git branch -f main "$ENGINE_SHA"
git -C /fixture/forgev2.git branch -f ruleset-canary "$ENGINE_SHA"
cat >/fixture/forgev2.git/hooks/pre-receive <<'EOF'
#!/bin/sh
while read -r old new ref; do
  case $ref in refs/heads/main | refs/heads/ruleset-canary)
    [ -e /fixture/other-reject ] && { echo "error: declined for an unrelated reason" >&2; exit 1; }
    [ -e /fixture/unprotected ] || { echo "error: GH013: Repository rule violations found for $ref." >&2; exit 1; } ;;
  esac
done
exit 0
EOF
chmod 755 /fixture/forgev2.git/hooks/pre-receive
# The stand-in remote must not belong to either account, or rollback would rightly refuse to leave it.
chmod -R a+rwX /fixture/forgev2.git; git config --system --add safe.directory /fixture/forgev2.git
GOOD='[{"type":"update","ruleset_id":7},{"type":"deletion","ruleset_id":7},{"type":"non_fast_forward","ruleset_id":7}]'
rules() { printf '%s' "$1" >/fixture/rules-main.json; printf '%s' "${2-$1}" >/fixture/rules-canary.json; }
rules '[]'; echo maff0000/forgev2 >/fixture/greeting

cat >/usr/bin/ssh <<'EOF'
#!/bin/sh
for last in "$@"; do :; done
[ -e /fixture/denied ] && { echo "git@github.com: Permission denied (publickey)." >&2; exit 255; }
case $last in
  git-upload-pack*) exec git-upload-pack /fixture/forgev2.git ;;
  git-receive-pack*) [ -e /fixture/readonly ] && { echo "ERROR: The key you are authenticating with has been marked as read only." >&2; exit 1; }
                     exec git-receive-pack /fixture/forgev2.git ;;
  *) echo "Hi $(cat /fixture/greeting)! You've successfully authenticated, but GitHub does not provide shell access." >&2; exit 1 ;;
esac
EOF
cat >/usr/local/sbin/curl <<'EOF'
#!/bin/sh
out=
prev=
for url in "$@"; do [ "$prev" = -o ] && out=$url; prev=$url; done
[ -e /fixture/tamper ] && echo changed >>/srv/forge/engine.txt
case $url in
  */rules/branches/main) cat /fixture/rules-main.json ;;
  */rules/branches/ruleset-canary) cat /fixture/rules-canary.json ;;
  */git/ref/heads/ruleset-canary) [ -f /fixture/forgev2.git/refs/heads/ruleset-canary ] || exit 22; echo '{}' ;;
  https://raw.githubusercontent.com/*) cp /in/bootstrap-forgev2-dev-lane.sh "$out" ;;
  *) exit 22 ;;
esac
EOF
cat >/usr/local/bin/gh <<'EOF'
#!/bin/sh
umask 000   # the stand-in remote stays readable whatever umask the caller runs with
all="$*"
echo "$all" >>/fixture/gh.calls
case $all in
  *"-X POST repos/maff0000/forgev2/git/refs "*) git -c safe.directory=/fixture/forgev2.git -C /fixture/forgev2.git branch -f ruleset-canary adb89037ea1f166720659e188cf4e0d5e9f4482a ;;
  *"-X POST repos/maff0000/forgev2/rulesets"*) cat >/fixture/ruleset.posted; cp /fixture/rules-good.json /fixture/rules-main.json; cp /fixture/rules-good.json /fixture/rules-canary.json ;;
  *"repos/maff0000/forgev2/rulesets"*) : ;;
  *"git/ref/heads/ruleset-canary"*) [ -f /fixture/forgev2.git/refs/heads/ruleset-canary ] || exit 1 ;;
  "api repos/maff0000/forgev2 --jq .permissions.admin") cat /fixture/gh.admin ;;
  *) exit 1 ;;
esac
EOF
cat >/usr/local/bin/claude <<'EOF'
#!/bin/sh
probe() { python3 -I -c 'import fcntl,sys,termios,os
for fd in map(int,sys.argv[1:]):
    try:
        fcntl.ioctl(fd, termios.TIOCSTI, b"#"); r="injected"; termios.tcflush(fd, termios.TCIFLUSH)
    except OSError as e: r="refused errno=%d"%e.errno
    print("fd%d %s tty=%s"%(fd, r, os.ttyname(fd) if os.isatty(fd) else "-"))' "$@"; }
case "$1 ${2-}" in
  "--version ") echo "0.0.0 (stand-in)"; exit 0 ;;
  "auth status") if [ -e "$HOME/.stand-in-login" ]; then echo '{"loggedIn": true, "email": "private@example.invalid"}'; exit 0; fi
                 echo '{"loggedIn": false}'; exit 1 ;;
  "auth login") printf 'stand-in login code: '; read -r code; probe 0 >"$HOME/.tiocsti-login"
                [ "$code" = ok ] && { touch "$HOME/.stand-in-login"; exit 0; }; exit 1 ;;
esac
probe 0 1 2 >"$HOME/.tiocsti-print"
[ -e /fixture/refuse-start ] && { echo '{"type":"result","is_error":true,"result":"refused"}'; exit 1; }
echo '{"type":"result","subtype":"success","is_error":false,"result":"READY"}'
EOF
chmod 755 /usr/bin/ssh /usr/local/sbin/curl /usr/local/bin/gh /usr/local/bin/claude
printf '%s' "$GOOD" >/fixture/rules-good.json; echo true >/fixture/gh.admin
chmod 644 /fixture/rules-*.json /fixture/greeting

BASE=$ENGINE_SHA; echo "engine under test: real ForgeV2 at $BASE"
HOST=$(uname -n); MID=$(sha256sum /etc/machine-id | cut -d' ' -f1)
S=/in/bootstrap-forgev2-dev-lane.sh
ID=(--expect-hostname "$HOST" --expect-machine-id-sha256 "$MID" --base-sha "$BASE")
RUN=(bash "$S" run "${ID[@]}")
pass=0; fail=0
good() { echo "PASS  $1"; pass=$((pass+1)); }
bad() { echo "FAIL  $1 :: ${2-}"; fail=$((fail+1)); }
ok()  { local n=$1; shift; if out=$(bash "$S" "$@" "${ID[@]}" 2>&1 </dev/null); then good "$n"; else bad "$n" "$out"; fi; }
refused() { local n=$1 want=$2 rc=$3; if [ "$rc" = 0 ]; then bad "$n (was allowed)" "$out"; elif grep -qF -- "$want" <<<"$out"; then good "$n -> $(grep -m1 BLOCKED <<<"$out")"; else bad "$n (rc=$rc)" "$out"; fi; }
no()  { local n=$1 want=$2; shift 2; out=$(bash "$S" "$@" 2>&1 </dev/null); refused "$n" "$want" $?; }
nr()  { no "$1" "$2" run "${ID[@]}"; }
nb()  { no "$1" "$2" rollback "${ID[@]}"; }
tty_run() { out=$(python3 -I /in/drive.py "$@" 2>&1); rc=$?; }
is()  { local n=$1; shift; if eval "$*"; then good "$n"; else bad "$n"; fi; }
none() { ! getent passwd forgedev >/dev/null && ! getent passwd forgev2-pl >/dev/null && [ ! -e /srv/src/forgev2 ]; }
digest() { { find /srv/forgev2 /srv/forge -printf '%y %m %U %G %p %l\n' | sort; find /srv/forgev2 /srv/forge -type f -print0 | sort -z | xargs -0 sha256sum; } | sha256sum; }
BEFORE=$(digest)
asdev() { (cd /home/forgedev && runuser -u forgedev -- env -i HOME=/home/forgedev USER=forgedev PATH=/usr/local/bin:/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 "$@"); }

echo "--- static analysis"
if out=$(shellcheck -S warning "$S" /in/operator-run-sheet.template.sh 2>&1); then good "shellcheck (warning level and above), bootstrap and run sheet"; else bad "shellcheck" "$out"; fi
echo "shellcheck notes below warning level:"; shellcheck -S style -f gcc "$S" /in/operator-run-sheet.template.sh | sed 's/^.*\(SC[0-9]*\).*/\1/' | sort | uniq -c | sed 's/^/   /'

echo "--- identity, engine and path refusals"
no "wrong host name" "host name is not" check --expect-hostname other --expect-machine-id-sha256 "$MID" --base-sha "$BASE"
no "wrong machine identity" "machine identity is not" run --expect-hostname "$HOST" --expect-machine-id-sha256 "$(printf '0%.0s' {1..64})" --base-sha "$BASE"
no "identity not supplied" "not supplied" run --base-sha "$BASE"
no "abbreviated base" "full commit id" check --expect-hostname "$HOST" --expect-machine-id-sha256 "$MID" --base-sha "${BASE:0:7}"
no "engine at another commit" "not at the base commit" run --expect-hostname "$HOST" --expect-machine-id-sha256 "$MID" --base-sha "$(printf 'a%.0s' {1..40})"
git config --system url.https://evil.invalid/.insteadOf git@github.com:; nr "system URL rewrite" "rewrites URLs"; git config --system --remove-section url.https://evil.invalid/
chmod 775 /usr/local/bin/claude; nr "group-writable claude" "not group or world writable"; chmod 755 /usr/local/bin/claude
mv /usr/local/bin/claude /usr/local/bin/claude.real; cp /usr/local/bin/claude.real /tmp/claude.evil; ln -s /tmp/claude.evil /usr/local/bin/claude
nr "claude resolving into a writable directory" "writable by group or others"; rm /usr/local/bin/claude /tmp/claude.evil; mv /usr/local/bin/claude.real /usr/local/bin/claude
mkdir /tmp/elsewhere; ln -s /tmp/elsewhere /srv/src; nr "/srv/src is a symbolic link" "symbolic link"; rm /srv/src
ln -s /nonexistent /srv/src; nr "/srv/src is a dangling link" "symbolic link"; rm /srv/src
mkdir -m 775 /srv/src; chmod 775 /srv/src; nr "/srv/src group-writable" "writable by group or others"; chmod 755 /srv/src; chown nobody /srv/src; nr "/srv/src not owned by root" "not owned by root"; rmdir /srv/src
ln -s /tmp/elsewhere /root/forgev2-evidence; nr "evidence directory is a link" "symbolic link"; rm /root/forgev2-evidence
ln -s /tmp/elsewhere /var/lib/forgev2-bootstrap; nr "state directory is a link" "symbolic link"; rm /var/lib/forgev2-bootstrap
chmod 775 /srv; nr "/srv group-writable" "writable by group or others"; chmod 755 /srv
chmod g+w /srv/forgev2; nr "installed engine group-writable" "writable by group or others"; chmod g-w /srv/forgev2
is "nothing written through any link" '[ -z "$(ls -A /tmp/elsewhere)" ]'; rmdir /tmp/elsewhere

echo "--- occupied names and ids"
useradd forgedev; nr "foreign account present" "not ours"; nb "rollback with no record" "no record"; is "foreign account kept" 'getent passwd forgedev >/dev/null'; userdel -r forgedev 2>/dev/null
useradd -u 52001 other; nr "id assigned to another account" "already assigned"; userdel -r other 2>/dev/null
mkdir /home/forgedev; nr "home already present" "already exists"; rmdir /home/forgedev
ln -s /root /home/forgev2-pl; nr "home is a link" "already exists"; rm /home/forgev2-pl
touch /var/tmp/stray; chown 52002 /var/tmp/stray; nr "file already owned by the id" "already belong"; rm /var/tmp/stray
setpriv --reuid 52001 --regid 52001 --clear-groups sleep 60 & holder=$!; sleep 1; nr "process already using the id" "running process uses id"; kill $holder; wait $holder 2>/dev/null
cp /etc/subuid /tmp/subuid.bak 2>/dev/null; echo 'other:52000:10' >>/etc/subuid; nr "id inside a subordinate range" "subordinate id range"; cp /tmp/subuid.bak /etc/subuid; rm /tmp/subuid.bak
rm -rf /var/lib/forgev2-bootstrap.none
is "refusals created no account, checkout or state" 'none && [ ! -e /var/lib/forgev2-bootstrap ] && [ ! -e /srv/src ]'
ok "preflight" check
is "preflight names the mounts it did not search" 'grep -q "not searched: .*/in" <<<"$out"'

echo "--- sign-in and launch check"
tty_run 'stand-in login code: =>wrong' -- "${RUN[@]}"; refused "failed sign-in" "did not complete" $rc
touch /fixture/refuse-start
tty_run 'stand-in login code: =>ok' 'stand-in login code: =>ok' -- "${RUN[@]}"; refused "Claude Code refuses to start" "did not start" $rc
is "no key, grant prompt or checkout after refused start" '[ ! -e /home/forgedev/.ssh/id_ed25519_forgev2 ] && [ ! -e /srv/src ] && ! grep -q GRANTED <<<"$out"'
operator=$(sed -n 's/^OPERATOR_TTY=//p' <<<"$out")
echo "   terminal probe during sign-in : $(cat /home/forgev2-pl/.tiocsti-login)  (operator terminal $operator)"
is "sign-in terminal is not the operator terminal" '[ -n "$operator" ] && ! grep -q "tty=$operator\$" /home/forgev2-pl/.tiocsti-login'
echo "   terminal probe during start   : $(tr '\n' ';' </home/forgedev/.tiocsti-print)"
is "the first account's start could not type into a terminal" '[ -s /home/forgedev/.tiocsti-print ] && ! grep -q injected /home/forgedev/.tiocsti-print'
rm /fixture/refuse-start

echo "--- protection is required before any key"
nr "no protection" "apply the protection step first"
rules "$GOOD" '[]'; nr "canary not covered" "apply the protection step first"
rules "$GOOD" "${GOOD//:7/:8}"; nr "main and canary under different rule sets" "apply the protection step first"
rules "${GOOD/non_fast_forward/required_signatures}"; nr "force pushes not restricted" "apply the protection step first"
rules "$GOOD"; mv /fixture/forgev2.git/refs/heads/ruleset-canary /tmp/canary.ref; nr "canary branch missing" "does not exist"; mv /tmp/canary.ref /fixture/forgev2.git/refs/heads/ruleset-canary
is "no key exists after protection refusals" '[ ! -e /home/forgedev/.ssh/id_ed25519_forgev2 ]'

echo "--- key and grant"
touch /fixture/denied
tty_run 'Type GRANTED=>later' -- "${RUN[@]}"; is "pauses for the grant with status 3" '[ $rc = 3 ] && grep -q PAUSED <<<"$out" && [ ! -e /srv/src ]'
nr "no input at the grant prompt pauses" "PAUSED"; 
tty_run 'Type GRANTED=>GRANTED' -- "${RUN[@]}"; refused "grant claimed but not made" "does not authenticate" $rc
rm /fixture/denied; echo maff0000/other >/fixture/greeting
tty_run 'Type GRANTED=>GRANTED' -- "${RUN[@]}"; refused "key bound to another repository" "does not authenticate" $rc
echo maff0000/forgev2 >/fixture/greeting
is "key 0600, .ssh 0700, owned by forgedev" '[ "$(stat -c "%U %a" /home/forgedev/.ssh/id_ed25519_forgev2)" = "forgedev 600" ] && [ "$(stat -c "%U %a" /home/forgedev/.ssh)" = "forgedev 700" ]'
K=/home/forgedev/.ssh/id_ed25519_forgev2; echo ROOTONLY-MARKER >/root/rootonly; chmod 600 /root/rootonly
mv $K.pub /tmp/pub.bak; asdev ln -s /root/rootonly $K.pub; nr "public key replaced by a link to a root file" "not a plain private file"; is "root file content not printed" '! grep -q ROOTONLY <<<"$out"'; rm $K.pub
install -o forgedev -g forgedev -m 600 $K $K.pub; nr "public key file holding the private key" "exactly the expected public key"; is "private key not printed" '! grep -q "PRIVATE KEY" <<<"$out"'; rm $K.pub; mv /tmp/pub.bak $K.pub
H=/home/forgedev/.ssh/known_hosts_github; mv $H /tmp/kh.bak; asdev ln -s /root/rootonly $H; nr "host key file replaced by a link" "not a plain private file"; rm $H; mv /tmp/kh.bak $H
chmod 644 $K; nr "loose private key mode" "private key owner or mode"; chmod 600 $K
mv /home/forgedev/.ssh /home/forgedev/ssh.real; asdev ln -s /home/forgedev/ssh.real /home/forgedev/.ssh; nr ".ssh is a link" ".ssh type, owner or mode"; rm /home/forgedev/.ssh; mv /home/forgedev/ssh.real /home/forgedev/.ssh

echo "--- checkout and proof against the key"
asdev git config --global url.x.insteadOf git@github.com:; nr "account URL rewrite" "rewrites URLs"; rm /home/forgedev/.gitconfig
touch /fixture/readonly; nr "read-only grant" "push access refused"; rm /fixture/readonly
is "incomplete checkout removed" '[ ! -e /srv/src/forgev2 ]'
touch /fixture/unprotected; nr "protection does not stop the key" "PROTECTION DOES NOT STOP THIS KEY"; rm /fixture/unprotected
chown -R root:root /fixture/forgev2.git; chmod -R a+rwX /fixture/forgev2.git
is "checkout removed after ineffective protection" '[ ! -e /srv/src/forgev2 ]'
git -c safe.directory=/fixture/forgev2.git -C /fixture/forgev2.git update-ref refs/heads/ruleset-canary "$BASE"
touch /fixture/other-reject; nr "refused for another reason" "unproven"; rm /fixture/other-reject
touch /fixture/tamper; nr "protected installation changed during the run" "changed during this run"; rm /fixture/tamper; echo engine >/srv/forge/engine.txt
ok "run completes and re-verifies" run
is "neither account's start could type into a terminal" '[ -s /home/forgedev/.tiocsti-print ] && [ -s /home/forgev2-pl/.tiocsti-print ] && ! grep -q injected /home/forgedev/.tiocsti-print /home/forgev2-pl/.tiocsti-print'
is "reports LANE READY and the protection proof" 'grep -q "LANE READY" <<<"$out" && grep -q "protection proven" <<<"$out"'
ok "run again is safe" run
refgit() { git -c safe.directory=/fixture/forgev2.git -C /fixture/forgev2.git "$@"; }
is "main and canary unmoved, no preflight ref" '[ "$(refgit rev-parse main)" = "$BASE" ] && [ "$(refgit rev-parse ruleset-canary)" = "$BASE" ] && ! refgit show-ref | grep -q preflight'
is "accounts locked, 0700, no extra groups" '[ "$(stat -c %a /home/forgedev)" = 700 ] && [ "$(stat -c %a /home/forgev2-pl)" = 700 ] && [ "$(id -Gn forgedev)" = forgedev ] && [ "$(id -u forgedev)" = 52001 ] && passwd -S forgev2-pl | grep -q " L "'
is "checkout owned by forgedev, closed to others" '[ "$(stat -c %U /srv/src/forgev2/main)" = forgedev ] && [ $(( 8#$(stat -c %a /srv/src/forgev2/main) & 8#027 )) = 0 ]'
is "second account cannot read checkout or key" '! runuser -u forgev2-pl -- cat /srv/src/forgev2/main/README.md 2>/dev/null && ! runuser -u forgev2-pl -- cat '"$K"' 2>/dev/null'
is "no address or private key in the evidence log" '! grep -rqE "private@example|PRIVATE KEY" /root/forgev2-evidence'
rules '[]'; nr "protection removed later" "apply the protection step first"; rules "$GOOD"
start() { asdev /usr/bin/python3 /srv/forgev2/plugin/bin/forge-start --wo T-1 --repo maff0000/forgev2 --host "$HOST" --root /srv/src/forgev2/main --worktrees /srv/src/forgev2/worktrees; }
if out=$(start 2>&1); then good "real forge-start accepts the lane"; else bad "real forge-start" "$out"; fi

is "fixture shares no file with the installed engine" '[ -z "$(find /srv/forgev2 -type f -links +1 -print -quit)" ]'
echo "--- baseline engine unit tests (recorded separately; not a bootstrap check)"
for who in $([ -n "${SKIP_BASELINE:-}" ] || echo forgedev root); do
  rm -rf /tmp/unit; cp -a /srv/forgev2 /tmp/unit; chown -R "$who": /tmp/unit; h=$(getent passwd $who | cut -d: -f6)
  log=$( (cd /tmp/unit && runuser -u $who -- env -i HOME="$h" PATH=/usr/local/bin:/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 timeout 600 /usr/bin/python3 -m unittest discover -s tests 2>&1) )
  echo "BASELINE $who: $(grep -E '^Ran ' <<<"$log") / $(tail -1 <<<"$log")"
  grep -E '^(ERROR|FAIL):' <<<"$log" | sed 's/^/   /' | head -8
  grep -E '^(AssertionError|PermissionError)' <<<"$log" | cut -c1-200 | sed 's/^/   /' | head -4
done
rm -rf /tmp/unit

echo "--- rollback refusals (nothing may be removed)"
nb "engine worktree present" "worktrees present"
asdev git -C /srv/src/forgev2/main worktree remove --force /srv/src/forgev2/worktrees/T-1; asdev git -C /srv/src/forgev2/main branch -q -D forge/T-1
find /srv/src/forgev2/worktrees -mindepth 1 -delete
M=/srv/src/forgev2/main
setpriv --reuid 52001 --regid 52001 --clear-groups sleep 60 & holder=$!; sleep 1; nb "running process" "running processes"; kill $holder; wait $holder 2>/dev/null
asdev touch $M/unsaved; nb "uncommitted work" "uncommitted"; rm $M/unsaved
asdev git -C $M commit -q --allow-empty -m local; nb "unpushed commit" "unpushed"; asdev git -C $M reset -q --hard "$BASE"
asdev git -C $M checkout -q --detach; asdev git -C $M commit -q --allow-empty -m detached; nb "unpushed commit on a detached head" "unpushed"; asdev git -C $M checkout -q -f main
asdev sh -c "cd $M && echo change >>README.md && git stash -q"; nb "stash" "stashes"; asdev git -C $M stash drop -q
mkdir -p /var/spool/cron/crontabs /var/lib/systemd/linger
touch /var/spool/cron/crontabs/forgedev; nb "crontab present" "remove it deliberately"; rm /var/spool/cron/crontabs/forgedev
touch /var/lib/systemd/linger/forgev2-pl; nb "lingering enabled" "remove it deliberately"; rm /var/lib/systemd/linger/forgev2-pl
mkdir -m 1777 /srv/shared; asdev touch /srv/shared/outside; nb "file outside the expected places" "outside the expected places"; rm -r /srv/shared
echo x >/home/forgedev/unreadable; chmod 600 /home/forgedev/unreadable; nb "record the account cannot archive" "nothing removed"; rm /home/forgedev/unreadable
is "after every refusal accounts and checkout remain" 'getent passwd forgedev >/dev/null && getent passwd forgev2-pl >/dev/null && [ -d $M/.git ] && [ -f '"$K"' ]'

echo "--- rollback preserves records and excludes credentials"
asdev sh -c 'umask 077
mkdir -p .claude/projects/p .claude/backups .config/gh evidence/ENGINE-SANDBOX-TEST-001
echo EVIDENCE-MARKER >evidence/ENGINE-SANDBOX-TEST-001/run.log
echo SESSION-MARKER >.claude/projects/p/s.jsonl
echo SECRET-MARKER-1 >.claude/.credentials.json
echo SECRET-MARKER-2 >.config/gh/hosts.yml
echo SECRET-MARKER-3 >.netrc
echo SECRET-MARKER-4 >evidence/ENGINE-SANDBOX-TEST-001/.env
echo SECRET-MARKER-5 >.claude.json
echo SECRET-MARKER-6 >.claude/backups/.claude.json.backup.1
ln -s /root/rootonly link-out
mkdir -p /tmp/forgedev-scratch && echo TMP-MARKER >/tmp/forgedev-scratch/note'
cp "$K" /tmp/key.copy; keyline=$(sed -n 2p /tmp/key.copy); rm /tmp/key.copy
ok "rollback" rollback
R=$(ls -d /root/forgev2-evidence/dev-lane/rollback-* | tail -1)
is "accounts, groups, checkout, state and /srv/src removed" 'none && ! getent group forgedev >/dev/null && [ ! -e /home/forgedev ] && [ ! -e /home/forgev2-pl ] && [ ! -e /var/lib/forgev2-bootstrap ] && [ ! -e /srv/src ]'
all() { for f in "$R"/*.tar; do tar -xOf "$f"; done; }
is "evidence and session records archived" 'all | grep -qa EVIDENCE-MARKER && all | grep -qa SESSION-MARKER && all | grep -qa TMP-MARKER'
is "no credential marker or private key in any archive" '! grep -qa "SECRET-MARKER" "$R"/*.tar && ! grep -qaF "$keyline" "$R"/*.tar && ! grep -qa "PRIVATE KEY" "$R"/*.tar'
is "excluded names are listed" 'grep -q "credentials.json" "$R"/forgedev.not-archived.txt && grep -q "id_ed25519_forgev2" "$R"/forgedev.not-archived.txt'
is "a link is kept as a link; its target is not read" 'tar -tvf "$R"/forgedev.home.tar | grep -q "link-out -> /root/rootonly" && ! grep -qa ROOTONLY "$R"/*.tar'
is "temporary files archived then removed" '[ ! -e /tmp/forgedev-scratch ] && tar -tf "$R"/forgedev.outside.tar | grep -q forgedev-scratch/note'
is "archive digests verify; archives are root only" '(cd "$R" && sha256sum -c --quiet SHA256SUMS) && [ "$(stat -c "%U %a" "$R")" = "root 700" ]'
is "root file untouched" '[ "$(cat /root/rootonly)" = ROOTONLY-MARKER ]'

echo "--- rollback of a paused, partial setup"
git -c safe.directory=/fixture/forgev2.git -C /fixture/forgev2.git update-ref refs/heads/ruleset-canary "$BASE"
touch /fixture/denied
tty_run 'stand-in login code: =>ok' 'stand-in login code: =>ok' 'Type GRANTED=>later' -- "${RUN[@]}"; is "fresh run pauses" '[ $rc = 3 ]'
rm /fixture/denied
ok "rollback of the partial setup" rollback
is "partial setup removed" 'none && [ ! -e /var/lib/forgev2-bootstrap ]'

echo "--- the operator run sheet, with this container substituted for the host"
sed -e "s/^HOST=__HOST__$/HOST=$HOST/" -e "s/^MID=__MID__$/MID=$MID/" -e "s/^PIN=__PIN__$/PIN=0000000000000000000000000000000000000000/" \
    -e "s/^SHA256=__SHA256__$/SHA256=$(sha256sum "$S" | cut -d' ' -f1)/" /in/operator-run-sheet.template.sh >/root/sheet.sh
sed "s/^SHA256=.*/SHA256=$(printf '0%.0s' {1..64})/" /root/sheet.sh >/root/sheet.bad.sh
rules '[]'; rm -f /fixture/gh.calls /fixture/forgev2.git/refs/heads/ruleset-canary
out=$(bash /root/sheet.bad.sh 2>&1 </dev/null); refused "digest mismatch stops before anything" "does not match the approved digest" $?
out=$(bash /in/operator-run-sheet.template.sh 2>&1 </dev/null); refused "unsubstituted sheet is not this host" "not the designated host" $?
echo false >/fixture/gh.admin; out=$(bash /root/sheet.sh 2>&1 </dev/null); refused "gh login without administration" "does not administer" $?; echo true >/fixture/gh.admin
is "no repository change or account after those stops" '! grep -q -- "-X POST" /fixture/gh.calls && none && [ ! -e /var/lib/forgev2-bootstrap ]'
touch /fixture/denied
tty_run 'stand-in login code: =>ok' 'stand-in login code: =>ok' 'Type GRANTED=>later' -- bash /root/sheet.sh
is "sheet applies protection then pauses for the key" '[ $rc = 3 ] && grep -q "rule set protect-main applied" <<<"$out" && grep -q "PAUSED for the deploy key" <<<"$out"'
is "posted rule set is the stated one" 'python3 -I -c "import json; d=json.load(open(\"/fixture/ruleset.posted\")); assert [r[\"type\"] for r in d[\"rules\"]]==[\"update\",\"deletion\",\"non_fast_forward\"] and d[\"enforcement\"]==\"active\" and d[\"conditions\"][\"ref_name\"][\"include\"]==[\"~DEFAULT_BRANCH\",\"refs/heads/ruleset-canary\"]"'
rm /fixture/denied
tty_run -- bash /root/sheet.sh
is "second invocation completes without any prompt" '[ $rc = 0 ] && grep -q "LANE READY" <<<"$out" && grep -q "left unchanged" <<<"$out"'
is "the rule set was posted once" '[ "$(grep -c -- "-X POST repos/maff0000/forgev2/rulesets" /fixture/gh.calls)" = 1 ]'
out=$(bash /root/sheet.sh rollback 2>&1 </dev/null); rc=$?; is "sheet rollback" '[ $rc = 0 ] && none && [ ! -e /var/lib/forgev2-bootstrap ]'
is "installed engines unchanged from start to end" '[ "$(digest)" = "$BEFORE" ]'
echo "$pass passed, $fail failed"; [ "$fail" = 0 ]
