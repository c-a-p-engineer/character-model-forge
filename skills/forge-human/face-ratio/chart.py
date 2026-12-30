#!/usr/bin/env python3
"""Generate a schematic from verified face-ratio JSON, not a rendered model."""
import json, math, html, sys
from pathlib import Path
if len(sys.argv)!=3:
    sys.exit("usage: python3 chart.py layout.json chart.svg")
s=json.loads(Path(sys.argv[1]).read_text())
if not s["geometry_proxy_valid"]:
    sys.exit("invalid geometry proxy")
W,H=s["W_over_F"],s["H_over_F"]
nodes=s["contour_nodes_F"]
scale=240/max(1.2,H,W)
X=lambda x:180+scale*x
Y=lambda y:335-scale*y
def width(y):
    for i,((x0,y0),(x1,y1)) in enumerate(zip(nodes,nodes[1:]),1):
        if y<=y1:
            t=(y-y0)/(y1-y0)
            if i==1: return x1*math.sqrt(max(0,1-(1-t)**2))
            if i==len(nodes)-1: return x0*math.sqrt(max(0,1-t*t))
            return x0+(x1-x0)*t*t*(3-2*t)
    return 0
def xy(x,y):return f"{X(x):.3f},{Y(y):.3f}"
svg=['''<svg xmlns="http://www.w3.org/2000/svg" width="920" height="460" viewBox="0 0 920 460">
<style>text{font-family:Arial,sans-serif;fill:#152638}.label{font-size:15px}.small{font-size:12px}.grid{stroke:#94a3b8;stroke-dasharray:4 4}.land{fill:#0466a8}.note{font-size:13px;fill:#334155}</style>
<rect width="920" height="460" fill="#f5f8fc"/>
<text x="24" y="32" font-size="22" font-weight="bold">Japanese animation facial ratio model — numerical proxy 0.1</text>
<text x="24" y="55" class="note">Source: Liu et al. (2019), Japanese characters, mixed age/sex. Design hypotheses shown separately.</text>
<rect x="20" y="72" width="340" height="326" rx="12" fill="white"/>
<rect x="375" y="72" width="525" height="326" rx="12" fill="white"/>
''']
P=128
right=[xy(width(i*H/P),i*H/P) for i in range(P+1)]
left=[xy(-width(i*H/P),i*H/P) for i in range(P,-1,-1)]
svg.append(f'<polygon points="{" ".join(right+left)}" fill="#edf4fb" stroke="#213547" stroke-width="2"/>')
svg.append(f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(0)}" y2="{Y(H)}" class="grid"/>')
for label,y in [('Hairline',1),('Brow',s['brow_y_F']),('Eye level',s['eye_y_F']),('Nose base',s['nose_base_y_F']),('Mouth',s['mouth_y_F']),('Chin',0)]:
    svg.append(f'<line x1="30" y1="{Y(y):.1f}" x2="332" y2="{Y(y):.1f}" class="grid"/><text x="24" y="{Y(y)-4:.1f}" class="small">{label}</text>')
def bpath(c):
    return f'M{xy(*c[0])} C{xy(*c[1])} {xy(*c[2])} {xy(*c[3])}'
for side in ['left','right']:
    upper=s[f'upper_{side}_F'];lower=s[f'lower_{side}_F']
    d=bpath(upper)+' '+bpath(lower[::-1]).replace('M','L',1)+' Z'
    svg.append(f'<path d="{d}" fill="white" stroke="#0466a8" stroke-width="2"/>')
for field,y,color in [('nose_width_F',s['nose_base_y_F'],'#db7c18'),('mouth_width_W',s['mouth_y_F'],'#146c43')]:
    half=s[field]*.5*(W if field.endswith('_W') else 1)
    svg.append(f'<line x1="{X(-half)}" y1="{Y(y)}" x2="{X(half)}" y2="{Y(y)}" stroke="{color}" stroke-width="3"/>')
svg.append('<text x="30" y="370" class="small">Symmetric front; bezier eyelids; no texture or mesh.</text>')
rows=[
 ('Observed mean seeds (F = hairline-to-chin)',None),
 ('Eye aperture / F',s['eye_aperture_F']),
 ('Face width W / F',W),
 ('Nose width / F',s['nose_width_F']),
 ('Vertical intervals / F',s['vertical_F']),
 ('Editable geometric hypotheses (not research thresholds)',None),
 ('Eye width / W',s['eye_width_W']),
 ('Eye gap / W',s['eye_gap_W']),
 ('Mouth width / W',s['mouth_width_W']),
 ('Nose protrusion / W',s['nose_projection_W']),
 ('Skull height H / F',H),
]
for i,(lab,val) in enumerate(rows):
    y=96+i*25
    if val is None:
        svg.append(f'<text x="396" y="{y}" font-size="13" font-weight="bold">{html.escape(lab)}</text>')
    else:
        label=", ".join(f"{n:.3f}" for n in val) if isinstance(val,list) else f"{val:.3f}"
        svg.append(f'<text x="406" y="{y}" class="label">{lab}</text><text x="876" y="{y}" text-anchor="end" class="label" font-weight="bold">{label}</text>')
svg.append('<text x="24" y="424" class="note">Geometric proxy: accepted. Full 3D collision, expression, aesthetic and adult-only validation: NOT tested.</text>')
svg.append('<text x="24" y="444" class="note">Eye span = left width + right width + gap + two margins. Nose height differs from forward projection.</text></svg>')
Path(sys.argv[2]).write_text("\n".join(svg))
