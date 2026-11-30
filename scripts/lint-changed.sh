#!/usr/bin/env bash
# Lint changed Python under report-analyst with ruff.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO_ROOT="$(cd "$ROOT/.." && pwd)"
# shellcheck source=lib/resolve-tools.sh
source "$ROOT/scripts/lib/resolve-tools.sh"
qg_setup_path "$ROOT" "$REPO_ROOT"
cd "$ROOT"

git_root() {
  git -C "$ROOT" rev-parse --show-toplevel 2>/dev/null \
    || git -C "$REPO_ROOT" rev-parse --show-toplevel 2>/dev/null || true
}

collect_changed() {
  local base_ref="${BASE_REF:-}"
  local git_root
  git_root="$(git_root)"
  if [[ -z "$git_root" ]]; then return; fi

  if [[ -n "$base_ref" ]] && git -C "$git_root" rev-parse --verify "$base_ref" >/dev/null 2>&1; then
    git -C "$git_root" diff --name-only --diff-filter=ACMRTUXB "${base_ref}...HEAD" 2>/dev/null || true
  else
    {
      git -C "$git_root" diff --name-only --diff-filter=ACMRTUXB HEAD 2>/dev/null || true
      git -C "$git_root" diff --cached --name-only --diff-filter=ACMRTUXB 2>/dev/null || true
      git -C "$git_root" ls-files --others --exclude-standard 2>/dev/null || true
    }
  fi | sort -u
}

FILES=()
while IFS= read -r _line; do
  [[ -n "$_line" ]] && FILES+=("$_line")
done < <(
  if [[ $# -gt 0 ]]; then
    printf '%s\n' "$@"
  else
    collect_changed \
      | grep -E '^(report-analyst/)?(report_analyst|tests)/.*\.py$' \
      | sed -E 's|^report-analyst/||' \
      | sort -u
  fi
)

if [[ ${#FILES[@]} -eq 0 ]]; then
  echo "lint-changed: no report-analyst Python files to check"
  exit 0
fi

if ! qg_require_ruff; then
  echo "lint-changed: ruff not available (pip install ruff)" >&2
  exit 2
fi

echo "lint-changed: ruff check ${#FILES[@]} file(s)"

# Compare against the merge base, the same point the changed-file list uses.
MERGE_BASE=""
if [[ -n "${BASE_REF:-}" ]]; then
  MERGE_BASE="$(git merge-base "$BASE_REF" HEAD 2>/dev/null)" || MERGE_BASE=""
fi

# Without a base (e.g. the pre-commit hook), check whole files.
if [[ -z "$MERGE_BASE" ]]; then
  qg_run_ruff check "${FILES[@]}"
  exit $?
fi

# With a base, fail only on errors the change adds: a file fails when a rule has
# more findings than in its merge-base version. Counting per rule, not per line,
# keeps errors that only moved lines from counting as new.
ruff_concise() { qg_run_ruff check --output-format concise --quiet "$@"; }

FAILED=0
for f in "${FILES[@]}"; do
  rc=0
  head_out="$(ruff_concise "$f")" || rc=$?
  base_out=""
  if [[ "$rc" -le 1 ]] && git cat-file -e "$MERGE_BASE:./$f" 2>/dev/null; then
    base_out="$(git show "$MERGE_BASE:./$f" | ruff_concise --stdin-filename "$f" -)" || rc=$?
  fi
  if [[ "$rc" -gt 1 ]]; then
    echo "lint-changed: ruff failed on $f" >&2
    FAILED=1
    continue
  fi

  # One line per rule with more findings now: "<rule> <before> <now>".
  added="$(
    { sed 's/^/B /' <<<"$base_out"; sed 's/^/H /' <<<"$head_out"; } \
      | awk '$3 != "" { n[$1, $3]++; rules[$3] = 1 }
             END { for (r in rules) if (n["H", r] > n["B", r]) print r, n["B", r] + 0, n["H", r] }'
  )"
  if [[ -n "$added" ]]; then
    echo "lint-changed: new errors in $f (rule, findings before, findings now):"
    echo "$added"
    grep -F -f <(awk '{print ": " $1 " "}' <<<"$added") <<<"$head_out"
    FAILED=1
  fi
done

if [[ "$FAILED" -eq 0 ]]; then
  echo "lint-changed: no new errors compared with $BASE_REF"
fi
exit "$FAILED"
