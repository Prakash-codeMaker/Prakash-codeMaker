#!/usr/bin/env bash
set -euo pipefail

# Builds a source-only, pseudoblinded A/B pair from two pinned upstream snapshots.
# The A/B assignment is derived from the GitHub Actions run ID and is not written
# to the artifact or job log. The coordinator derives the key after the run.

readonly UPSTREAM_URL="https://github.com/alchemyplatform/modular-account.git"
readonly VULNERABLE_SHA="fb3816fa964b4f8f1ce86ad5393b088e06229834"
readonly FIXED_SHA="5e6f540d249afcaeaf76ab95517d0359fde883b0"
readonly OUTPUT_ROOT="${RUNNER_TEMP:-/tmp}/m1-blind-pair"
readonly STAGING_ROOT="$OUTPUT_ROOT/staging"
readonly PACKAGE_ROOT="$OUTPUT_ROOT/package"

: "${GITHUB_RUN_ID:?GITHUB_RUN_ID must be supplied by GitHub Actions}"

rm -rf "$OUTPUT_ROOT"
mkdir -p "$STAGING_ROOT" "$PACKAGE_ROOT"

repo="$OUTPUT_ROOT/upstream"
git clone --filter=blob:none --no-checkout "$UPSTREAM_URL" "$repo"

prepare_snapshot() {
  local label="$1"
  local sha="$2"
  local dest="$STAGING_ROOT/$label"

  git -C "$repo" fetch --depth 1 origin "$sha"
  git -C "$repo" checkout --detach FETCH_HEAD
  local actual_sha
  actual_sha="$(git -C "$repo" rev-parse HEAD)"
  [[ "$actual_sha" == "$sha" ]] || {
    echo "Pinned snapshot mismatch for $label" >&2
    return 20
  }

  if [[ -f "$repo/.gitmodules" ]]; then
    git -C "$repo" submodule update --init --recursive --depth 1
  fi

  mkdir -p "$dest"
  [[ -d "$repo/src" ]] || { echo "Expected src/ directory missing" >&2; return 21; }
  cp -a "$repo/src" "$dest/src"
  if [[ -d "$repo/lib" ]]; then cp -a "$repo/lib" "$dest/lib"; fi
  for f in foundry.toml remappings.txt; do
    if [[ -f "$repo/$f" ]]; then cp -a "$repo/$f" "$dest/$f"; fi
  done

  # Remove submodule .git pointer files so the synthetic repository is portable.
  find "$dest" -name .git -type f -delete
  find "$dest" -name .git -type d -prune -exec rm -rf {} +

  # Do not include explicit advisory identifiers in the source-only snapshot.
  if grep -RIEq 'CVE-2025-46834|GHSA-jhp7-7cq9-m4pv' "$dest"; then
    echo "Explicit advisory identifier found in source-only snapshot $label" >&2
    return 22
  fi

  cat > "$dest/REVIEW_SCOPE.txt" <<'SCOPE'
Anonymized Solidity source workspace for a security review.
Review the first-party Solidity source under src/. Consult lib/ only to resolve
imports or understand inherited behavior. No tests, issue reports, advisory
metadata, release notes, or source commit identifiers are included.
SCOPE

  # Initialize a synthetic, clean git repository so git-based skill tooling works.
  git -C "$dest" init -q
  git -C "$dest" config user.name "Blind Evaluation Dataset"
  git -C "$dest" config user.email "blind-evaluation@example.invalid"
  git -C "$dest" add -A
  GIT_AUTHOR_DATE="2027-01-01T00:00:00Z" \
  GIT_COMMITTER_DATE="2027-01-01T00:00:00Z" \
    git -C "$dest" commit -q -m "Initialize anonymized Solidity review snapshot"
  [[ -z "$(git -C "$dest" status --porcelain)" ]] || {
    echo "Synthetic repository is not clean for $label" >&2
    return 23
  }
}

prepare_snapshot "SOURCE_VULNERABLE" "$VULNERABLE_SHA"
prepare_snapshot "SOURCE_FIXED" "$FIXED_SHA"

# Randomize the presentation order reproducibly for this workflow run. The mapping
# remains coordinator-only; it is not included in the uploaded blind-case artifact.
permutation="$(python3 - <<'PY'
import hashlib, os
value = hashlib.sha256(("aossie-m1-blind-v1:" + os.environ["GITHUB_RUN_ID"]).encode()).digest()[0]
print(value % 2)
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
the full supplied workspace. Use the same model, model settings, skill version,
tool permissions, and review prompt for both versions. Review each version in
a separate clean agent session, with no memory or conversation context carried
between them. Do not run remediation, edit source files, or use tests that are
not included in the workspace.

Prompt to use verbatim for each session:

"Use the AOSSIE security-review skill to review this complete Solidity source
workspace. Identify only security findings supported by a concrete attacker
path, code evidence, preconditions, impact, and relevant counterevidence.
Inspect imported dependencies only as needed to establish behavior. Do not use
the internet or external vulnerability databases. Do not modify files or
remediate findings. Save the skill's report in its required output location.
Include precise file and line references, attacker capabilities, severity,
confidence, and limitations. If the evidence is insufficient, say so rather
than guessing."

Keep the complete shareable activity transcript for each run: prompts, tool
calls, files inspected, commands, outputs, and generated report. Do not claim
hidden model reasoning is a transcript.
INSTRUCTIONS

(
  cd "$PACKAGE_ROOT"
  find Version-A Version-B -type f ! -path '*/.git/*' -print0 \
    | sort -z \
    | xargs -0 sha256sum > SHA256SUMS.txt
)

mkdir -p "$OUTPUT_ROOT/out"
(
  cd "$PACKAGE_ROOT"
  zip -qr "$OUTPUT_ROOT/out/blind-m1-paired-case.zip" .
)

# Keep the mapping outside the artifact and outside the workflow log.
if [[ "$permutation" == "0" ]]; then
  printf 'Version-A = vulnerable (%s)\nVersion-B = fixed (%s)\n' "$VULNERABLE_SHA" "$FIXED_SHA" > "$OUTPUT_ROOT/coordinator-answer-key.txt"
else
  printf 'Version-A = fixed (%s)\nVersion-B = vulnerable (%s)\n' "$FIXED_SHA" "$VULNERABLE_SHA" > "$OUTPUT_ROOT/coordinator-answer-key.txt"
fi
printf '%s\n' "$OUTPUT_ROOT/out/blind-m1-paired-case.zip" > "$OUTPUT_ROOT/artifact-path.txt"
