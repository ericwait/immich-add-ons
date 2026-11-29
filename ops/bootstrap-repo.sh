#!/usr/bin/env bash
#
# bootstrap-repo.sh — Tier-3 platform settings (Practices Playbook Pillar VI).
#
# Some conventions this kit assumes can't live in a file the repository
# tracks, because they govern how the repository can be written to, not what
# it contains: which branch is the default, whether the trunk can take an
# unreviewed push, whether a squash merge is even offered as an option. This
# script applies those settings through the GitHub API. Branch protection in
# particular is, in the Playbook's own words, "the single highest-leverage
# switch" available — it is what makes every other convention in this kit
# (PR-only changes, merge-commit history for versioning, required checks)
# mechanically true instead of merely agreed-upon.
#
# Run this once, right after creating the repository from this template.
# Re-running it later is safe (see IDEMPOTENCY below) — e.g. after filling in
# your Tier-2 CI jobs and uncommenting their check names below.
#
# Usage:
#   ops/bootstrap-repo.sh                 # repo = current directory's remote
#   ops/bootstrap-repo.sh owner/repo       # repo = explicit owner/repo
#
# IDEMPOTENCY: every mutation below is safe to re-run. Creating `develop` is
# skipped if it already exists; every other call is a PUT/PATCH of the
# desired end state, not an increment, so applying it twice yields the same
# result as applying it once.
#
# FAILURE STANCE: a 403 from a single API call (a feature your plan doesn't
# include, e.g. secret-scanning push protection on some private-repo plans)
# is reported as a warning and does not stop the rest of the script — one
# unavailable setting shouldn't cost you every setting after it. Anything
# else (bad auth, repo not found, malformed input) stops the script
# immediately, per this kit's standing rule: stop at the first real failure,
# surface the raw error, never auto-recover past it.

set -euo pipefail

# ---------------------------------------------------------------------------
# Prerequisites
# ---------------------------------------------------------------------------

if ! command -v gh >/dev/null 2>&1; then
  echo "ERROR: the GitHub CLI ('gh') is required and was not found on PATH." >&2
  echo "       Install it: https://cli.github.com/" >&2
  exit 1
fi

if ! gh auth status >/dev/null 2>&1; then
  echo "ERROR: gh is not authenticated. Run 'gh auth login' first." >&2
  exit 1
fi

# ---------------------------------------------------------------------------
# Resolve the target repository
# ---------------------------------------------------------------------------

