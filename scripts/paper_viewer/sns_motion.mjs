export const fps=30, duration=27;
const smooth=(a,b,t)=>{
  const u=Math.min(1,Math.max(0,(t-a)/(b-a)));
  return u*u*(3-2*u);
};
const gate=(a,b,c,d,t)=>smooth(a,b,t)*(1-smooth(c,d,t));
const vowels={a:"aa",i:"ih",u:"ou",e:"ee",o:"oh"};

export function demoState(t, timing, silentDemo=false) {
  const wave=gate(3.0,3.7,6.4,7.35,t)*.90 + gate(23.4,24,25.8,26.9,t)*.70;
  const spread=gate(9.7,10.8,12.0,13.2,t);
  const bend=gate(12,12.7,14,14.8,t);
  const steps=gate(13.7,14.3,16.6,17.6,t);
  const sway=gate(9.7,11,16.7,17.85,t)*Math.sin((t-10)*2.65);
  const step=Math.sin((t-14.2)*5.5);
  const l=Math.max(0,step)*steps, r=Math.max(0,-step)*steps;
  const look=gate(6.2,6.8,7.3,8.0,t)-gate(7.7,8.3,8.8,9.7,t);
  const blink=Math.max(...[3.6,6.3,9.7,12.1,16.2,22.8,24.4,26.6].map(
    at=>Math.exp(-((t-at)**2)/.0024)));
  const mouth={};
  for (const clip of timing) {
    const local=t-clip.start;
    if (local<0 || local>=clip.duration_seconds) continue;
    for (const p of clip.phonemes) {
      const target=vowels[p.phoneme]; // Unvoiced vowels use uppercase in VOICEVOX.
      if (!target || local<p.start-.018 || local>=p.end+.026) continue;
      const weight=smooth(p.start-.018,p.start+.016,local)*(1-smooth(p.end-.02,p.end+.026,local));
      mouth[target]=Math.max(mouth[target]??0, weight);
    }
  }
  if (silentDemo) {
    const index=Math.floor((t-3)*4);
    if (t>=3 && t<9.8) {
      mouth[Object.values(vowels)[index%5]]=.72*Math.sin(Math.PI*((t-3)*4-index))**2;
    }
  } else if (Object.keys(mouth).length === 0) {
    // This model's ee mouth gives a brief grin when the speech track is idle.
    const grin=.38*gate(24.0,24.35,25.5,26.3,t);
    if (grin) mouth.ee=grin;
  }
  return {azimuth:360*smooth(18,23,t),blink,mouth,happy:t>=24?.6:0,angles:{
    rightUpperArm:[-.17*wave,0,-.93*wave-.59*spread-.17*bend],
    rightLowerArm:[-.48*wave-.49*bend,0,-.69*wave+.26*bend],
    rightHand:[0,0,.29*wave*Math.sin(t*9.5)],
    leftUpperArm:[0,0,.62*spread+.14*bend],
    leftLowerArm:[-.52*bend,0,-.20*bend],
    leftUpperLeg:[-.24*l,0,.055*sway],
    rightUpperLeg:[-.24*r,0,.055*sway],
    leftLowerLeg:[.52*l+.19*bend,0,0],
    rightLowerLeg:[.52*r+.19*bend,0,0],
    leftFoot:[-.21*l,0,0],rightFoot:[-.21*r,0,0],
    hips:[0,0,.064*sway],chest:[0,0,-.047*sway],
    head:[.040*Math.sin(t*2.3),.34*look,.13*look+.03*Math.sin(t*1.6)],
  }};
}
