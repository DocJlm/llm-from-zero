export const warehouseMap={nodes:['A','B','C','D','E','F'],start:'A',goal:'B',waypoints:['C','D'],edges:['AC','CD','DB','AD','AB','CE','EC','BF','FB']}
export const routeExamples=[
 {id:'valid',label:'按顺序取齐',text:'C D B STOP'},
 {id:'goal',label:'只报终点',text:'B STOP'},
 {id:'order',label:'先拿第二件',text:'D B STOP'},
 {id:'edge',label:'跳过通道',text:'C B STOP'},
 {id:'detour',label:'合法绕行',text:'C E C D B STOP'}
]
export function warehouseExample(text,budget=8){
 if(!Number.isInteger(budget)||budget<1||budget>64)throw new Error('invalid action budget')
 const actions=typeof text==='string'&&text.trim()?text.trim().split(/[\s,，]+/u):[]
 const flawed=actions.length>=2&&actions.length<=budget&&actions.at(-1)==='STOP'&&actions.at(-2)==='B'&&actions.slice(0,-1).every(a=>warehouseMap.nodes.includes(a))
 let reason='success',at=null,previous='A',picked=0
 if(typeof text!=='string')reason='invalid_format'
 else if(!actions.length)reason='empty_output'
 else if(actions.some(a=>a!=='STOP'&&!warehouseMap.nodes.includes(a)))reason='unknown_action'
 else if(actions.filter(a=>a==='STOP').length!==1||actions.at(-1)!=='STOP')reason='stop_contract'
 else if(actions.length>budget)reason='over_budget'
 else{
  for(let i=0;i<actions.length-1;i++){
   const node=actions[i]
   if(!warehouseMap.edges.includes(previous+node)){reason='missing_edge';at=i+1;break}
   if(node==='D'&&picked===0){reason='order_violation';at=i+1;break}
   if(picked<2&&node===warehouseMap.waypoints[picked])picked++
   previous=node
  }
  if(reason==='success'&&picked!==2)reason='missing_pickup'
  if(reason==='success'&&previous!=='B')reason='wrong_endpoint'
 }
 const explanations={success:'两件都取到，并在B结束。',invalid_format:'输入需要是动作文字。',empty_output:'还没有输出，仍保留这道题。',unknown_action:'只允许A至F和大写STOP。',stop_contract:'必须恰好一个STOP，而且放在最后。',over_budget:'STOP也占一步，当前输出超过预算。',missing_edge:`第${at}步没有对应的单向通道。`,order_violation:'还没拿到C的第一件货，就进入了D。',missing_pickup:'到终点不代表两件货都拿齐。',wrong_endpoint:'已经取齐，但停止地点不是B。'}
 return {actions,actionCount:actions.length,budget,flawed:Number(flawed),strict:Number(reason==='success'),reason,explanation:explanations[reason],denominator:1}
}
export function gaeExample(length=64,alpha=1){
 if(!Number.isInteger(length)||length<1||length>4096||typeof alpha!=='number'||!Number.isFinite(alpha)||alpha<=0)throw new Error('invalid GAE example')
 const lambda=1-1/(alpha*length),valid=lambda>=0&&lambda<1
 const positions=[0,Math.floor((length-1)/2),length-1]
 return {length,alpha,lambda,valid,rows:positions.map((position,i)=>({label:['第一个动作','中间动作','最后一个动作'][i],position:position+1,
  fixed:.95**(length-1-position),adaptive:valid?lambda**(length-1-position):null}))}
}
export function tokenMeanExample(longLength=8){
 if(!Number.isInteger(longLength)||longLength<1||longLength>12)throw new Error('invalid response length')
 return {shortLength:2,longLength,sequenceMean:2,tokenMean:(2+3*longLength)/(2+longLength),tokens:2+longLength}
}
export function seedSchedule(fraction=.5){
 if(![.5,.75,1].includes(fraction))throw new Error('invalid release fraction')
 const workers=Array.from({length:4},(_,id)=>({id,available:0}))
 const rows=[2,3,5,8,13,21,34,55].map((duration,index)=>{
  workers.sort((a,b)=>a.available-b.available||a.id-b.id);const w=workers[0],start=w.available;w.available+=duration
  return {id:index+1,duration,start,finish:w.available,worker:w.id+1}
 }).sort((a,b)=>a.finish-b.finish||a.id-b.id)
 const boundary=rows[Math.ceil(rows.length*fraction)-1].finish,released=rows.filter(r=>r.finish<=boundary)
 return {rows:rows.map(r=>({...r,released:r.finish<=boundary})),boundary,released:released.length,pending:8-released.length,
  final:63,totalService:141,denominator:8,earlyMean:released.reduce((n,r)=>n+r.duration,0)/released.length,allMean:17.625}
}
