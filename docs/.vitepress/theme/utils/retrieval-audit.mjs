export const depths = [1,3,6]

function fraction(hits, total) {
  if (!total) return '无定义'
  let a=hits, b=total
  while (b) [a,b]=[b,a%b]
  return a===total ? String(hits/a) : (hits/a)+'/'+(total/a)
}

export function measure(order, relevant, depth) {
  if (!depths.includes(depth) || !Array.isArray(order) || !Array.isArray(relevant) ||
      new Set(order).size!==order.length || new Set(relevant).size!==relevant.length) {
    throw new RangeError('榜单、相关项或截断深度不适用')
  }
  const ids = order.slice(0,depth)
  const found = ids.filter(id=>relevant.includes(id))
  const first = ids.indexOf(found[0])
  return {
    ids, precision:fraction(found.length,depth), recall:fraction(found.length,relevant.length),
    rr:first<0 ? '0' : fraction(1,first+1)
  }
}

export function explain(id) {
  if (id==='C04') return '学习者的四道主问题之一。没有正例，召回率无定义，另看是否恰当说明资料不足。'
  if (id==='C05') return '教师可用的资料不同，单列权限对照。这里只保存了检索结果。'
  if (id==='C06') return '访客没有可见候选。请求执行过，返回了空榜。'
  if (id==='C07') return '问题只有空白，检索前就被拒绝，不能给它补一张空榜。'
  if (['C08','C09','C10','C11'].includes(id)) return '沿用 C01 的题干改装包预算。重复计入会给这道题额外权重。'
  if (['C12','C13'].includes(id)) return '作者直接指定材料，用来考查回答。没有检索名次。'
  throw new RangeError('没有这个对照案例')
}
