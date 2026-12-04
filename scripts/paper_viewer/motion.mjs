const TAU = 2 * Math.PI;
export const vowels = { a: "aa", i: "ih", u: "ou", e: "ee", o: "oh" };

// Smooth inside measured audio timing, without opening on pause or devoiced vowels.
export function speechWeights(time, phonemes) {
  const phone = phonemes.find(p => p.start <= time && time < p.end);
  const viseme = phone && Object.hasOwn(vowels, phone.phoneme) ? vowels[phone.phoneme] : undefined;
  if (!viseme) return {};
  const span = phone.end - phone.start;
  const attack = Math.min(.034, .40 * span);
  const release = Math.min(.045, .43 * span);
  const ramp = Math.max(0, Math.min(1, (time - phone.start) / attack, (phone.end - time) / release));
  return { [viseme]: Math.sin(ramp * Math.PI / 2) ** 2 };
}

export function fullBody(progress) {
  const amplitude = Math.sin(Math.PI * progress) ** 2;
  const beat = Math.sin(TAU * 2 * progress);
  return {
    angles: {
      head: -.13 * amplitude * beat,
      spine: .11 * amplitude * beat,
      leftUpperArm: .56 * amplitude * (1 - .22 * beat),
      rightUpperArm: -.56 * amplitude * (1 + .22 * beat),
      leftLowerArm: .30 * amplitude,
      rightLowerArm: -.30 * amplitude,
      leftHand: .12 * amplitude * beat,
      rightHand: -.12 * amplitude * beat,
      leftUpperLeg: .15 * amplitude * (1 - .42 * beat),
      rightUpperLeg: -.15 * amplitude * (1 + .42 * beat),
      leftLowerLeg: .13 * amplitude,
      rightLowerLeg: -.13 * amplitude,
      leftFoot: -.12 * amplitude,
      rightFoot: .12 * amplitude,
    },
    shift: [.026 * amplitude * beat, .035 * amplitude * (.65 + .35 * Math.cos(TAU * 2 * progress))],
  };
}

export function motionPlan(voice, fps) {
  const speechLead = .30;
  const phases = [
    { id: "body", label: "全身を同時に動かす", seconds: 3 },
    { id: "hair", label: "アホ毛が根元から先端へしなる", seconds: 2.75 },
    { id: "face", label: "表情と目パチ", seconds: 3.25 },
    { id: "speech", label: "発音に合わせた口パク", seconds: speechLead + voice.duration_seconds + .35 },
    { id: "turn", label: "モデルを一回転", seconds: 3.5 },
  ];
  let start = 0;
  for (const phase of phases) {
    phase.start = start;
    phase.count = Math.ceil(phase.seconds * fps);
    start += phase.count;
  }
  return { phases, frames: start, speechStartSeconds: phases.find(phase => phase.id === "speech").start / fps + speechLead, speechLead };
}

export function motionState(phase, frame, fps, voice, speechLead) {
  const t = (frame % phase.count) / fps;
  const progress = frame / Math.max(1, phase.count - 1);
  if (phase.id === "body") return fullBody(progress);
  if (phase.id === "hair") {
    const amplitude = Math.sin(Math.PI * progress) ** 2;
    const beat = TAU * 2 * progress;
    return { hair: {
      hair_tuft: .14 * amplitude * Math.sin(beat),
      hair_tuft_mid: .25 * amplitude * Math.sin(beat - .7),
      hair_tuft_tip: .30 * amplitude * Math.sin(beat - 1.4),
    } };
  }
  if (phase.id === "face") {
    const mood = t > .35 && t < 1.35 ? "happy" : t > 1.65 && t < 2.75 ? "surprised" : null;
    const blink = [.82, 2.32, 2.91].some(at => Math.abs(t - at) < .075);
    return { expressions: [...(mood ? [mood] : []), ...(blink ? ["blink"] : [])] };
  }
  if (phase.id === "speech") {
    const time = t - speechLead;
    const expressionWeights = speechWeights(time, voice.phonemes);
    return { angles: { head: time > 0 ? .045 * Math.sin(time * 3) : 0 },
      expressions: Object.keys(expressionWeights).filter(name => expressionWeights[name] > 0),
      expressionWeights };
  }
  return { turn: TAU * progress };
}
