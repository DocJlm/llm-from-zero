// Fixed manual decisions for hypothetical-c01-v1. The toggle changes only review progress.
export const claims = [
  ['初值是5','直接记录'],
  ['学习率为0.25','直接记录'],
  ['当前位置的梯度为4','推导支持'],
  ['一步后w变成4','推导支持'],
  ['这次batch是32','尚未建立'],
  ['训练数据来自公开中文语料','尚未建立']
]
export function evidenceCoverage(checked) {
  if (!Array.isArray(checked) || checked.length!==claims.length ||
      !Array.from(checked).every(v=>typeof v==='boolean')) throw new RangeError('Choose six review states')
  const reviewed = checked.filter(Boolean).length
  const pending = checked.length-reviewed
  const yes = checked.filter((v,i)=>v && claims[i][1]!=='尚未建立').length
  return {
    support:reviewed ? yes+' / '+reviewed : '未定义',
    coverage:reviewed+' / 6',
    range:yes+' / 6'+(pending?' 至 '+(yes+pending)+' / 6':''),
    pending, insufficient:reviewed-yes
  }
}
