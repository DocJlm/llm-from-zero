import { outcomeNames } from './capability-project.mjs'

export const modes = { question: '逐题计分', at_least_one: '至少一种对', both: '两种都对' }
export const cells = { kept: '保留', lost: '丢失', gained: '新增', neither: '均错' }
const ensure = (ok, msg) => { if (!ok) throw new RangeError(msg) }
const cell = (a,b) => a ? (b ? 'kept' : 'lost') : (b ? 'gained' : 'neither')

function index(rows) {
  const map = new Map(rows.map(row => [row.id,row]))
  ensure(map.size === rows.length, 'duplicate answer')
  return map
}

function describe(row) {
  ensure(row && typeof row.score.correct === 'boolean' &&
    Object.hasOwn(outcomeNames,row.score.outcome) &&
    row.score.correct === (row.score.outcome === 'correct'), 'unexpected answer')
  if (!['correct','wrong_value'].includes(row.score.outcome)) {
    return {value:outcomeNames[row.score.outcome], correct:false, raw:row}
  }
  const obj = JSON.parse(row.text)
  ensure(row.normal_end && obj.status === 'ok' && Number.isInteger(obj.value), 'unexpected number')
  return {value:String(obj.value), correct:row.score.correct, raw:row}
}

export function makeGroups(data, links, model, split, task) {
  ensure(data.model_order.includes(model) && model !== 'base', 'unknown adaptation')
  const groups = links.groups.filter(g => g.split === split && g.task === task)
  ensure(groups.length > 0 && new Set(groups.map(g => g.parent)).size === groups.length, 'invalid groups')
  const role = 'cpu-old-'+split
  const base = index(data.old_records.base[role]), next = index(data.old_records[model][role])
  const seen = new Set()
  const result = groups.map(({parent,ids}) => {
    const items = ['a','b'].map(key => {
      const id = ids[key], q = data.questions[id]
      ensure(!seen.has(id) && q && q.split === split && q.task === task && q.parent_id === parent, 'wrong pairing')
      seen.add(id)
      const before = describe(base.get(id)), after = describe(next.get(id))
      const truth = JSON.parse(q.answer).value
      for (const answer of [before,after]) {
        ensure(answer.raw.task === task && answer.raw.parent_id === parent, 'mismatched answer')
        ensure(Number.isInteger(truth) && answer.correct === (String(truth) === answer.value), 'score mismatch')
      }
      return {id,key,q,truth,before,after,cell:cell(before.correct,after.correct)}
    })
    ensure(items[0].truth === items[1].truth, 'different facts')
    return {parent,truth:items[0].truth,items}
  })
  for (const answers of [base,next]) {
    ensure([...answers.values()].filter(r=>r.task === task).length === seen.size, 'incomplete groups')
  }
  return result
}

export function countPairs(groups, mode) {
  ensure(Object.hasOwn(modes,mode) && groups.length, 'unknown unit or empty groups')
  const ids = {kept:[],lost:[],gained:[],neither:[]}
  const rows = groups.map(({parent,items}) => {
    if (mode === 'question') {
      for (const item of items) ids[item.cell].push(item.id)
      return items.map(item=>item.cell)
    }
    const passes = side => mode === 'both' ? items.every(i=>i[side].correct) : items.some(i=>i[side].correct)
    const key = cell(passes('before'),passes('after'))
    ids[key].push(parent)
    return [key]
  })
  const before = ids.kept.length + ids.lost.length, after = ids.kept.length + ids.gained.length
  return {rows,ids,before,after,n:groups.length*(mode === 'question' ? 2 : 1),
    retention:before ? ids.kept.length/before : null}
}

export function frequentAnswers(groups, side) {
  ensure(['before','after'].includes(side), 'unknown side')
  const byIds = new Map()
  for (const {items} of groups) {
    for (const item of items) {
      const answer = item[side]
      const key = JSON.stringify(answer.raw.sampled_ids)
      const entry = byIds.get(key) ?? {answer, a:0,b:0}
      entry[item.key]++
      byIds.set(key,entry)
    }
  }
  return [...byIds.values()].sort((x,y)=>(y.a+y.b)-(x.a+x.b))
}
