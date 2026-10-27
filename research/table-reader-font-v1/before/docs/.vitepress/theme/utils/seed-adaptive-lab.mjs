export const intervalOptions = [[0,0],[1,1],[2,2],[0,1],[1,2],[0,2]]
export const evidencePresets = {
 missing: { label:'只差最后一盒', intervals:[[1,1],[2,2],[0,2]], marked:[false,false,false], total:4, minimum:0, world:[1,2,2] },
 other: { label:'换一个隐藏世界', intervals:[[1,1],[2,2],[0,2]], marked:[false,false,false], total:4, minimum:0, world:[1,2,0] },
 certain: { label:'无需查询的条件', intervals:[[0,2],[0,2],[0,2]], marked:[false,false,false], total:6, minimum:0, world:[1,2,2] },
 both: { label:'总量与标记两条件', intervals:[[0,2],[0,2],[0,2]], marked:[true,false,true], total:3, minimum:2, world:[0,2,1] }
}
export function decisionLedger(fast, slow, penalty) {
 for (const n of [fast,slow,penalty]) if (!Number.isInteger(n)) throw Error('integer inputs required')
 if (fast<0||fast>1000||slow<0||slow>1000||penalty<0||penalty>10) throw Error('input range')
 const fastScore=fast-penalty*8,slowScore=slow-penalty*80,delta=slowScore-fastScore
 return {fastScore,slowScore,delta,gain:slow-fast,extraCost:penalty*72,choice:delta>0?'深入路径':delta<0?'快速路径':'两者持平'}
}
export function beliefLedger(intervals, marked, total, minimum) {
 if (!Array.isArray(intervals)||intervals.length!==3||marked.length!==3||marked.some(x=>typeof x!=='boolean'))throw Error('three boxes required')
 if (![total,minimum].every(n=>Number.isInteger(n)&&n>=0&&n<=6))throw Error('threshold range')
 for(const pair of intervals)if(!Array.isArray(pair)||pair.length!==2||!pair.every(Number.isInteger)||!intervalOptions.some(x=>x[0]===pair[0]&&x[1]===pair[1]))throw Error('interval range')
 const worlds=[]
 for(let a=intervals[0][0];a<=intervals[0][1];a++)for(let b=intervals[1][0];b<=intervals[1][1];b++)for(let c=intervals[2][0];c<=intervals[2][1];c++){
  const values=[a,b,c],sum=a+b+c,markedSum=values.reduce((s,v,i)=>s+(marked[i]?v:0),0)
  worlds.push({values,pass:sum<=total&&markedSum>=minimum})
 }
 const pass=worlds.filter(x=>x.pass).length
 return {worlds,pass,fail:worlds.length-pass,total:worlds.length,status:pass===0?'FAIL':pass===worlds.length?'PASS':'UNRESOLVED',
         lower:intervals.reduce((s,x)=>s+x[0],0),upper:intervals.reduce((s,x)=>s+x[1],0)}
}
export function revealBox(intervals, world, opened, index, remaining) {
 if (!Number.isInteger(index)||index<0||index>=3||!Number.isInteger(remaining)||remaining<0)throw Error('query arguments')
 if (remaining===0||opened.includes(index))return {accepted:false,intervals:intervals.map(x=>[...x]),opened:[...opened],remaining}
 const value=world[index]
 if(!Number.isInteger(value)||value<intervals[index][0]||value>intervals[index][1])throw Error('world outside interval')
 const next=intervals.map((x,i)=>i===index?[value,value]:[...x])
 return {accepted:true,intervals:next,opened:[...opened,index],remaining:remaining-1,value}
}
export function recordedBudget(conditions,strategy,queries,thoughts=false,limit=16) {
 const name=thoughts?`minimax-bounds-t${limit}`:`${strategy}-q${queries}`
 const row=conditions.find(x=>x.name===name)
 if(!row||(thoughts&&strategy!=='minimax'))throw Error('unregistered condition')
 return row
}
