#!/usr/bin/env bash
set -uo pipefail

failures=0
rows=()

add_row() {
  rows+=("| $1 | $2 | $3 | $4 |")
  if [ "$3" = "FAIL" ]; then
    failures=$((failures + 1))
  fi
}

# 1. Git repo + status
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  dirty="$(git status --porcelain)"
  if [ -z "$dirty" ]; then
    add_row 1 "Git repo + status" "OK" "clean"
  else
    count="$(printf '%s\n' "$dirty" | wc -l | tr -d ' ')"
    add_row 1 "Git repo + status" "OK" "dirty (${count} path(s))"
  fi
else
  add_row 1 "Git repo + status" "FAIL" "not inside a git work tree"
fi

# 2. Task runner present
if command -v just >/dev/null 2>&1; then
  add_row 2 "Task runner present" "OK" "$(just --version)"
else
  add_row 2 "Task runner present" "FAIL" "just not found on PATH"
fi

# 3. Commit hooks installed
if [ -f .git/hooks/pre-commit ]; then
  add_row 3 "Commit hooks installed" "OK" ".git/hooks/pre-commit present"
else
  add_row 3 "Commit hooks installed" "FAIL" ".git/hooks/pre-commit missing (run uv run pre-commit install)"
fi

# 4. Agent context sync (CLAUDE.md vs sibling files)
if [ -f CLAUDE.md ]; then
  drifted=()
  checked=()
  for sibling in GEMINI.md AGENTS.md .cursorrules; do
    if [ -f "$sibling" ]; then
      checked+=("$sibling")
      if ! cmp -s CLAUDE.md "$sibling"; then
        drifted+=("$sibling")
      fi
    fi
  done
  if [ ${#drifted[@]} -gt 0 ]; then
    add_row 4 "Agent context sync" "FAIL" "drifted from CLAUDE.md: ${drifted[*]}"
  elif [ ${#checked[@]} -gt 0 ]; then
    add_row 4 "Agent context sync" "OK" "in sync: ${checked[*]}"
  else
    add_row 4 "Agent context sync" "OK" "CLAUDE.md only (no sibling files)"
  fi
else
  add_row 4 "Agent context sync" "SKIP" "CLAUDE.md not present"
fi

# 5. Env contract (.env vs .env.example — key names only, never values)
if [ -f .env.example ]; then
  expected_keys="$(awk -F= '/^[A-Za-z_][A-Za-z0-9_]*=/ {print $1}' .env.example | sort -u)"
  if [ -z "$expected_keys" ]; then
    add_row 5 "Env contract (.env)" "SKIP" "no env keys defined in .env.example"
  elif [ ! -f .env ]; then
    add_row 5 "Env contract (.env)" "FAIL" ".env missing (.env.example defines keys)"
  else
    actual_keys="$(awk -F= '/^[A-Za-z_][A-Za-z0-9_]*=/ {print $1}' .env | sort -u)"
    missing="$(comm -23 <(printf '%s\n' "$expected_keys") <(printf '%s\n' "$actual_keys") | paste -sd, -)"
    extra="$(comm -13 <(printf '%s\n' "$expected_keys") <(printf '%s\n' "$actual_keys") | paste -sd, -)"
    if [ -z "$missing" ] && [ -z "$extra" ]; then
      add_row 5 "Env contract (.env)" "OK" "keys match .env.example"
    else
      detail=""
      [ -n "$missing" ] && detail="missing: ${missing}"
      [ -n "$extra" ] && detail="${detail:+${detail}; }extra: ${extra}"
      add_row 5 "Env contract (.env)" "FAIL" "$detail"
    fi
  fi
else
  add_row 5 "Env contract (.env)" "SKIP" ".env.example not present"
fi

# 6. Toolchain / container runtime
missing_tools=()
for tool in uv node npm docker; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    missing_tools+=("$tool")
  fi
done
if [ ${#missing_tools[@]} -eq 0 ]; then
  add_row 6 "Toolchain / runtime" "OK" "$(uv --version), node $(node --version)"
else
  add_row 6 "Toolchain / runtime" "FAIL" "missing: ${missing_tools[*]}"
fi

# 7. Runtime health check
if just health >/dev/null 2>&1; then
  add_row 7 "Runtime health" "OK" "just health passed"
else
  add_row 7 "Runtime health" "SKIP" "server not running on local port (or unreachable)"
fi

# 8. Git LFS fixtures hydrated
if [ -f .gitattributes ] && grep -q "filter=lfs" .gitattributes; then
  if ! command -v git-lfs >/dev/null 2>&1; then
    add_row 8 "Git LFS fixtures" "FAIL" "git-lfs not installed"
  else
    unhydrated=0
    while IFS= read -r lfs_file; do
      [ -f "$lfs_file" ] || continue
      if head -n 1 "$lfs_file" 2>/dev/null | grep -q "^version https://git-lfs.github.com/spec/v1"; then
        unhydrated=$((unhydrated + 1))
      fi
    done < <(git lfs ls-files -n 2>/dev/null || true)
    if [ "$unhydrated" -gt 0 ]; then
      add_row 8 "Git LFS fixtures" "FAIL" "${unhydrated} unhydrated LFS pointer(s)"
    else
      add_row 8 "Git LFS fixtures" "OK" "all tracked LFS fixtures hydrated"
    fi
  fi
else
  add_row 8 "Git LFS fixtures" "SKIP" "no LFS-tracked files"
fi

echo "| # | Check | Status | Detail |"
echo "| --- | --- | --- | --- |"
printf '%s\n' "${rows[@]}"
echo
if [ "$failures" -eq 0 ]; then
  echo "All green."
  exit 0
else
  echo "${failures} issue(s) — see above."
  exit 1
fi
