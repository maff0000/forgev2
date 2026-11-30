#!/usr/bin/env bash
# Runs inside a disposable container. GitHub and Claude Code are stand-ins; accounts, files and Git are real.
set -u
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq >/dev/null && apt-get install -y -qq git openssh-client bubblewrap socat procps python3 iproute2 ca-certificates >/dev/null || { echo "setup failed"; exit 2; }
echo "image: $(. /etc/os-release; echo "$PRETTY_NAME"), $(git --version), $(bash --version | head -1 | cut -d' ' -f4)"
head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \n' >/etc/machine-id; echo >>/etc/machine-id
mkdir -p /fixture; chmod 755 /fixture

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
cat >/usr/local/bin/claude <<'EOF'
#!/bin/sh
case "$1 $2" in
  "--version ") echo "0.0.0 (stand-in)"; exit 0 ;;
  "auth status") if [ -e "$HOME/.stand-in-login" ]; then echo '{"loggedIn": true, "authMethod": "claude.ai", "email": "private@example.invalid"}'; exit 0; fi
                 echo '{"loggedIn": false}'; exit 1 ;;
esac
[ -e /fixture/refuse-start ] && { echo '{"type":"result","is_error":true,"result":"refused"}'; exit 1; }
echo '{"type":"result","subtype":"success","is_error":false,"result":"READY"}'
EOF
chmod 755 /usr/bin/ssh /usr/local/bin/claude

ENGINE_SHA=adb89037ea1f166720659e188cf4e0d5e9f4482a
git clone -q https://github.com/maff0000/forgev2.git /srv/forgev2 && git -C /srv/forgev2 reset -q --hard "$ENGINE_SHA" || { echo "engine fetch failed"; exit 2; }
chmod -R go+rX /srv/forgev2
git clone -q --bare /srv/forgev2 /fixture/forgev2.git
BASE=$(git -C /srv/forgev2 rev-parse HEAD); echo "engine under test: real ForgeV2 at $BASE"
HOST=$(uname -n); MID=$(sha256sum /etc/machine-id | cut -d' ' -f1)
echo maff0000/forgev2 >/fixture/greeting
S=/in/bootstrap-forgev2-dev-lane.sh
ID=(--expect-hostname "$HOST" --expect-machine-id-sha256 "$MID" --base-sha "$BASE")
pass=0; fail=0
ok()   { local n=$1; shift; if out=$(bash $S "$@" 2>&1); then echo "PASS  $n"; pass=$((pass+1)); else echo "FAIL  $n :: $out"; fail=$((fail+1)); fi; }
no()   { local n=$1 want=$2; shift 2; if out=$(bash $S "$@" 2>&1); then echo "FAIL  $n (was allowed)"; fail=$((fail+1))
         elif grep -qF -- "$want" <<<"$out"; then echo "PASS  $n -> $(grep -m1 BLOCKED <<<"$out")"; pass=$((pass+1)); else echo "FAIL  $n :: $out"; fail=$((fail+1)); fi; }
is()   { local n=$1; shift; if eval "$*"; then echo "PASS  $n"; pass=$((pass+1)); else echo "FAIL  $n"; fail=$((fail+1)); fi; }
none() { ! getent passwd forgedev >/dev/null && ! getent passwd forgev2-pl >/dev/null && [ ! -e /srv/src/forgev2 ]; }
engine_digest() { find /srv/forgev2 -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum; }
BEFORE=$(engine_digest)

no "wrong host name" "host name is not" check --expect-hostname other --expect-machine-id-sha256 "$MID" --base-sha "$BASE"
no "wrong machine identity" "machine identity is not" accounts --expect-hostname "$HOST" --expect-machine-id-sha256 "$(printf '0%.0s' {1..64})" --base-sha "$BASE"
no "identity not supplied" "not supplied" accounts --base-sha "$BASE"
no "abbreviated base" "full commit id" check --expect-hostname "$HOST" --expect-machine-id-sha256 "$MID" --base-sha "${BASE:0:7}"
no "engine at another commit" "not at the base commit" accounts --expect-hostname "$HOST" --expect-machine-id-sha256 "$MID" --base-sha "$(printf 'a%.0s' {1..40})"
git config --system url.https://evil.invalid/.insteadOf git@github.com:
no "system URL rewrite" "rewrites URLs" accounts "${ID[@]}"
git config --system --remove-section url.https://evil.invalid/
chmod 775 /usr/local/bin/claude; no "writable claude binary" "not group or world writable" accounts "${ID[@]}"; chmod 755 /usr/local/bin/claude
is "refusals created nothing" 'none && [ ! -e /var/lib/forgev2-bootstrap ]'
useradd forgedev; no "foreign account present" "not ours" accounts "${ID[@]}"
no "rollback with no record" "no record" rollback "${ID[@]}"; is "foreign account kept" 'getent passwd forgedev >/dev/null'; userdel forgedev
no "launch check before accounts" "not created by this script" launch-check "${ID[@]}"

