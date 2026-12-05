# Paired shell motion (experimental)

For a closed double-wall shell with a moving hem, use the same influences
on corresponding inner and outer vertices. A mismatch can pull the surfaces
apart or compress the rim. Share the weight field, not the positions.
Keep the root region bound to its original joint and ease in a small amount of
motion only near the free edge. If several distal joints overlap, allocate a
single total moving weight first, partition it among those joints and leave
the remainder on the anchor.

`scripts/paired_shell_weights.py` checks effective weights on known paired
vertices (not nearest neighbors). Use a common skin palette. This catches a
binding mismatch, not a guarantee of collision-free skinning, identical
deformed thickness, or viewer support. Confirm both surfaces and the connecting
rim with a motion-on/motion-off comparison. Track fixed and moving samples in
the anchor's frame so camera or body movement cannot masquerade as local lag.
Check inside and outside against actual neighboring surfaces over the motion.

```sh
PYTHONPATH=scripts python -m unittest discover -s tests -p 'test_paired_shell_weights.py' -v
```
