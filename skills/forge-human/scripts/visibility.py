"""Paired red iris visibility test. Use registered hair-off and hair-on RGB renders, same pose and lighting, identical resolution. Not an aesthetic metric."""
import numpy as np
from PIL import Image
import sys
def mask(path):
 a=np.asarray(Image.open(path).convert('RGB'),dtype=float)
 r,g,b=a.transpose(2,0,1)
 y,x=np.indices(r.shape)
 return (r>85)&(g<83)&(r>1.55*b)&(r>2*g)&(y>.38*len(y))&(y<.57*len(y))
def score(off,on):
 a,b=mask(off),mask(on)
 assert a.shape==b.shape
 xs=np.flatnonzero(a.sum(axis=0)>=max(2,len(a)//100))
 if len(xs)<2:raise ValueError('no red iris pair')
 j=np.argmax(np.diff(xs));cut=(xs[j]+xs[j+1])//2
 if xs[j+1]-xs[j]<.025*a.shape[1]:raise ValueError('inspect ambiguous mask')
 for side in (slice(None,cut),slice(cut,None)):
  area=a[:,side].sum()
  if area<20:raise ValueError('too few iris pixels')
  print(round(100*(a&b)[:,side].sum()/area,2),end=' ')
 print(on)
if __name__=='__main__':
 for a,b in zip(sys.argv[1::2],sys.argv[2::2]):score(a,b)
