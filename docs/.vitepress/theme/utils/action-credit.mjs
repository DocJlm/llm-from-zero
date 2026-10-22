export function gae(values,rewards,gamma,lambda,bootstrap=0) {
  if(!values.length||values.length!==rewards.length||![gamma,lambda,bootstrap,...values,...rewards].every(Number.isFinite)||gamma<0||gamma>1||lambda<0||lambda>1) throw new RangeError('Invalid GAE inputs')
  const advantage=Array(values.length).fill(0),deltas=Array(values.length).fill(0)
  let next=bootstrap,tail=0
  for(let i=values.length-1;i>=0;i--) { deltas[i]=rewards[i]+gamma*next-values[i];tail=deltas[i]+gamma*lambda*tail;advantage[i]=tail;next=values[i] }
  return {advantage,deltas}
}
export function actionCredit({gamma=1,lambda=.9,observations=1,observationValue=8,reward=1,bootstrap=0}={}) {
  if(!Number.isInteger(observations)||observations<0||observations>4||!Number.isFinite(observationValue)||!Number.isFinite(reward)) throw new RangeError('Invalid observation inputs')
  const actions=[{kind:'action',label:'动作1',value:.2,reward:0}, {kind:'action',label:'动作2',value:.4,reward}]
  const trace=[actions[0],...Array.from({length:observations},(_,i)=>({kind:'observation',label:'观察'+(i+1),value:observationValue,reward:0})),actions[1]]
  const correct=gae(actions.map(x=>x.value),actions.map(x=>x.reward),gamma,lambda,bootstrap)
  const all=gae(trace.map(x=>x.value),trace.map(x=>x.reward),gamma,lambda,bootstrap)
  const wrong=all.advantage.filter((_,i)=>trace[i].kind==='action')
  return {correct,wrong,trace:trace.map((r,i)=>({...r,wrongAdvantage:all.advantage[i],wrongDelta:all.deltas[i]})),
    error:wrong[0]-correct.advantage[0],nextActionDiscount:gamma*lambda,wrongNextActionDiscount:(gamma*lambda)**(observations+1)}
}
