// Project time in seconds, independent of the engine and frame renderer.
const vowels=["a","i","u","e","o"];
const accents={"笑顔":{eyeSmile:1,mouthForm:.42},"怒り":{browAngle:1,mouthForm:-.45},
 "困り":{browAngle:-.85,mouthForm:-.25},"ジト目":{browY:-.32,eyeR:.60,eyeL:.60},
 "びっくり":{browY:.65,mouthOpen:.72}};
const defaults={yaw:0,pitch:0,roll:0,bodyX:0,gazeX:0,gazeY:0,eyeR:1,eyeL:1,
 browY:0,browAngle:0,eyeSmile:0,mouthForm:0,mouthOpen:0,expression:"通常",hair:1,breath:true};
export const speechStart=5;
export function neutral(pose={}) {return {...defaults,...pose};}
export function demo(t,voice) {
  const blink=Math.max(0,...[1.3,3.55,5.8,8.9,11.2].map(at=>1-Math.abs(t-at)/.105));
  const a=t<4.6?Math.sin(Math.PI*Math.min(1,t/4.6)):.45;
  let s=neutral({yaw:18*Math.sin(t*2)*a,pitch:10*Math.sin(t*2.9)*a,roll:10*Math.sin(t*1.75)*a,
    gazeX:.55*Math.sin(t*1.8),gazeY:.28*Math.cos(t*1.1),bodyX:.33*Math.sin(t*1.4)*a,
    eyeR:1-blink,eyeL:1-blink});
  if(t>=3.75&&t<4.9)s={...s,...accents["笑顔"],expression:"笑顔"};
  if(t>=10.15&&t<11.05)s={...s,...accents["びっくり"],expression:"びっくり"};
  if(t>=speechStart&&t<10.1){
    const current=t-speechStart;
    const event=voice?.phonemes.find(p=>current>=p.start&&current<p.end);
    if(voice?vowels.includes(event?.phoneme):true){
      s.vowel=voice?event.phoneme:vowels[Math.floor(current*3.3)%5];
      s.mouthOpen=voice?Math.min(.87,.45+Math.min(current-event.start,event.end-current)*12):.62+.24*Math.cos(current*14);
    }
  }
  return s;
}
export const shots=Object.fromEntries([
 ["neutral",{}],["left",{yaw:-15,gazeX:-.45}],["right",{yaw:15,gazeX:.45}],
 ["up",{pitch:9}],["down",{pitch:-11}],["upper-left",{yaw:-13,pitch:8}],
 ["upper-right",{yaw:13,pitch:8}],["lower-left",{yaw:-13,pitch:-9}],["lower-right",{yaw:13,pitch:-9}],
 ["tilt",{roll:11}],["gaze",{gazeX:.9,gazeY:-.28}],["blink",{eyeR:0,eyeL:0}],
 ...Object.entries(accents).map(([name,state],i)=>["expression-"+(i+1),{...state,expression:name}]),
 ...vowels.map(v=>["vowel-"+v,{vowel:v,mouthOpen:.90}]),["detail",{camera:[0,-415,1.75]}],
]);
