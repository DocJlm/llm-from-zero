import {test} from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';
import {stateCarry,budgetFixture,budgetResult,parseAdaptive,tokenLabel,PROMPT,CERTIFICATE} from '../docs/.vitepress/theme/utils/state-budget.mjs';
const ref=JSON.parse(fs.readFileSync(new URL('../research/hunyuan-turbos-formal-v1/interactive-reference.json',import.meta.url),'utf8'));
test('state carry: all exact Fraction references, including concealed padding errors',()=>{
 for(const row of ref.state){const value=stateCarry(row.input);delete value.input;assert.deepEqual(value,row.expected)}
 const hidden=stateCarry({cut:3,boundary:'padding',recovery:'ssm'});assert.equal(hidden.sameH,true);assert.equal(hidden.sameQ,false);assert.equal(hidden.sameNext,false)
});
test('two-part snapshots suffice for all supported boundaries',()=>{
 for(const row of ref.state.filter(r=>r.input.recovery==='both'))assert.equal(stateCarry(row.input).sameState,true)
 assert.throws(()=>stateCarry({initial:Infinity}));assert.throws(()=>stateCarry({cut:0}));assert.throws(()=>stateCarry({boundary:'D1'}));assert.throws(()=>stateCarry({recovery:'unknown'}))
});
test('budget fixtures match independent DSL truth and every Python parser prefix',()=>{
 assert.equal(PROMPT,ref.prompt);assert.equal(CERTIFICATE,ref.certificate);let count=0;
 for(const row of ref.budget){const f=budgetFixture(row.input);for(const key of ['tokens','cap','visible','prefixTokens'])assert.deepEqual(f[key],row[key]);for(const expected of row.expected){const {parsed,correct,certificateValid,denominator,usedTokens}=budgetResult(row.input,expected.count);const {result,...state}=parsed;assert.deepEqual(state,expected.state);assert.deepEqual(result,expected.result);assert.equal(correct,expected.correct);assert.equal(certificateValid,expected.certificateValid);assert.equal(denominator,1);assert.equal(usedTokens,expected.count);count++}}
 assert.equal(count,ref.budget_prefix_states)
});
test('auto choice consumes output, forced mode does not; choice is not correctness',()=>{
 const a=budgetFixture(),s=budgetFixture({mode:'short'});assert.equal(a.tokens.length,s.tokens.length+1);assert.equal(a.prefixTokens,s.prefixTokens-1)
 const wrong=budgetFixture({scenario:'wrong'});assert.equal(budgetResult({scenario:'wrong'},wrong.visible.length).correct,false)
 const bad=budgetFixture({choice:'trace',scenario:'bad_trace'}),r=budgetResult({choice:'trace',scenario:'bad_trace'},bad.visible.length);assert.equal(r.correct,true);assert.equal(r.certificateValid,false)
});
test('new parser has strict canonical -100..100 answers and byte boundaries',()=>{
 const encode=s=>Array.from(new TextEncoder().encode(s),b=>b+11),make=s=>[7,8,9,...encode(s),10,2];
 for(const answer of ['100','-100','1,-2','NA'])assert.equal(parseAdaptive(make(answer),'short').result.parseable,true)
 for(const answer of ['101','-0','01','1\n','\ufeff1','1,2,3'])assert.equal(parseAdaptive(make(answer),'short').result.error,'noncanonical_answer')
 assert.equal(parseAdaptive([7,8,9,266,10,2],'short').result.error,'invalid_utf8');assert.equal(parseAdaptive([true],'auto').result.error,'invalid_id');assert.equal(parseAdaptive([5,7,8,9,60,10,2,2],'auto').result.error,'trailing_after_eos')
});
test('budget inputs, zero prefix and token labels have explicit bounds',()=>{
 assert.equal(budgetResult({},0).parsed.result.error,'incomplete_choice');assert.throws(()=>budgetResult({},-1));assert.throws(()=>budgetResult({},999));assert.throws(()=>budgetFixture({maxNew:0}));assert.throws(()=>budgetFixture({mode:'__proto__'}));assert.throws(()=>parseAdaptive([],'fast'));assert.equal(tokenLabel(5),'SHORT');assert.equal(tokenLabel(60),'1');assert.throws(()=>tokenLabel(267));
});
