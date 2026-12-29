// The same immutable tapes were read by the CPU sampler and the independent scalar replay.
export function replayStep(data, index, step, row) {
  const run = data.variants.find(v => v.index === index)
  if (!run || !Number.isInteger(step) || step < 1 || step > run.steps.length || ![0,1].includes(row)) {
    throw new RangeError('Expected a recorded Lab52 step and a valid row')
  }
  const sample = run.steps[step-1]
  const start = run.steps[0].before[row]
  const accepted = sample.selected[row]
  const cells = sample.before[row].map((before,i) => {
    const choice = sample.candidates[row][i]
    const selected = accepted.includes(i)
    const state = before===7 ? '占位' : start[i]!==5 ? '固定' : before!==5 ? '已填' : selected ? '写入' : '待定'
    const token = n => n===5 ? 'M' : data.tokens[n]
    return {before: token(before), choice: choice<0?'':token(choice), state, after: selected?choice:before}
  })
  const display = run.display[row].map(i => data.tokens[i]).join(' ') || '空串'
  return {cells, count: sample.remaining[row].length, accepted: accepted.length,
    budget: run.candidates, display: step===run.steps.length?display:null}
}
