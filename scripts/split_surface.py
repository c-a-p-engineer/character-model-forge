"""Split a triangle mesh into complementary surfaces with interpolated attributes."""
import numpy as np

def split_surface(position, attributes, indices, field):
    # Both outputs reuse the same vertex IDs on each cut edge until compaction.
    pos=np.asarray(position,dtype=float); values=list(map(float,field)); attrs=[np.asarray(a,dtype=float) for a in attributes]
    packed=[list(pos)]+[list(a) for a in attrs]; cuts={}; halves=[[],[]]
    def cross(a,b):
        if values[a]==0:return a
        if values[b]==0:return b
        q=tuple(sorted((a,b)))
        if q not in cuts:
            a,b=q;t=values[a]/(values[a]-values[b]);cuts[q]=len(packed[0])
            for arr in packed:arr.append((1-t)*arr[a]+t*arr[b])
        return cuts[q]
    for tri in np.asarray(indices).reshape(-1,3):
        ids=list(map(int,tri))
        # Coplanar triangles belong to one side only.
        if all(values[i]==0 for i in ids):
            halves[0].append(ids);continue
        for dest,side in zip(halves,(1,-1)):
            poly=[]
            for a,b in zip(ids, ids[1:]+ids[:1]):
                if values[a]*side>=0:poly.append(a)
                if values[a]*values[b]<0:poly.append(cross(a,b))
            for j in range(1,len(poly)-1):
                t=[poly[0],poly[j],poly[j+1]]
                if len(set(t))==3:dest.append(t)
    out=[]
    for h in halves:
        used, back=np.unique(np.asarray(h,dtype=int),return_inverse=True)
        out.append(([np.asarray(a)[used] for a in packed],back.reshape(-1,3),used))
    return out,cuts
