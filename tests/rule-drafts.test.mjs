import {test} from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
import {ruleRevision,draftVerification,draftStage} from '../docs/.vitepress/theme/utils/rule-drafts.mjs';
const ref=JSON.parse(fs.readFileSync(new URL('../research/hunyuan-hy3-formal-v1/interactive-reference.json',import.meta.url),'utf8'));
function close(a,b){if(typeof b==='number'){assert.ok(Number.isFinite(a)&&Math.abs(a-b)<1e-12,`${a} != ${b}`)}else if(Array.isArray(b)){assert.equal(a.length,b.length);b.forEach((v,i)=>close(a[i],v))}else if(b&&typeof b==='object'){assert.deepEqual(Object.keys(a).sort(),Object.keys(b).sort());for(const k of Object.keys(b))close(a[k],b[k])}else assert.equal(a,b)}
test('all rule views match the independent Python DSL interpreter and byte codec',()=>{assert.equal(ref.rule_cases,324);for(const row of ref.rules)assert.deepEqual(ruleRevision(row.input),row.expected)});
test('revocation restores an older rule, keeps other namespace, and distinguishes unknown from zero',()=>{
 assert.equal(ruleRevision({cut:3}).answer,'1');assert.equal(ruleRevision({cut:4}).answer,'4');assert.equal(ruleRevision({cut:6,scope:'pair'}).answer,'NA,6');assert.equal(ruleRevision({cut:2,scope:'D1',x:0}).answer,'0');assert.equal(ruleRevision({cut:2,scope:'D0',key:'G',x:0}).answer,'NA');assert.equal(ruleRevision({mode:'direct'}).certificate,'')
});
test('all candidate cases and cache stages match exact rational reference',()=>{assert.equal(ref.draft_cases,48);for(const row of ref.drafts){close(draftVerification(row.input),row.expected);row.stages.forEach((r,s)=>close(draftStage(row.input,s),r))}});
test('first rejection removes the whole unaccepted suffix, second rejection retains the first accepted token',()=>{
 const a=draftVerification();assert.deepEqual(a.emitted,['X','A']);assert.deepEqual(a.discarded,['B','A']);assert.equal(a.checks.length,1)
 const b=draftVerification({scenario:'second'});assert.deepEqual(b.emitted,['X','B','B']);assert.equal(b.accepted,1);assert.deepEqual(b.retainedCache,['历史','X','B']);assert.deepEqual(b.discarded,['A'])
});
test('accepted EOS ends immediately; budget counts anchor and controls bonus',()=>{
 const eos=draftVerification({scenario:'eos'});assert.deepEqual(eos.emitted,['X','EOS']);assert.equal(eos.extra,null);assert.deepEqual(eos.mtpRefresh,['X']);assert.equal(eos.reason,'accepted_eos')
 assert.deepEqual(draftVerification({scenario:'all',budget:4}).emitted,['X','B','A','B']);assert.equal(draftVerification({scenario:'all',budget:3}).reason,'budget');assert.deepEqual(draftVerification({scenario:'all',budget:2}).proposed,['B']);
 for(const row of ref.drafts){const r=draftVerification(row.input);assert.ok(r.emitted.length<=row.input.budget);assert.deepEqual(draftStage(row.input,1).visibleCommitted,[])}
});
test('controls reject unsupported values and do not mutate previous results',()=>{
 for(const x of [{cut:0},{x:Infinity},{scope:'__proto__'},{mode:'constructor'},{key:'H'}])assert.throws(()=>ruleRevision(x));for(const x of [{scenario:'__proto__'},{depth:3},{budget:1},{u:NaN}])assert.throws(()=>draftVerification(x));assert.throws(()=>draftStage({},3));const a=draftVerification();a.proposed.push('bad');assert.deepEqual(draftVerification().proposed,['B','A'])
});
