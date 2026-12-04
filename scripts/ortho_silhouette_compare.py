"""Compare aligned orthographic RGBA silhouettes without hiding width errors."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from PIL import Image, ImageChops

def foreground(path, threshold=127):
    with Image.open(path) as im:
        if 'A' not in im.getbands():
            raise ValueError(f'{path}: expected an explicit alpha mask')
        mask = im.getchannel('A').point(lambda x: 255 if x > threshold else 0)
    if mask.getbbox() is None:
        raise ValueError(f'{path}: empty alpha mask')
    return mask

def area(im):
    return im.histogram()[255]

def iou(a,b):
    union=area(ImageChops.lighter(a,b))
    return area(ImageChops.darker(a,b))/union if union else None

def compare(a,b,normalize_height=False):
    if a.size != b.size:
        raise ValueError('use matched viewport dimensions')
    ax,ay,ar,ab=a.getbbox(); bx,by,br,bb=b.getbbox()
    w1,h1=ar-ax,ab-ay; w2,h2=br-bx,bb-by
    metrics = dict(raw_iou=iou(a,b), reference_bounds=(ax,ay,ar,ab),
                   candidate_bounds=(bx,by,br,bb), area_ratio=area(b)/area(a),
                   width_ratio=w2/w1,height_ratio=h2/h1,
                   width_ratio_after_height_normalization=(w2/h2)/(w1/h1))
    if normalize_height:
        # Uniform scale only. Anchor at ground and center around bounding-box midpoint.
        # Use a padded canvas so scoring doesn't silently erase clipped pixels.
        b=b.crop((bx,by,br,bb)).resize((max(1,round(w2*h1/h2)),h1),Image.Resampling.NEAREST)
        w,h=a.size
        canvas=(max(w*3,b.width*2+w),h*3)
        left=Image.new('L',canvas); right=Image.new('L',canvas)
        left.paste(a,(w,h)); right.paste(b,(w+round((ax+ar-b.width)/2),h+ab-h1))
        metrics['height_normalized_iou']=iou(left,right)
    return metrics

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('reference',type=Path)
    p.add_argument('candidate',type=Path)
    p.add_argument('--normalize-height',action='store_true')
    a=p.parse_args()
    print(json.dumps(compare(foreground(a.reference),foreground(a.candidate),a.normalize_height),indent=2))

if __name__=='__main__':
    main()
