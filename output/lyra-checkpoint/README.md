# Lyra checkpoint

This directory marks the saved state before the next four reference images are added.

The current verified artifact is [Lyra.vrm](/workspace/shared/downloads/lyra/Lyra.vrm). The source, build script and replay instructions are in `examples/experiments/lyra/`. The raw image files shown in the latest conversation message were not exposed as workspace file attachments, so they are recorded as pending references instead of being silently redrawn or substituted.

When the four files are attached, preserve each file unchanged under `references/` and update `checkpoint.json` with its hash and image metadata. Keep inferred or generated regions in a separate output directory.