ok "preflight" check "${ID[@]}"
ok "accounts" accounts "${ID[@]}"
is "accounts locked, 0700, no extra groups" '[ "$(stat -c %a /home/forgedev)" = 700 ] && [ "$(stat -c %a /home/forgev2-pl)" = 700 ] && [ "$(id -Gn forgedev)" = forgedev ] && passwd -S forgev2-pl | grep -q " L "'
no "second accounts run" "already present" accounts "${ID[@]}"
no "key before launch check" "launch-check has not passed" key "${ID[@]}"
no "not logged in" "not logged in" launch-check "${ID[@]}"
for u in forgedev forgev2-pl; do runuser -u "$u" -- touch "/home/$u/.stand-in-login"; done
touch /fixture/refuse-start; no "start refused" "did not start" launch-check "${ID[@]}"
no "no key after refused start" "launch-check has not passed" key "${ID[@]}"
is "no key or checkout exists" '[ ! -e /home/forgedev/.ssh ] && [ ! -e /srv/src ]'; rm /fixture/refuse-start
ok "launch check" launch-check "${ID[@]}"
no "checkout before key" "no key" checkout "${ID[@]}"
ok "key" key "${ID[@]}"
is "key 0600, .ssh 0700, owned by forgedev" '[ "$(stat -c "%U %a" /home/forgedev/.ssh/id_ed25519_forgev2)" = "forgedev 600" ] && [ "$(stat -c "%U %a" /home/forgedev/.ssh)" = "forgedev 700" ]'
no "key not replaced" "already exists" key "${ID[@]}"
chown -R forgedev:forgedev /fixture/forgev2.git
touch /fixture/denied; no "grant not made" "does not authenticate" checkout "${ID[@]}"; rm /fixture/denied
echo maff0000/other >/fixture/greeting; no "key bound to another repository" "does not authenticate" checkout "${ID[@]}"; echo maff0000/forgev2 >/fixture/greeting
runuser -u forgedev -- env HOME=/home/forgedev git config --global url.x.insteadOf git@github.com:
no "account URL rewrite" "rewrites URLs" checkout "${ID[@]}"; rm /home/forgedev/.gitconfig
chmod 644 /home/forgedev/.ssh/id_ed25519_forgev2; no "loose key mode" "private key owner or mode" checkout "${ID[@]}"; chmod 600 /home/forgedev/.ssh/id_ed25519_forgev2
touch /fixture/readonly; no "read-only grant" "push access refused" checkout "${ID[@]}"; rm /fixture/readonly
is "incomplete checkout removed" '[ ! -e /srv/src/forgev2 ]'
ok "checkout" checkout "${ID[@]}"
is "checkout owned by forgedev, no group write or world access" '[ "$(stat -c "%U %a" /srv/src/forgev2/main)" = "forgedev 750" ] || [ "$(stat -c "%U %a" /srv/src/forgev2/main)" = "forgedev 700" ]'
is "no preflight ref created" '! git -c safe.directory=/fixture/forgev2.git -C /fixture/forgev2.git show-ref | grep -q preflight'
is "second account cannot read checkout or key" '! runuser -u forgev2-pl -- cat /srv/src/forgev2/main/README.md 2>/dev/null && ! runuser -u forgev2-pl -- cat /home/forgedev/.ssh/id_ed25519_forgev2 2>/dev/null'
is "no address or private key in evidence" '! grep -rqE "private@example|PRIVATE KEY" /root/forgev2-evidence'
asdev() { (cd /home/forgedev && runuser -u forgedev -- env -i HOME=/home/forgedev USER=forgedev PATH=/usr/local/bin:/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 "$@"); }
start() { asdev /usr/bin/python3 /srv/forgev2/plugin/bin/forge-start --wo T-1 --repo maff0000/forgev2 --host "$HOST" --root /srv/src/forgev2/main --worktrees /srv/src/forgev2/worktrees; }
if out=$(start 2>&1); then echo "PASS  real forge-start accepts the lane"; pass=$((pass+1)); else echo "FAIL  real forge-start :: $out"; fail=$((fail+1)); fi
no "rollback with an engine worktree" "worktrees present" rollback "${ID[@]}"
asdev git -C /srv/src/forgev2/main worktree remove --force /srv/src/forgev2/worktrees/T-1; asdev git -C /srv/src/forgev2/main branch -q -D forge/T-1
find /srv/src/forgev2/worktrees -mindepth 1 -delete
for who in forgedev root; do
  rm -rf /tmp/unit; cp -a /srv/forgev2 /tmp/unit; chown -R "$who": /tmp/unit; h=$(getent passwd $who | cut -d: -f6)
  log=$( (cd /tmp/unit && runuser -u $who -- env -i HOME="$h" PATH=/usr/local/bin:/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 timeout 600 python3 -m unittest discover -s tests 2>&1) )
  echo "BASELINE unit tests as $who: $(grep -E '^Ran ' <<<"$log") $(tail -1 <<<"$log")"
  grep -E '^(ERROR|FAIL):' <<<"$log" | sed -E 's/\(.*//' | sort | uniq -c | head -8 | sed 's/^/   /'
done
rm -rf /tmp/unit
runuser -u forgedev -- sleep 30 & sleep 1; no "rollback with running process" "running processes" rollback "${ID[@]}"; pkill -u forgedev sleep; wait 2>/dev/null
runuser -u forgedev -- touch /srv/src/forgev2/main/unsaved; no "rollback with uncommitted work" "uncommitted" rollback "${ID[@]}"; rm /srv/src/forgev2/main/unsaved
runuser -u forgedev -- env HOME=/home/forgedev git -C /srv/src/forgev2/main commit -q --allow-empty -m local
no "rollback with unpushed commit" "unpushed" rollback "${ID[@]}"
runuser -u forgedev -- env HOME=/home/forgedev git -C /srv/src/forgev2/main reset -q --hard "$BASE"
runuser -u forgedev -- mkdir /srv/src/forgev2/worktrees/w; no "rollback with a worktree" "worktrees present" rollback "${ID[@]}"; rmdir /srv/src/forgev2/worktrees/w
ok "rollback" rollback "${ID[@]}"
is "accounts, checkout and state removed; evidence kept" 'none && [ ! -e /var/lib/forgev2-bootstrap ] && [ ! -e /srv/src ] && [ -s /root/forgev2-evidence/dev-lane/bootstrap.log ]'
is "installed engine unchanged" '[ "$(engine_digest)" = "$BEFORE" ]'
echo "$pass passed, $fail failed"; [ "$fail" = 0 ]
