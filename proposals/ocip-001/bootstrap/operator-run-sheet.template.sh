#!/usr/bin/env bash
# OCIP-001 development lane: the single operator run sheet.
# TEMPLATE: HOST, MID, PIN and SHA256 are filled in the restricted copy, which names the host.
#
#     bash operator-run.sh             set the lane up (safe to run again after any stop)
#     bash operator-run.sh rollback    archive the two accounts' records, then remove what was created
#
# DO NOT RUN until the Architect's execution approval of this exact bootstrap commit and digest is recorded
# on ForgeV2 #7. Approval was HELD when this sheet was prepared.
#
# Run it as root, in a terminal, on the designated development host, while no delivery engine is running
# there. Running it is then the Product Owner's approval of exactly this, and nothing more:
#   1. a preflight of this host that changes nothing (it writes only a lock and a temporary directory in /run);
#   2. only if main of maff0000/forgev2 is not yet covered by a rule set: create the branch ruleset-canary
#      at the base commit and the rule set below, using this host's "gh" login (it must administer the
#      repository). EFFECT: no user or deploy key can push to main or
#      ruleset-canary, force-push or delete them; the repository administrator changes main only by merging
#      a pull request using the bypass;
#   3. create the accounts forgedev and forgev2-pl, have you sign Claude Code in to each, prove that it
#      starts, create one SSH key, pause while you add it as a deploy key WITH write access, clone into
#      /srv/src/forgev2 and prove that the new key cannot update a protected branch.
# It stops only for the two sign-ins and the deploy key. Rollback leaves the rule set in place.
# Nothing here dispatches a Work Order, merges anything or changes an installed engine.
set -euo pipefail
umask 077
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C

HOST=__HOST__
MID=__MID__
BASE=adb89037ea1f166720659e188cf4e0d5e9f4482a
PIN=__PIN__
SHA256=__SHA256__
SLUG=maff0000/forgev2
SCRIPT=proposals/ocip-001/bootstrap/bootstrap-forgev2-dev-lane.sh
API=https://api.github.com/repos/$SLUG
RULESET='{"name":"protect-main","target":"branch","enforcement":"active",
"conditions":{"ref_name":{"include":["~DEFAULT_BRANCH","refs/heads/ruleset-canary"],"exclude":[]}},
"bypass_actors":[{"actor_id":5,"actor_type":"RepositoryRole","bypass_mode":"pull_request"}],
"rules":[{"type":"update"},{"type":"deletion"},{"type":"non_fast_forward"}]}'

die() { echo "BLOCKED: $*" >&2; exit 1; }
get() { curl -q -fsS --proto '=https' --max-time 60 "$@"; }
mode=${1:-setup}
[ "$mode" = setup ] || [ "$mode" = rollback ] || die "usage: $0 [rollback]"
[ "$(id -u)" = 0 ] || die "run as root"
[ "$(uname -n)" = "$HOST" ] && [ "$(sha256sum /etc/machine-id | cut -d' ' -f1)" = "$MID" ] || die "this is not the designated host"

dir=$(mktemp -d /root/forgev2-run.XXXXXX)
trap 'rm -rf -- "$dir"' EXIT
file=$dir/bootstrap-forgev2-dev-lane.sh
get -o "$file" "https://raw.githubusercontent.com/$SLUG/$PIN/$SCRIPT" || die "could not download the bootstrap"
echo "$SHA256  $file" | sha256sum --check --status || die "the downloaded bootstrap does not match the approved digest"
boot() { bash "$file" "$1" --expect-hostname "$HOST" --expect-machine-id-sha256 "$MID" --base-sha "$BASE"; }

if [ "$mode" = rollback ]; then
  boot rollback
  exit 0
fi

echo "== 1. preflight (changes nothing; the file search can take a minute)"
boot check

protected() {
  local rules
  rules=$(get "$API/rules/branches/main") || die "could not read the rules of main"
  [[ $rules == *non_fast_forward* ]] && get "$API/git/ref/heads/ruleset-canary" >/dev/null 2>&1
}
echo "== 2. repository protection"
if protected; then
  echo "main is already covered by a rule set; repository settings are left unchanged"
else
  command -v gh >/dev/null || die "gh is needed to apply the protection"
  [ "$(gh api "repos/$SLUG" --jq .permissions.admin)" = true ] || die "this gh login does not administer $SLUG"
  gh api "repos/$SLUG/git/ref/heads/ruleset-canary" >/dev/null 2>&1 ||
    gh api -X POST "repos/$SLUG/git/refs" -f ref=refs/heads/ruleset-canary -f sha="$BASE" >/dev/null
  existing=$(gh api "repos/$SLUG/rulesets" --jq '.[] | select(.name=="protect-main") | .id')
  [ -z "$existing" ] || die "a rule set named protect-main exists but does not cover main: inspect it before continuing"
  gh api -X POST "repos/$SLUG/rulesets" --input - <<<"$RULESET" >/dev/null
  for _ in 1 2 3 4 5 6; do
    if protected; then break; fi
    sleep 5
  done
  protected || die "the rule set was created but is not yet visible on main: run this sheet again"
  echo "rule set protect-main applied"
fi

echo "== 3. development lane"
rc=0
boot run || rc=$?
case $rc in
  0) echo "DONE. Evidence: /root/forgev2-evidence/dev-lane/bootstrap.log" ;;
  3) echo "PAUSED for the deploy key: run this sheet again once it is added" ;;
  *) echo "STOPPED (see BLOCKED above): fix that cause and run again, or run with: rollback" ;;
esac
exit "$rc"
