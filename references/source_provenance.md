# Source Provenance

## Upstream Repository

- URL: `https://github.com/Abe404/root_painter.git`
- Default branch: `master`
- Cloned commit: `883640e21204c3aac8ad8c6b666a0be235155dde`
- Commit date: `2026-12-03T07:53:46Z`
- Commit subject: `Fix training progress count for partial batches (#204)`
- Local clone: `references/root_painter_repository`

The clone preserves repository history and `.git` metadata for later inspection.

## Version Notes

- Bundled trainer version: `0.3.3`
- Trainer Python requirement: `>=3.11,<3.13`
- Client and trainer requirements are documented in the cloned README, `docs/`, and package manifests.
- Method paper: Smith et al. (2022), *New Phytologist*,
  `https://doi.org/10.1111/nph.18387`.

When upstream changes, inspect the new commit before changing this skill. Do not silently replace the cloned repository if experiments depend on a pinned model or project format.

## Licensing

The upstream top-level `LICENSE` states that the repository code is GPLv3 except for `painter/src/main/python/eccentricity.py`, which retains a scikit-image-derived license. Preserve the bundled license files when redistributing the clone.
