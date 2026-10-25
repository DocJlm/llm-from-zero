import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import crypto from 'node:crypto'
import {warehouseExample,routeExamples,gaeExample,tokenMeanExample,seedSchedule} from '../docs/.vitepress/theme/utils/seed-lab.mjs'

test('route examples separate endpoint reward from complete success',()=>{
 assert.equal(warehouseExample(routeExamples[0].text).strict,1)
 for(const id of ['goal','order','edge']){const r=warehouseExample(routeExamples.find(x=>x.id===id).text);assert.equal(r.flawed,1);assert.equal(r.strict,0);assert.equal(r.denominator,1)}
 assert.equal(warehouseExample(routeExamples[4].text).strict,1);assert.equal(warehouseExample('C D B STOP',3).reason,'over_budget')
 for(const s of ['', 'C D B', 'STOP STOP','C D B STOP B','X STOP','C D B stop'])assert.equal(warehouseExample(s).strict,0)
 assert.equal(warehouseExample('C,D，B STOP').strict,1)
})
test('browser scorer matches independent Python on all 19608 bounded action strings',()=>{
 const hash=crypto.createHash('sha256'),alphabet=['A','B','C','D','E','F','STOP'];let count=0
 const visit=(actions,left)=>{if(left===0){const r=warehouseExample(actions.join(' '),5);hash.update(JSON.stringify([actions,r.reason,r.strict,r.flawed])+'\n');count++;return}for(const action of alphabet)visit([...actions,action],left-1)}
 for(let n=0;n<=5;n++)visit([],n)
 const expected=JSON.parse(fs.readFileSync(new URL('../research/seed-formal-v1/python-parity.json',import.meta.url)))
 assert.equal(count,expected.cases);assert.equal(hash.digest('hex'),expected.sha256)
})
test('terminal-only GAE example keeps indexing and short-length domain explicit',()=>{
 const r=gaeExample(64,1);assert.equal(r.rows[0].position,1);assert.equal(r.rows[2].position,64)
 assert.ok(Math.abs(r.rows[0].fixed-.95**63)<1e-15);assert.ok(Math.abs(r.rows[0].adaptive-(63/64)**63)<1e-15)
 assert.equal(r.rows[2].adaptive,1);assert.equal(gaeExample(1,1).rows[0].adaptive,1)
 assert.equal(gaeExample(10,.05).valid,false);assert.equal(gaeExample(10,.05).rows[0].adaptive,null)
 assert.equal(gaeExample(20,.05).lambda,0);assert.equal(gaeExample(20,.05).rows.at(-1).adaptive,1)
})
test('token and response denominator examples remain distinct',()=>{
 const r=tokenMeanExample(8);assert.equal(r.sequenceMean,2);assert.equal(r.tokenMean,2.6);assert.equal(r.tokens,10)
 assert.equal(tokenMeanExample(2).tokenMean,2);assert.equal(tokenMeanExample(1).tokenMean,5/3)
})
test('virtual release keeps all eight tasks and fixed total service',()=>{
 for(const [fraction,boundary,release] of [[.5,8,4],[.75,24,6],[1,63,8]]){
  const r=seedSchedule(fraction);assert.equal(r.boundary,boundary);assert.equal(r.released,release);assert.equal(r.pending,8-release)
  assert.equal(r.denominator,8);assert.equal(r.final,63);assert.equal(r.totalService,141)
  assert.deepEqual(r.rows.map(x=>x.finish),[2,3,5,8,15,24,39,63])
 }
 assert.equal(seedSchedule(.5).earlyMean,4.5);assert.equal(seedSchedule(1).allMean,17.625)
})
test('observed widget data matches the real queue artifact without manufacturing outcomes',()=>{
 const observed=JSON.parse(fs.readFileSync(new URL('../docs/.vitepress/theme/data/seed-queue-observation.json',import.meta.url)))
 const original=JSON.parse(fs.readFileSync(new URL('../labs/157-warehouse-route/queues/version-v2/continuous/details.json',import.meta.url)))
 assert.equal(observed.rows.length,8);assert.equal(observed.rows.reduce((n,r)=>n+r.tokens.length,0),48)
 assert.equal(observed.rows.reduce((n,r)=>n+r.discarded_tokens,0),8);assert.ok(observed.rows.every(r=>r.strict_success===false))
 for(let i=0;i<8;i++){assert.deepEqual(observed.rows[i].tokens,original[i].tokens);assert.equal(observed.rows[i].id,original[i].id)}
})
test('invalid controls do not produce plausible fabricated values',()=>{
 for(const x of [0,1.5,NaN,Infinity,4097])assert.throws(()=>gaeExample(x,1))
 for(const x of [0,-1,NaN,'1'])assert.throws(()=>gaeExample(64,x))
 for(const x of [0,13,1.5,NaN])assert.throws(()=>tokenMeanExample(x))
 for(const x of [0,.4,NaN,'0.5'])assert.throws(()=>seedSchedule(x))
 for(const x of [0,65,3.5,NaN])assert.throws(()=>warehouseExample('C D B STOP',x))
})
