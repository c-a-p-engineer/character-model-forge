# Transporting position morph targets

For a world- or mesh-space point warp W, transport base p as W(p) and each position morph d as W(p+d)-W(p). Do not separately warp deltas as points. This preserves full endpoints for a nonlinear warp; intermediate weights and combinations still use linear interpolation and need a real render comparison. Normals, tangents, skin transforms and animation channels require their own handling. Run with PYTHONPATH=scripts python -m unittest discover -s tests -p test_transport_position_morphs.py.
