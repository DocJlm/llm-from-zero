// Lab34 authored excerpts. For these lengths, no other cleaned record shares a fragment.
export const reference = '数组形状是二行三列，全部元素相加后得到几个数？'
export const records = {
  r15: '课程自测原题：数组形状是二行三列，全部元素相加后得到几个数？参考答案：一个数。',
  r16: '有一张两行、每行三个元素的表，把六个数合起来求总和，结果是一个标量。这就是那道自测题的答案。',
  r07: '本次练习使用同一份训练记录、同一初始参数和相同更新次数，其他设置全部固定。学习率设置为0.1。',
  r08: '本次练习使用同一份训练记录、同一初始参数和相同更新次数，其他设置全部固定。学习率设置为0.01。',
  r22: '列表中的索引从零开始。取第一个元素时写下标零，访问不存在的下标会触发错误。'
}
export const lengths = [8,3,2,23]
export function fragments(text, width) {
  if (!Number.isInteger(width) || width<1) throw new RangeError('Expected positive fragment length')
  const chars = Array.from(text.normalize('NFC').replace(/\s/gu,''))
  const seen = new Set()
  for (let i=0;i+width<=chars.length;i++) seen.add(chars.slice(i,i+width).join(''))
  return seen
}
export function overlapWithQuestion(width,key) {
  if (!lengths.includes(width) || !Object.hasOwn(records,key)) throw new RangeError('Unknown comparison')
  const target = fragments(reference,width)
  const grams = Object.fromEntries(Object.entries(records).map(([id,text])=>
    [id,[...fragments(text,width)].filter(v=>target.has(v)).sort()]))
  return {
    grams:grams[key], hits:Object.keys(grams).filter(id=>grams[id].length).sort(),
    related:key==='r15'||key==='r16'
  }
}
