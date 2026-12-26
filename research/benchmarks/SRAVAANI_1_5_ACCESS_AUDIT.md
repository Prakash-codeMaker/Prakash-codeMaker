# SraVaani 1.5 gated-access preflight

This workflow intentionally does not execute publisher custom code and does not download model weights. It retrieves only Python source, configuration, README and tokenizer files so the SOVEREIGN maintainers can inspect the exact pinned revision before inference.

## Required one-time account steps
1. Open https://huggingface.co/ARTPARK-IISc/SraVaani-1.5 while signed in to the intended Hugging Face account.
2. Review and accept the repository's information-sharing access condition.
3. Create a read-only Hugging Face access token with permission to read this gated model.
4. In GitHub repository Settings → Secrets and variables → Actions, create a repository secret named HF_TOKEN. Never commit the token or place it in a workflow file.
5. Open Actions → "SOVEREIGN SraVaani 1.5 gated-access preflight (code audit only)" → Run workflow.

## What this preflight does
- Resolves and records the immutable model revision.
- Verifies the publisher-declared MIT licence field.
- Downloads only *.py, *.json, *.md and tokenizer.model.
- Does not download the ~940 MB weights, any audio, or execute custom model code.
- Uploads a 7-day artifact for source review.

After the source is reviewed, add a separate CPU inference workflow pinned to the audited revision. Never give custom code access to the HF token during inference.
