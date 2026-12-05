import {test} from 'node:test';
import assert from 'node:assert/strict';
import {triangleCrosses,countCrossings} from './crossing.mjs';
const A=[[0,0,0],[.2,0,0],[0,.2,0]];
const B=[[.02,.04,-.03],[.03,.06,.04],[.17,.07,.03]];
test('noncoplanar surfaces intersect, regardless of argument order',()=>{
 assert.equal(triangleCrosses(A,B),true);
 assert.equal(triangleCrosses(B,A),true);
 assert.equal(countCrossings(A,[0,1,2],B,[0,1,2]),1);
});
test('separate surfaces and exact coplanar surface are not crossings',()=>{
 assert.equal(countCrossings(A,[0,1,2],B.map(([x,y,z])=>[x+.4,y,z]),[0,1,2]),0);
 assert.equal(triangleCrosses(A,A),false);
});
