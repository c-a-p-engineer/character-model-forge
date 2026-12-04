# Small strand spring chain
Add a planted parent on the head, local child positions at the curve stations,
and a terminal tail node. Bind neighboring rings with normalized weights using
scripts/linear_chain_skin.py. Keep these strand joints outside the humanoid
mapping. In VRMC_springBone a terminal node gives the last parent a direction
but is not itself a solved joint without a further child. A chain with four
nodes may therefore report three solved joints.

Compare the rigid and skinned variants in a real VRM runtime with the same
head input; drive a normalized head if using three-vrm's automatic humanoid
update, not a raw head that the next update can overwrite. Advance via fixed
positive steps, not zero. Measure skinned ring centroids in the coordinate
system of the head so the turn itself isn't counted as lag. Check unchanged
rest, root drift, maximal tip displacement, and settling after motion stops.
Compare midsection movement too: a floating marked tip is not evidence that
the actual strand is weighted. Inspect the actual render for gaps and note any
untested head collision, translation or solver cadence.
