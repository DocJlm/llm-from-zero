export const choices = ['A','B','平局','无法判断','解析失败']
export const pairs = {
  J01:['O01','O02'], J02:['O05','O03'], J03:['O04','O06'], J04:['O07','O08']
}

export function compareOrder(forward, reverse) {
  const map = (choice,ids) => {
    if (!Number.isInteger(choice) || choice<0 || choice>=choices.length) throw new RangeError('Invalid choice')
    return ids[choice] ?? choices[choice]
  }
  const first = map(forward,pairs.J01)
  const second = map(reverse,[...pairs.J01].reverse())
  const complete = forward<3 && reverse<3
  return {
    first, second,
    label:!complete ? '缺少完整对照' : first===second ? '一致' : '分歧',
    ratio:!complete ? '未定义' : first===second ? '1 / 1' : '0 / 1',
    why:!complete ? '两边都给出 A、B 或平局才能比较。这一组不进入分母。'
      : first===second ? '两次还原后相同。仍需回到准则核对理由。'
      : '同一组出现两种判决。保留两次原判，不合成平局。'
  }
}

export function makePlan(source) {
  const slots = []
  const payloads = {}
  function add(mode, id, mapping, input) {
    payloads[id] = input
    for (const repeat of [1,2]) {
      slots.push({ id:id+'-'+repeat, mode, repeat, payload:id, mapping,
        status:'not_run', raw_response:null, usage:null, parsed:null })
    }
  }
  const origins = {}
  for (const [id,{item,origin,text}] of Object.entries(source.answers)) {
    origins[id] = { item, origin }
    add('single',id,{ answer:id },{...source.items[item], candidate_answer:text})
  }
  for (const [id,[a,b]] of Object.entries(pairs)) {
    const item = origins[a].item
    if (origins[b].item!==item) throw new Error('Different questions')
    for (const order of ['AB','BA']) {
      const mapping = order==='AB' ? { A:a, B:b } : { A:b, B:a }
      const candidates = Object.entries(mapping).map(([label,answer])=>({label,text:source.answers[answer].text}))
      add('pair',id+'-'+order,mapping,{...source.items[item],mode:'pair_content_v1',candidates})
    }
  }
  return {
    version:'judge-plan-v1', case_version:'public-demo-v1', rubric_version:'rubric-v1',
    judge:null, sampling:null, seed:null, output_limit:null, tools:'none',
    instructions:{single:source.single,pair:source.pair}, origins, payloads, slots
  }
}
