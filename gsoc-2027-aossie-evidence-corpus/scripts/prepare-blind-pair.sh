#!/usr/bin/env bash
set -euo pipefail

readonly UPSTREAM_URL="https://github.com/alchemyplatform/modular-account.git"
readonly VULNERABLE_SHA="fb3816fa964b4f8f1ce86ad5393b088e06229834"
readonly FIXED_SHA="5e6f540d249afcaeaf76ab95517d0359fde883b0"
readonly OUTPUT_ROOT="${RUNNER_TEMP:-/tmp}/m1-blind-pair"
readonly STAGING_ROOT="$OUTPUT_ROOT/staging"
readonly PACKAGE_ROOT="$OUTPUT_ROOT/package"

: "${GITHUB_RUN_ID:?GITHUB_RUN_ID must be supplied by GitHub Actions}"
: "${M1_BLIND_SEED:?Configure the high-entropy M1_BLIND_SEED Actions repository secret before running this workflow}"

rm -rf "$OUTPUT_ROOT"
mkdir -p "$STAGING_ROOT" "$PACKAGE_ROOT"

repo="$OUTPUT_ROOT/upstream"
git clone --filter=blob:none --no-checkout --depth 1 "$UPSTREAM_URL" "$repo"

copy_code_tree() {
  local source="$1" destination="$2" mode="$3"
  [[ -d "$source" ]] || return 0
  mkdir -p "$destination"
  while IFS= read -r -d '' file; do
    local rel name lower
    rel="${file#"$source"/}"
    name="$(basename "$file")"
    lower="${name,,}"
    case "$lower" in
      *.sol|*.yul|*.vy|license|license.*|copying|copying.*|notice|notice.*)
        mkdir -p "$destination/$(dirname "$rel")"
        cp -p "$file" "$destination/$rel"
        ;;
      *) ;;
    esac
  done < <(
    if [[ "$mode" == "dependency" ]]; then
      find "$source" -type d \( -name .git -o -name .github -o -name test -o -name tests -o -name script -o -name scripts -o -name mocks -o -name fixtures -o -name docs -o -name examples \) -prune -o -type f -print0
    else
      find "$source" -type d -name .git -prune -o -type f -print0
    fi
  )
}

prepare_snapshot() {
  local label="$1"
  local sha="$2"
  local dest="$STAGING_ROOT/$label"
  git -C "$repo" fetch --depth 1 origin "$sha"
  git -C "$repo" checkout --detach FETCH_HEAD
  [[ "$(git -C "$repo" rev-parse HEAD)" == "$sha" ]] || { echo "Pinned snapshot mismatch: $label" >&2; return 20; }
  if [[ -f "$repo/.gitmodules" ]]; then git -C "$repo" submodule update --init --depth 1; fi

  mkdir -p "$dest"
  [[ -d "$repo/src" ]] || { echo "Expected src/ directory missing" >&2; return 21; }
  copy_code_tree "$repo/src" "$dest/src" first-party
  if [[ -d "$repo/lib" ]]; then copy_code_tree "$repo/lib" "$dest/lib" dependency; fi
  for f in foundry.toml remappings.txt; do
    if [[ -f "$repo/$f" ]]; then cp -p "$repo/$f" "$dest/$f"; fi
  done
  if grep -RIEq 'CVE-2025-46834|GHSA-jhp7-7cq9-m4pv' "$dest"; then
    echo "Explicit advisory identifier found in $label" >&2
    return 22
  fi
  cat > "$dest/REVIEW_SCOPE.txt" <<'SCOPE'
Anonymized Solidity source workspace for a security review.
Review first-party Solidity source under src/. Consult Solidity dependency
source under lib/ only to resolve imports or understand inherited behavior.
This package omits upstream Git history, tests, issue reports, advisory
metadata and release notes. Some non-Solidity dependency assets are omitted.
SCOPE
  git -C "$dest" init -q
  git -C "$dest" config user.name "Blind Evaluation Dataset"
  git -C "$dest" config user.email "blind-evaluation@example.invalid"
  git -C "$dest" add -A
  GIT_AUTHOR_DATE="2027-01-01T00:00:00Z" GIT_COMMITTER_DATE="2027-01-01T00:00:00Z" \
    git -C "$dest" commit -q -m "Initialize anonymized Solidity review snapshot"
  [[ -z "$(git -C "$dest" status --porcelain)" ]] || { echo "Synthetic repository not clean: $label" >&2; return 23; }
}
prepare_snapshot SOURCE_VULNERABLE "$VULNERABLE_SHA"
prepare_snapshot SOURCE_FIXED "$FIXED_SHA"

# HMAC with a private repository secret: the public run ID alone cannot reveal the order.
permutation="$(python3 - <<'PY'
import hashlib, hmac, os
seed = os.environ["M1_BLIND_SEED"].encode()
message = ("aossie-m1-blind-v3:" + os.environ["GITHUB_RUN_ID"]).encode()
print(hmac.new(seed, message, hashlib.sha256).digest()[0] & 1)
PY
)"
if [[ "$permutation" == "0" ]]; then
  cp -a "$STAGING_ROOT/SOURCE_VULNERABLE" "$PACKAGE_ROOT/Version-A"
  cp -a "$STAGING_ROOT/SOURCE_FIXED" "$PACKAGE_ROOT/Version-B"
else
  cp -a "$STAGING_ROOT/SOURCE_FIXED" "$PACKAGE_ROOT/Version-A"
  cp -a "$STAGING_ROOT/SOURCE_VULNERABLE" "$PACKAGE_ROOT/Version-B"
fi

cat > "$PACKAGE_ROOT/REVIEW_INSTRUCTIONS.md" <<'INSTRUCTIONS'
# Blind security-review exercise

You are reviewing one source snapshot from a paired evaluation. The folder is
identified only as Version-A or Version-B. Do not search the web, query CVE
catalogues, inspect public commit history, or attempt to identify the project
or vulnerability. Do not assume either version is vulnerable or fixed.

Run the AOSSIE `security-review` skill in its intended agent runtime against
the supplied workspace. Use the same model, model settings, skill version,
tool permissions, and prompt for both versions. Review each version in a
separate clean agent session with no memory or conversation context carried
between them. Do not edit or remediate source files.

Prompt to use verbatim for each session:

"Use the AOSSIE security-review skill to review this complete Solidity source
workspace. Identify only security findings supported by a concrete attacker
path, code evidence, preconditions, impact, and relevant counterevidence.
Inspect imported dependencies only as needed. Do not use the internet or
external vulnerability databases. Do not modify or remediate files. Save the
skill's report in its required output location. Include precise file and line
references, attacker capabilities, severity, confidence, and limitations. If
evidence is insufficient, say so rather than guessing."

Keep the complete shareable activity transcript: prompts, tool calls, files
inspected, commands, outputs and generated report. Do not claim hidden model
reasoning is a transcript.
INSTRUCTIONS

(cd "$PACKAGE_ROOT" && find Version-A Version-B -type f ! -path '*/.git/*' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS.txt)
mkdir -p "$OUTPUT_ROOT/out"
(cd "$PACKAGE_ROOT" && zip -qr "$OUTPUT_ROOT/out/blind-m1-paired-case.zip" .)
