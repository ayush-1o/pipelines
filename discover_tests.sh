#!/usr/bin/env bash
# discover_tests.sh
# =================
# Auto-detect test framework and test files in a repo.
# Writes manifest.json to the output path.
#
# Usage:
#   bash discover_tests.sh <repo_path> <output_manifest.json>

set -euo pipefail

REPO="${1:-.}"
OUTPUT="${2:-manifest.json}"

detect_framework() {
  local repo="$1"

  # Python: pytest (pyproject.toml or pytest.ini or setup.cfg or conftest.py)
  if [ -f "$repo/pyproject.toml" ] || [ -f "$repo/pytest.ini" ] || \
     [ -f "$repo/setup.cfg" ]      || [ -f "$repo/conftest.py" ]; then
    echo "pytest"; return
  fi

  # Check for test files starting with test_ or ending with _test.py
  if find "$repo" -name "test_*.py" -o -name "*_test.py" 2>/dev/null | grep -q .; then
    echo "pytest"; return
  fi

  # JavaScript/TypeScript: npm/pnpm/yarn
  if [ -f "$repo/package.json" ]; then
    if grep -q '"jest"' "$repo/package.json" 2>/dev/null; then
      echo "jest"; return
    fi
    if grep -q '"vitest"' "$repo/package.json" 2>/dev/null; then
      echo "vitest"; return
    fi
    echo "npm_test"; return
  fi

  # Go
  if find "$repo" -name "*_test.go" 2>/dev/null | grep -q .; then
    echo "go_test"; return
  fi

  # Rust
  if [ -f "$repo/Cargo.toml" ]; then
    echo "cargo_test"; return
  fi

  # Ruby
  if [ -f "$repo/Gemfile" ] || find "$repo" -name "*_spec.rb" 2>/dev/null | grep -q .; then
    echo "rspec"; return
  fi

  echo "unknown"
}

collect_test_files() {
  local repo="$1"
  local framework="$2"
  local files=()

  case "$framework" in
    pytest)
      while IFS= read -r f; do files+=("$f"); done < <(
        find "$repo" \( -name "test_*.py" -o -name "*_test.py" \) \
          ! -path "*/.venv/*" ! -path "*/__pycache__/*" ! -path "*/.git/*" \
          2>/dev/null
      )
      ;;
    jest|vitest|npm_test)
      while IFS= read -r f; do files+=("$f"); done < <(
        find "$repo" \( -name "*.test.js" -o -name "*.spec.js" \
                     -o -name "*.test.ts" -o -name "*.spec.ts" \) \
          ! -path "*/node_modules/*" ! -path "*/.git/*" \
          2>/dev/null
      )
      ;;
    go_test)
      while IFS= read -r f; do files+=("$f"); done < <(
        find "$repo" -name "*_test.go" ! -path "*/.git/*" 2>/dev/null
      )
      ;;
    cargo_test)
      # Rust test files are inline; list .rs files with #[test]
      while IFS= read -r f; do files+=("$f"); done < <(
        grep -rl "#\[test\]" "$repo" --include="*.rs" 2>/dev/null || true
      )
      ;;
    *)
      ;;
  esac

  printf '%s\n' "${files[@]:-}"
}

get_test_command() {
  local framework="$1"
  case "$framework" in
    pytest)    echo "python -m pytest --tb=short -q" ;;
    jest)      echo "npx jest --passWithNoTests" ;;
    vitest)    echo "npx vitest run" ;;
    npm_test)  echo "npm test" ;;
    go_test)   echo "go test ./..." ;;
    cargo_test) echo "cargo test" ;;
    rspec)     echo "bundle exec rspec" ;;
    *)         echo "" ;;
  esac
}

# ─── Main ─────────────────────────────────────────────────────────────────────
FRAMEWORK=$(detect_framework "$REPO")
TEST_CMD=$(get_test_command "$FRAMEWORK")

# Build JSON array of test files
FILES_JSON="["
first=1
while IFS= read -r f; do
  [ -z "$f" ] && continue
  # Make relative to repo
  rel="${f#$REPO/}"
  [ "$first" = "1" ] && first=0 || FILES_JSON+=","
  FILES_JSON+="\"$rel\""
done < <(collect_test_files "$REPO" "$FRAMEWORK")
FILES_JSON+="]"

cat > "$OUTPUT" << EOF
{
  "framework":    "$FRAMEWORK",
  "test_command": "$TEST_CMD",
  "test_files":   $FILES_JSON,
  "repo":         "$REPO"
}
EOF

echo "[discover] framework=$FRAMEWORK  command='$TEST_CMD'  manifest → $OUTPUT"
