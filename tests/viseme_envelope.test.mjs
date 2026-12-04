import { test } from 'node:test';
import assert from 'node:assert/strict';
import { speechWeights, motionState } from '../scripts/paper_viewer/motion.mjs';

const vowels = ['a', 'i', 'u', 'e', 'o'];
const presets = ['aa', 'ih', 'ou', 'ee', 'oh'];
const utterance = vowels.map((phoneme, index) => ({ phoneme, start: index, end: index + .12 }));
utterance.push({ phoneme: 'U', start: 5, end: 5.12 });
utterance.push({ phoneme: 'pau', start: 5.12, end: 5.20 });
utterance.push({ phoneme: 's', start: 5.25, end: 5.30 });

test('recognizes all five vowels without opening in gaps or unvoiced phones', () => {
  for (const [i,preset] of presets.entries()) {
    assert.deepEqual(speechWeights(i+.060, utterance), { [preset]: 1 });
    assert.deepEqual(speechWeights(i+.3, utterance), {});
  }
  for (const silent of [-.1, 5.03, 5.16, 5.26, 6]) {
    assert.deepEqual(speechWeights(silent,utterance), {});
  }
});

test('attacks and releases continuously inside the audio interval', () => {
  assert.deepEqual(speechWeights(0, utterance), { aa: 0 });
  for (const edge of [.012,.103]) {
    assert(speechWeights(edge, utterance).aa > 0);
    assert(speechWeights(edge, utterance).aa < 1);
  }
  assert.deepEqual(speechWeights(.12, utterance), {});
});

test('short vowels still reach peak; speech lead matches the clip clock', () => {
  assert.deepEqual(speechWeights(.005,[{ phoneme:'a',start:0,end:.01 }]),{ aa:1 });
 const state=motionState({id:'speech',count:100}, 11,30, { phonemes:utterance }, .3);
  assert.deepEqual(state.expressionWeights,{ aa:1 });
});
