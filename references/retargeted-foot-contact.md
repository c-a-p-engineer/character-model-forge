# Measuring retargeted foot contact
A successful VRMA load does not prove ground contact. Sample evaluated skin
vertices on the target shoe sole over a full runtime cycle (not bone origins or
bind positions). Establish which foot drives the sole with JOINTS_0 / WEIGHTS_0
and the humanoid mapping; descriptive mesh names need not use anatomical left
and right. Reject ambiguous ownership instead of picking by label. Capture an
equal number of times for each comparison at the same scale and up-axis.

Use scripts/foot_contact.py on each foot with the source contact onset and
duration in normalized phases. Its inputs are seconds, lowest sole Y and mean
sole Z in metres. Signed ground velocity accounts for an in-place treadmill;
use zero for fixed ground. Contact windows may split across the sample seam.
Report height and compensated fore/aft spread separately. Display a matched
side view to catch shank, hip or clothes artefacts these numbers cannot see.
The metric does not attest to toe-only transitions, heel stability, sideways
slip, foot penetration across the whole mesh, or compatibility with other viewers.
