import test from 'node:test'
import assert from 'node:assert/strict'
import { representationExample, vocabularyExample, samplingExample, attentionExample, reductionExample, evaluationExample } from '../docs/.vitepress/theme/utils/unified-multimodal.mjs'

const near = (x,y) => assert.ok(Math.abs(x-y) < 1e-10)

test('the conditional mean minimizes square loss and can miss both originals', () => {
  for (let i=0;i<=20;i++) {
    const p=i/20, mean=representationExample({p})
    near(mean.expected_MSE,4*p*(1-p))
    near(mean.original_hit_probability,p===0 || p===1 ? 1 : 0)
    near(representationExample({p,policy:'map'}).original_hit_probability, Math.max(p,1-p))
    near(representationExample({p,policy:'distribution'}).original_hit_probability,p*p+(1-p)**2)
  }
})
test('the cost of predicting an image type and the cost of the local id add up', () => {
  for (const target of [0,1,2]) for(let i=-12;i<=12;i++) {
    const unrestricted=vocabularyExample({target,boost:i/4})
    const image=vocabularyExample({target,boost:i/4,restricted:true})
    assert.equal(image.joint_target,[3,4,2][target])
    near(unrestricted.joint_CE,image.image_CE+image.type_CE)
    near(image.target_probability,[1/6,1/2,1/3][target])
    assert.deepEqual(image.gradients.slice(0,2),[0,0])
  }
})
test('a second layer can expose future text via an incorrectly merged image block', () => {
  for (const rule of ['causal','block','merged']) {
    const r=attentionExample({rule})
    assert.equal(r.future_to_A0_two_layers,rule==='merged')
    assert.equal(r.A0_after_two_layers>0,rule==='merged')
    assert.equal(r.allowed,{causal:91,block:93,merged:97}[rule])
  }
})
test('impossible conditioning events and tied remasking are separate cases', () => {
  assert.equal(samplingExample({firstMask:0,secondMask:0}).posterior,null)
  assert.equal(samplingExample({prior:0}).given_original_A,null)
  assert.deepEqual(samplingExample().masked_positions,[])
  assert.deepEqual(samplingExample({remask:'stable'}).masked_positions,[0])
})
test('different partitions still give every example the same weight', () => {
  for(const firstCount of [1,2,3]) for(const method of ['rank','micro','global']){
    const r=reductionExample({firstCount,method})
    near(r.global_gradient,1.5)
    near(r.active_gradient,1.5)
  }
  near(reductionExample().active_gradient,0)
})
test('joint success requires the right image and an answer about the actual image', () => {
  const r=evaluationExample()
  assert.equal(r.joint,0)
  near(r.product_of_marginals,.25)
  assert.equal(evaluationExample({returned:0,parsed:0,correct:0}).accuracy_parseable,null)
  assert.throws(()=>evaluationExample({returned:12,parsed:13,correct:0}),RangeError)
})
