const radians = degrees => degrees * Math.PI / 180;
const fixed = (angles = {}, shift = [0, 0]) => () => ({ angles, shift });
const wave = p => ({ angles: { rightUpperArm: -.68, rightLowerArm: -.7,
  rightHand: .28 * Math.sin(4*Math.PI*p) } });
const step = p => {
  const beat = Math.sin(2*Math.PI*p);
  return { angles: {
    leftUpperLeg: -.17*beat, rightUpperLeg: .17*beat,
    leftLowerLeg: -.34*Math.max(0,beat), rightLowerLeg: .34*Math.max(0,-beat),
    leftUpperArm: -.22*beat, rightUpperArm: .22*beat,
    leftLowerArm: -.13*beat, rightLowerArm: .13*beat,
  }, shift: [.065*(p-.5), .02*beat**2] };
};

export const jointCases = [
  ["stand", "基本立ち姿", fixed()],
  ["arms-up", "両腕を上げる", fixed({ leftUpperArm: 1.55, rightUpperArm: -1.55 })],
  ...[45,90,135].map(angle => [`elbow-${angle}`, `肘 ${angle}°`, fixed({
    rightUpperArm: -.7, rightLowerArm: -radians(angle),
    leftUpperArm: .7, leftLowerArm: radians(angle),
  })]),
  ["knee", "膝を曲げる", fixed({ rightUpperLeg: -.33, rightLowerLeg: .87, rightFoot: -.35 })],
  ["squat", "屈伸", p => {
    const depth = Math.sin(Math.PI*p)**2;
    return { angles: { leftUpperLeg:.55*depth,rightUpperLeg:-.55*depth,
      leftLowerLeg:-.83*depth,rightLowerLeg:.83*depth,
      leftFoot:.24*depth,rightFoot:-.24*depth,
      leftUpperArm:.45*depth,rightUpperArm:-.45*depth },
    shift:[0,-.072*depth] };
  }],
  ["walk", "歩行（正面の足踏み）", step],
  ["wave", "手を振る", wave],
  ["neck", "首を傾ける", p => ({ angles: { head: .32 * Math.sin(Math.PI*p) } })],
  ["jump", "ジャンプ", p => {
    const lift = Math.sin(Math.PI*p)**2;
    return { shift:[0,.15*lift], angles: {
      leftUpperLeg:.27*lift,rightUpperLeg:-.27*lift,
      leftLowerLeg:-.38*lift,rightLowerLeg:.38*lift,
      leftUpperArm:.7*lift,rightUpperArm:-.7*lift,
    } };
  }],
  ["turn", "360° 回転", p => ({ turn: 2*Math.PI*p })],
];
