import test from 'node:test'
import assert from 'node:assert/strict'
import { cameraPoint, pointMetrics, reconstructionScenario, binnedPoseAuc, rotateY } from '../docs/.vitepress/theme/utils/seed-spatial.mjs'
const near=(a,b)=>assert(Math.abs(a-b)<1e-9,`${a} != ${b}`)
test('Z depth differs from range away from the principal point',()=>{
  const p=cameraPoint();assert.deepEqual(p.camera,[2,1,2]);near(p.range,3);near(p.wrongPointDistance,1)
  near(cameraPoint({u:1,v:1,cx:1,cy:1}).wrongPointDistance,0)
})
test('camera/world direction round-trips after rotation and translation',()=>{
  for(const yaw of [-90,-30,0,45,90])for(const fx of [1,2,4])for(const u of [0,2,6]){
    const args={yaw,fx,u,v:2.25,fy:3,cx:.75,cy:1.25,tx:2,ty:-1,tz:3,depth:2.5}
    const a=cameraPoint(args),b=cameraPoint({...args,convention:'w2c'})
    a.world.forEach((x,i)=>near(x,b.world[i]));near(a.roundtrip[0],u);near(a.roundtrip[1],2.25)
  }
})
test('camera rejects invalid intrinsics or depth',()=>{
  for(const x of [{fx:0},{fy:-1},{depth:0},{u:NaN},{tx:Infinity},{convention:'unknown'}])assert.throws(()=>cameraPoint(x),RangeError)
})
test('one shared transform preserves local points but cannot fill missing rows',()=>{
  for(const scale of [.5,1,2])for(const yaw of [0,30,90]){
    const full=reconstructionScenario({scale,yaw,aligned:true}).metrics;near(full.f1,1);near(full.distance,0)
    const missing=reconstructionScenario({scale,yaw,observation:'missing'}).metrics
    near(missing.precision,1);near(missing.recall,2/3);near(missing.f1,.8)
  }
  near(reconstructionScenario({observation:'extra'}).metrics.precision,.75)
  assert(reconstructionScenario({aligned:false}).metrics.distance>.5)
})
test('metric keeps the declared prediction denominator and rejects invalid points',()=>{
  for(const observation of ['empty','invalid']){
    const m=reconstructionScenario({observation}).metrics;assert.equal(m.status,'failed');assert.equal(m.f1,null);assert.equal(m.truthCount,9)
  }
  const m=pointMetrics([[0,0,0]],[[.25,0,0]],.25);assert.equal(m.f1,0)
  assert.equal(pointMetrics([[0,0,0]],[[.25,0,0]],.2501).f1,1)
})
test('binned AUC includes final endpoint and retains out-of-range denominator',()=>{
  const e=[0,.9999,1,2.9999,3,3.0001,10],a=binnedPoseAuc(e,e.map(()=>0),3)
  assert.deepEqual(a.histogram,[2,1,2]);near(a.binned,10/21);assert(a.binned>a.continuous+.1)
  assert.equal(binnedPoseAuc([3],[0],3).binned,1/3);assert.equal(binnedPoseAuc([3.01],[0],3).binned,0)
})
test('joint camera error uses the worse of rotation and translation',()=>{
  const a=binnedPoseAuc([0,0],[4,0],3);assert.equal(a.count,2);near(a.binned,.5)
  assert.equal(binnedPoseAuc([0,NaN],[0,0],3).status,'failed')
  assert.throws(()=>binnedPoseAuc([],[],3),RangeError)
  assert.throws(()=>binnedPoseAuc([0],[0],.5),RangeError)
})
test('rotation inverse and strict reconstruction inputs',()=>{
  const p=[2,-3,4];rotateY(rotateY(p,57),-57).forEach((x,i)=>near(x,p[i]))
  for(const p of [{scale:0},{noise:-1},{aligned:1},{observation:'filter-invalid'}])assert.throws(()=>reconstructionScenario(p),RangeError)
})
