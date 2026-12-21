# CellVibe organization bootstrap (staging)

This directory is a staging area inside the original development repository. It is **not** the official organization profile repository and does not mean these files have been published under the `cell-vibe` organization.

## Intended destination

Copy the contents of `github-dot-profile/` to the root of the future public repository:

- https://github.com/cell-vibe/.github

GitHub uses that special repository for the organization profile and shared community health files.

## Why staging exists

The GitHub connector can currently write to this personal development repository, but the `cell-vibe` organization is not yet visible to the connector. Staging lets us prepare and review the exact files without creating a duplicate organization, changing the source project, or claiming publication that has not happened.

## Publication checklist

1. Confirm the GitHub App is installed on `cell-vibe`.
2. Create the public `.github` repository under the organization.
3. Copy the contents of `github-dot-profile/` to that repository root.
4. Verify the organization profile renders correctly.
5. Create the separate `cellvibe` flagship repository and migrate the existing implementation with its Git history preserved.

The flagship project must keep its scientific evidence boundaries: software tests and file-integrity checks do not establish biological effects or clinical validity.
