import assert from "node:assert/strict";
import { test } from "node:test";
import { demo, neutral, shots, speechStart } from "./timeline.mjs";

test("per-frame inputs are reproducible and poses preserve neutral defaults", () => {
  const later = demo(7.125, null);
  demo(2, null);
  assert.deepEqual(demo(7.125, null), later);
  assert.deepEqual(neutral(shots.neutral), neutral());
  assert.notEqual(shots.left.yaw, shots.right.yaw);
  assert.notEqual(shots.up.pitch, shots.down.pitch);
  assert.equal(shots.blink.eyeR, 0);
  assert.equal(shots.blink.eyeL, 0);
});

test("VOICEVOX timing uses voiced vowels, leaving consonants and silence closed", () => {
  const track = { phonemes: [
    { start: 0, end: .12, phoneme: "k" },
    { start: .12, end: .37, phoneme: "a" },
    { start: .37, end: .5, phoneme: "U" },
  ] };
  assert.equal(demo(speechStart - .1, track).mouthOpen, 0);
  assert.equal(demo(speechStart + .05, track).mouthOpen, 0);
  const voiced = demo(speechStart + .2, track);
  assert.equal(voiced.vowel, "a");
  assert.ok(voiced.mouthOpen > .4);
  assert.equal(demo(speechStart + .4, track).vowel, undefined);
  assert.equal(demo(speechStart + .9, track).mouthOpen, 0);
});

test("all five mouth controls and five expressions have review poses", () => {
  for (const vowel of "aiueo") assert.equal(shots["vowel-" + vowel].vowel, vowel);
  const expressions = Object.values(shots).map(pose => pose.expression).filter(Boolean);
  assert.equal(new Set(expressions).size, 5);
});
