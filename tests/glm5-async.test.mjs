import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {account,trajectory,decimal} from '../docs/.vitepress/theme/utils/glm5-async.mjs'
const reference=JSON.parse(fs.readFileSync(new URL('../labs/131-glm5-async-credit/cpu-run-v2/results.json',import.meta.url)))
test('all 160 objectives, gradients and steps match independent CPU autograd',()=>{
 for(const x of reference.rows){const r=account(String(x.p),x.ratio,x.advantage).rows.find(r=>r.id===x.mode)
  for(const [a,b] of [['objective','objective'],['gradient','gradient'],['after','after_one_ascent_step']])assert.ok(Math.abs(r[a]-x[b])<1e-12,[x,r])}
})
test('equal forward values can give opposite gradients',()=>{const r=account().rows;assert.equal(r[1].objective,r[2].objective);assert.ok(r[1].gradient>0&&r[2].gradient<0)})
test('strict boundaries, positive and negative PPO directions stay distinct',()=>{
 for(const r of [.8,1.28])assert.equal(account('.1',r).rows[1].gradient,0)
 assert.ok(account('.1',1.4,-1).rows[3].gradient<0);assert.equal(account('.1',1.4,1).rows[3].gradient,0)
 assert.ok(account('.1',.7,1).rows[3].gradient>0);assert.ok(account('.1',1.4,1).rows[4].gradient>0)
})
test('reject invalid probability strings without coercing blanks to zero',()=>{
 for(const t of ['', ' ', 'NaN','Infinity','0','.5','1e-1','0x1',null])assert.equal(account(t).valid,false)
 assert.equal(account('.01').valid,true);assert.equal(account('.49',.5).valid,true)
 assert.throws(()=>account('.1',9));assert.throws(()=>account('.1',1,0));assert.equal(decimal(null),'无定义')
})
test('text identity cannot restore token identity and oldest age is decisive',()=>{
 assert.equal(trajectory(false,5).aligned,true);assert.equal(trajectory(true,5).aligned,false)
 assert.equal(trajectory(false,5).drop,true);assert.equal(trajectory(false,6).drop,false);assert.equal(trajectory(false,9).age,1)
})
test('padding changes reward mean but does not add independent trajectories',()=>{
 const t=trajectory(false,5,3);assert.deepEqual(t.padded,[1,0,0,1]);assert.equal(t.mean,1/3);assert.equal(t.paddedMean,.5);assert.equal(t.uniqueAfter,3);assert.equal(t.rowsAfter,4)
 for(const k of [0,2]){const t=trajectory(false,6,k);assert.equal(t.paddedMean,null);assert.equal(t.rowsAfter,0)}
 assert.equal(trajectory(false,6,4).mean,.25);assert.throws(()=>trajectory(false,5,1))
})
