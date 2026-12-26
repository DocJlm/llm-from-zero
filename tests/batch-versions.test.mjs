import test from 'node:test'
import assert from 'node:assert/strict'
import { schedule } from '../docs/.vitepress/theme/utils/batch-versions.mjs'

// Independent clock, no closed-form start/finish or version formula.
function tick(overlap, refresh, update) {
  const batches = []
  const queue = []
  let generating, training, snapshot
  let version = 17
  for (let time = 0; time <= 240; time++) {
    if (training?.end === time) {
      version++
      training = null
      if (version === 22) return batches
    }
    if (generating?.ready === time) {
      queue.push(generating)
      generating = null
    }
    if (!training && queue.length) {
      training = queue.shift()
      Object.assign(training, { current: version, gap: version - training.sampled,
        train: time, wait: time - training.ready, end: time + update })
    }
    if (!generating && batches.length < 5 && (overlap || !training)) {
      const renewed = batches.length % refresh === 0
      if (renewed) snapshot = version
      generating = { number: batches.length + 1, start: time, ready: time + 20, sampled: snapshot, renewed }
      batches.push(generating)
    }
  }
  assert.fail('schedule did not finish by 240 seconds')
}

test('Five batches cost 640 or 896 reserved GPU seconds in the example', () => {
  const serial = schedule(false, 1, 12)
  const pipeline = schedule(true, 1, 12)
  assert.deepEqual([serial.seconds, serial.reserved, serial.maxGap], [160, 640, 0])
  assert.deepEqual([pipeline.seconds, pipeline.reserved, pipeline.maxGap], [112, 896, 1])
  assert.deepEqual(pipeline.rows.map(row => row.gap), [0, 1, 1, 1, 1])
  assert.deepEqual(schedule(false, 2, 12).rows.map(row => row.gap), [0, 1, 0, 1, 0])
})

test('An update at second 40 is visible to batch three, even without queueing', () => {
  const tied = schedule(true, 1, 20).rows
  assert.equal(tied[0].end, tied[2].start)
  assert.equal(tied[2].sampled, 18)
  assert.equal(tied[2].current, 19)
  assert.deepEqual(tied.map(row => row.wait), [0, 0, 0, 0, 0])
  const slow = schedule(true, 1, 28).rows
  assert.deepEqual(slow.map(row => row.wait), [0, 8, 16, 24, 32])
  assert.deepEqual(slow.map(row => row.gap), [0, 1, 2, 2, 2])
})

test('All 18 schedules agree with a clock, including FIFO, refresh and device reservations', () => {
  for (const overlap of [false, true]) {
    for (const update of [12, 20, 28]) {
      for (const refresh of [1, 2, 3]) {
        const actual = schedule(overlap, refresh, update)
        assert.deepEqual(actual.rows, tick(overlap, refresh, update))
        const expected = overlap ? 20 + update + 4 * Math.max(20, update) : 5 * (20 + update)
        assert.equal(actual.seconds, expected)
        assert.equal(actual.devices, overlap ? 8 : 4)
        assert.equal(actual.reserved, expected * (overlap ? 8 : 4))
        assert.equal(actual.maxGap, Math.max(...actual.rows.map(row => row.gap)))
      }
    }
  }
})

test('Reject unsupported modes, non-integral refresh intervals and unknown durations', () => {
  for (const args of [[1, 1, 12], ['false', 1, 12], [false, 0, 12], [true, 1.5, 12],
    [false, 4, 12], [true, 2, NaN], [false, 1, 10], [true, 1, '12']]) {
    assert.throws(() => schedule(...args), typeof args[0] === 'boolean' ? RangeError : TypeError)
  }
})