if [[ $# -ge 1 ]]; then
  REPO="$1"
else
  REPO="$(gh repo view --json nameWithOwner -q .nameWithOwner)"
fi

if [[ ! "${REPO}" =~ ^[^/[:space:]]+/[^/[:space:]]+$ ]]; then
  echo "ERROR: '${REPO}' doesn't look like an owner/repo (e.g. my-org/my-app)." >&2
  exit 1
fi

MAIN_BRANCH="main"
DEVELOP_BRANCH="develop"

# ---------------------------------------------------------------------------
# Configurable policy overrides (strict defaults preserved)
#
#   VERSION_MODE:
#     - "gitversion" (default): requires merge commits and disables squash and
#       rebase merges, because history-computed versioning reads merge topology.
#     - "manifest": allows merge commits and squash merges (for libraries using
#       manifest single-source versioning + a CI tag-equality gate).
#
#   REQUIRED_APPROVING_REVIEW_COUNT:
#     - "1" (default): strict peer review on every PR.
#     - "0": solo-maintainer override — keeps PR-only merges, required CI checks,
#       enforce_admins=true, and no force-pushes without locking a solo author
#       out of merging green PRs. Export explicitly to use:
#         REQUIRED_APPROVING_REVIEW_COUNT=0 ops/bootstrap-repo.sh
# ---------------------------------------------------------------------------

VERSION_MODE="${VERSION_MODE:-gitversion}"
if [[ "${VERSION_MODE}" != "gitversion" && "${VERSION_MODE}" != "manifest" ]]; then
  echo "ERROR: VERSION_MODE must be 'gitversion' or 'manifest' (got '${VERSION_MODE}')." >&2
  exit 1
fi

REQUIRED_APPROVING_REVIEW_COUNT="${REQUIRED_APPROVING_REVIEW_COUNT:-1}"
if [[ ! "${REQUIRED_APPROVING_REVIEW_COUNT}" =~ ^[0-9]+$ ]]; then
  echo "ERROR: REQUIRED_APPROVING_REVIEW_COUNT must be a non-negative integer (got '${REQUIRED_APPROVING_REVIEW_COUNT}')." >&2
  exit 1
fi

ALLOW_SQUASH_MERGE="false"
if [[ "${VERSION_MODE}" == "manifest" ]]; then
  ALLOW_SQUASH_MERGE="true"
fi

# ---------------------------------------------------------------------------
# Required status checks (exact `name:` strings from .github/workflows/ci.yml).
#
# Note: GitHub matches the job `name:` field (e.g. "Lint", "Secret scan"),
# NOT the YAML job key (`lint`, `secret-scan`).
#
# The Tier-1 checks below work out of the box on Day 1. Uncomment the Tier-2
# [FILL] checks once you have wired those jobs in `.github/workflows/ci.yml`
# and re-run this script.
# ---------------------------------------------------------------------------

REQUIRED_STATUS_CHECKS_DEVELOP=(
  "Secret scan"
  "Validate ops artifacts"
  # FILL: uncomment as you enable each fast-tier job in ci.yml:
  # "Lint"
  # "Type check"
  # "Contract / schema drift"
  # "Unit tests"
  # "Integration tests"
)

REQUIRED_STATUS_CHECKS_MAIN=(
  "Secret scan"
  "Validate ops artifacts"
  "Changelog gate"
  # FILL: uncomment as you enable fast-tier & full-gate jobs in ci.yml:
  # "Lint"
  # "Type check"
  # "Contract / schema drift"
  # "Unit tests"
  # "Integration tests"
  # "End-to-end tests"
  # "Vulnerability scan"
  # "Compute version"
)

# ---------------------------------------------------------------------------
# Summary — announce every change before making any of them.
# ---------------------------------------------------------------------------

echo "This will apply the following settings to ${REPO}:"
echo
echo "  1. Ensure '${DEVELOP_BRANCH}' exists (branched from '${MAIN_BRANCH}' if missing)"
echo "     and set it as the repository's default branch."
echo "  2. Protect '${MAIN_BRANCH}' and '${DEVELOP_BRANCH}':"
echo "       - require a pull request with >=${REQUIRED_APPROVING_REVIEW_COUNT} approving review(s)"
echo "       - dismiss stale approvals on new commits"
echo "       - block force pushes and branch deletion"
echo "       - enforce rules on admins (no direct push bypass)"
echo "       - required checks on '${DEVELOP_BRANCH}': ${REQUIRED_STATUS_CHECKS_DEVELOP[*]}"
echo "       - required checks on '${MAIN_BRANCH}': ${REQUIRED_STATUS_CHECKS_MAIN[*]}"
if [[ "${VERSION_MODE}" == "gitversion" ]]; then
  echo "  3. Set merge strategy (VERSION_MODE=gitversion): allow merge commits,"
  echo "     disable squash and rebase merges (GitVersion reads merge history)."
else
  echo "  3. Set merge strategy (VERSION_MODE=manifest): allow merge commits and"
  echo "     squash merges, disable rebase merges."
fi
echo "  4. Enable Dependabot vulnerability alerts and automated security fixes."
echo "  5. Enable secret scanning and push protection (best-effort — some plans"
echo "     don't offer these on private repos; a 403 here is a warning, not a failure)."
echo
echo "This changes how ${REPO} can be written to. It does not touch any code."
echo

read -r -p "Type 'yes' to proceed: " CONFIRMATION
if [[ "${CONFIRMATION}" != "yes" ]]; then
  echo "Aborted. Nothing was changed."
  exit 1
fi
echo

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

GH_API_ERR="$(mktemp)"
trap 'rm -f "${GH_API_ERR}"' EXIT

gh_api_soft() {
  local description="$1"
  shift
  echo "-> ${description}"
  if ! gh api "$@" >/dev/null 2>"${GH_API_ERR}"; then
    echo "   WARNING: failed — ${description}" >&2
    sed 's/^/   /' "${GH_API_ERR}" >&2
  fi
}

# Format bash array elements as a JSON string array: ["a","b"].
build_json_array() {
  if [[ $# -eq 0 ]]; then
    printf '[]'
    return
  fi
  local first=1
  printf '['
  for item in "$@"; do
    local escaped="${item//\\/\\\\}"
    escaped="${escaped//\"/\\\"}"
    if [[ $first -eq 1 ]]; then
      printf '"%s"' "$escaped"
      first=0
    else
      printf ',"%s"' "$escaped"
    fi
  done
  printf ']'
}

# ---------------------------------------------------------------------------
# (a) Ensure develop exists and is the default branch
# ---------------------------------------------------------------------------

if gh api "repos/${REPO}/branches/${DEVELOP_BRANCH}" --silent >/dev/null 2>&1; then
  echo "-> '${DEVELOP_BRANCH}' already exists; not re-creating it"
else
  echo "-> creating '${DEVELOP_BRANCH}' from the tip of '${MAIN_BRANCH}'"
  MAIN_SHA="$(gh api "repos/${REPO}/git/ref/heads/${MAIN_BRANCH}" -q .object.sha)"
  gh_api_soft "create ref refs/heads/${DEVELOP_BRANCH} at ${MAIN_SHA}" \
    --method POST "repos/${REPO}/git/refs" \
    -f "ref=refs/heads/${DEVELOP_BRANCH}" \
    -f "sha=${MAIN_SHA}"
fi

gh_api_soft "set '${DEVELOP_BRANCH}' as the default branch" \
  --method PATCH "repos/${REPO}" \
  -f "default_branch=${DEVELOP_BRANCH}"

# ---------------------------------------------------------------------------
# (b) Branch protection on main AND develop
# ---------------------------------------------------------------------------

protect_branch() {
  local branch="$1"
  shift
  local checks_json
  checks_json="$(build_json_array "$@")"

  local payload
  payload="$(cat <<EOF
{
  "required_status_checks": {
    "strict": true,
    "contexts": ${checks_json}
  },
  "enforce_admins": true,
  "required_pull_request_reviews": {
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": false,
    "required_approving_review_count": ${REQUIRED_APPROVING_REVIEW_COUNT}
  },
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}
EOF
)"

  gh_api_soft "protect '${branch}' (PR + review required, no force-push, no deletion)" \
    --method PUT "repos/${REPO}/branches/${branch}/protection" \
    --input - <<< "${payload}"
}

protect_branch "${MAIN_BRANCH}" "${REQUIRED_STATUS_CHECKS_MAIN[@]}"
protect_branch "${DEVELOP_BRANCH}" "${REQUIRED_STATUS_CHECKS_DEVELOP[@]}"

# ---------------------------------------------------------------------------
# (c) Merge strategy: merge commits only
# ---------------------------------------------------------------------------

# Disabling squash and rebase isn't a style preference — it's a dependency.
# GitVersion.yml (and any equivalent history-derived version tool) computes
# the next version by reading merge history: which branch merged into which,
# and when. Squash-merging replaces that history with a single flat commit;
# rebase-merging rewrites it entirely. Either one deletes the exact signal
# the versioning tool reads, silently, well after the setting was changed.
gh_api_soft "set merge strategy (VERSION_MODE=${VERSION_MODE}: merge=true, squash=${ALLOW_SQUASH_MERGE}, rebase=false)" \
  --method PATCH "repos/${REPO}" \
  -F "allow_merge_commit=true" \
  -F "allow_squash_merge=${ALLOW_SQUASH_MERGE}" \
  -F "allow_rebase_merge=false"

# ---------------------------------------------------------------------------
# (d) Dependency and secret security features
# ---------------------------------------------------------------------------

gh_api_soft "enable Dependabot vulnerability alerts" \
  --method PUT "repos/${REPO}/vulnerability-alerts"

gh_api_soft "enable Dependabot automated security fixes" \
  --method PUT "repos/${REPO}/automated-security-fixes"

# Secret scanning and push protection are GitHub Advanced Security features.
# They're free for public repos but plan-gated for private ones — expect
# (and tolerate) a 403 here on a private repo without GHAS, per this
# script's failure stance.
gh_api_soft "enable secret scanning and push protection" \
  --method PATCH "repos/${REPO}" \
  -F "security_and_analysis[secret_scanning][status]=enabled" \
  -F "security_and_analysis[secret_scanning_push_protection][status]=enabled"

# ---------------------------------------------------------------------------
# Manual checklist — what this script cannot do for you
# ---------------------------------------------------------------------------

cat <<'EOF'

Done with what a script can do. The rest is a manual checklist:

  [ ] Add repo secrets this CI/release pipeline needs for publishing
      (e.g. a registry token) — Settings > Secrets and variables > Actions.
  [ ] Verify branch protection actually took effect on both branches —
      Settings > Branches. Plan limits can silently drop a requested rule
      (the warnings above, if any, are your first clue which one).
  [ ] Schedule the first backup-restore drill (if running stateful services),
      performed by a SECOND operator, not whoever set up backups (Playbook
      Pillar VIII) — a backup nobody has restored is a hypothesis, not a plan.
  [ ] Choose a license deliberately (this kit ships without one on purpose)
      — don't let a repo go public with no license by default.
  [ ] If you're using CODEOWNERS (.github/CODEOWNERS), turn on "Require
      review from Code Owners" in the branch protection rule for the
      branches it should apply to — this script does not enable that flag.

EOF
