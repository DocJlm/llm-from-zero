import test from 'node:test'
import assert from 'node:assert/strict'
import { inspectWeight, predict, trainStep } from '../docs/.vitepress/theme/utils/one-parameter.mjs'

test('the two rows determine the stated loss and prediction, including zero loss', () => {
  const zero = inspectWeight(0)
  assert.equal(zero.loss, 10)
  assert.equal(zero.gradient, -10)
  assert.deepEqual(zero.rows.map(row => row.squaredError), [4, 16])
  assert.equal(inspectWeight(2).loss, 0)
  assert.equal(inspectWeight(2).gradient, 0)
  assert.equal(predict(2, 3), 6)
})

test('analytic gradient agrees with a central finite difference on different data', () => {
  const data = [{ x: -1, y: 4 }, { x: 0.5, y: -2 }, { x: 3, y: 1 }]
  const h = 1e-5
  for (const weight of [-3, 0, 1.7, 9]) {
    const difference = (inspectWeight(weight + h, data).loss - inspectWeight(weight - h, data).loss) / (2 * h)
    assert.ok(Math.abs(difference - inspectWeight(weight, data).gradient) < 1e-7)
  }
})

test('the default steps halve parameter error, not loss', () => {
  let weight = 0
  for (const [expectedWeight, expectedLoss] of [[1, 2.5], [1.5, 0.625], [1.75, 0.15625], [1.875, 0.0390625]]) {
    const step = trainStep(weight, 0.1)
    assert.equal(step.after.weight, expectedWeight)
    assert.equal(step.after.loss, expectedLoss)
    weight = step.after.weight
  }
})

test('learning-rate boundary oscillates and an oversized step increases loss', () => {
  assert.equal(trainStep(0, 0.2).after.weight, 2)
  const boundary = trainStep(0, 0.4)
  assert.equal(boundary.after.weight, 4)
  assert.equal(boundary.after.loss, boundary.before.loss)
  assert.equal(trainStep(4, 0.4).after.weight, 0)
  const tooLarge = trainStep(0, 0.5)
  assert.equal(tooLarge.after.weight, 5)
  assert.ok(tooLarge.after.loss > tooLarge.before.loss)
})

test('another target requires a different optimum and can leave irreducible error', () => {
  const data = [{ x: 1, y: 3 }, { x: 2, y: 5 }]
  const result = inspectWeight(2.6, data)
  assert.ok(Math.abs(result.gradient) < 1e-12)
  assert.ok(Math.abs(result.loss - 0.1) < 1e-12)
  assert.deepEqual(data, [{ x: 1, y: 3 }, { x: 2, y: 5 }])
})

test('invalid and overflowing calculations fail explicitly', () => {
  for (const weight of [NaN, Infinity, '', null, true]) assert.throws(() => inspectWeight(weight))
  for (const rate of [0, -1, Infinity, '0.1']) assert.throws(() => trainStep(0, rate))
  assert.throws(() => inspectWeight(0, []))
  assert.throws(() => inspectWeight(0, [{ x: 1 }]))
  assert.throws(() => predict(Number.MAX_VALUE, 2))
  assert.throws(() => inspectWeight(1e200))
})
