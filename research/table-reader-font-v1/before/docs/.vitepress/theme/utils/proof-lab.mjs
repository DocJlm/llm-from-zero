// Original bounded teaching checker; complete serialized identity checks live in the Python package.
import data from '../data/proof-lab.json' with { type: 'json' }

export const proofCases = data.cases
export const budgetPresets = data.presets
export const budgetRuns = data.runs
export const atoms = [...'ABCDEFGH']
export const counterLabels = { proposal_calls:'提案请求', candidates:'候选', toy_char_tokens:'玩具字符token',
  verifier_calls:'验证请求', rule_checks:'搜索侧规则检查', node_expansions:'状态展开',
  planner_calls:'规划', repair_calls:'修复', cache_hits:'缓存前提引用' }
export const strategyLabels = { forward:'前向构造', best_first:'best-first队列', repair:'整段修复', lemmas:'引理分解' }
export const statusLabels = { pending:'尚未核完', proof:'已核证明', countermodel:'已核反模型', unknown:'unknown：预算耗尽', invalid:'证据被拒绝' }
export const codeLabels = { missing_fact:'引用了没有给出的事实', forward_or_invalid_step:'引用了尚未完成的步骤',
  unproved_or_cyclic_lemma:'引用了尚未证明的引理，循环不能建立依据', wrong_premise:'引用的前提不符合这条规则',
  wrong_conclusion:'规则不能得到所写结论', wrong_target:'最后得到的内容与原目标不同',
  changed_proven_prefix:'新计划改变了已经证明的目标前缀', cache_prefix:'缓存条目与计划前缀不同',
  cache_dependencies:'声明的依赖与实际引用不同', full_replay_passed:'完整证据支持当前目标',
  countermodel_checked:'条件都成立，而目标为假；条件不蕴含目标', unknown_rule:'规则不存在',
  premise_count:'前提数量不符', assignment:'赋值不完整', countermodel_missing_fact:'赋值未满足已知事实',
  countermodel_breaks_rule:'赋值破坏了一条规则', countermodel_target_true:'这个赋值让目标为真，不能作为反例' }

function fail(code) { const error = new Error(code); error.code = code; throw error }
function need(condition, code) { if (!condition) fail(code) }
const equal = (a,b) => JSON.stringify(a) === JSON.stringify(b)
function resolve(ref, facts, derived, lemmas) {
  if(ref.source==='fact') { need(facts.includes(ref.atom),'missing_fact'); return ref.atom }
  if(ref.source==='step') { need(Number.isInteger(ref.index)&&ref.index>=0&&ref.index<derived.length,'forward_or_invalid_step'); return derived[ref.index] }
  if(ref.source==='lemma') { need(Object.hasOwn(lemmas,ref.id),'unproved_or_cyclic_lemma'); return lemmas[ref.id] }
  fail('reference_source')
}
function checkSteps(world, target, proof, lemmas) {
  const derived=[]
  for(const step of proof.steps) {
    const rule=world.rules.find(r=>r.id===step.rule); need(rule,'unknown_rule')
    need(step.premises.length===rule.if.length,'premise_count')
    need(equal(step.premises.map(r=>resolve(r,world.facts,derived,lemmas)),rule.if),'wrong_premise')
    need(step.conclusion===rule.then,'wrong_conclusion'); derived.push(step.conclusion)
  }
  need(resolve(proof.result,world.facts,derived,lemmas)===target,'wrong_target')
}
const refLabel = r => r.source==='fact'?`事实${r.atom}`:r.source==='step'?`第${r.index+1}步`:`引理${r.id}`

export function proofTrace(id) {
  const c=proofCases.find(x=>x.id===id)
  if(!c)throw new RangeError('请选择已有的证据情境')
  const known=new Set(c.world.facts),lemmas={},trace=[]
  let stage='',label='',detail=''
  const add=(code='ok',status='passed')=>trace.push({stage,label,detail,code,status,known:[...known].sort()})
  try {
    if(c.entries!==null) {
      for(let i=0;i<c.entries.length;i++) {
        const entry=c.entries[i]; stage=`cache-${i}`;label=`重放${entry.id}：证明${entry.target}`
        detail=entry.depends.length?`从原事实与已核${entry.depends.join('、')}重新检查真实证明。`:'从原事实重新检查真实证明，不只相信“已证”标签。'
        need(entry.id===`L${i}`&&entry.target===c.plan.goals[i],'cache_prefix')
        checkSteps(c.world,entry.target,entry.proof,lemmas)
        const refs=[entry.proof.result,...entry.proof.steps.flatMap(s=>s.premises)]
        need(equal([...new Set(refs.filter(r=>r.source==='lemma').map(r=>r.id))].sort(),entry.depends),'cache_dependencies')
        lemmas[entry.id]=entry.target;known.add(entry.target);add()
      }
      if(c.nextPlan!==null) {
        stage='replan';label='核对重规划的已证前缀';detail=`旧前缀${c.plan.goals.slice(0,c.entries.length).join('、')}，新前缀${c.nextPlan.goals.slice(0,c.entries.length).join('、')}。`
        need(equal(c.plan.goals.slice(0,c.entries.length),c.nextPlan.goals.slice(0,c.entries.length)),'changed_proven_prefix');add()
      }
    }
    if(c.kind==='proof') {
      for(let i=0;i<c.proof.steps.length;i++) {
        const step=c.proof.steps[i],rule=c.world.rules.find(r=>r.id===step.rule)
        stage=`step-${i}`;label=`第${i+1}步：${rule?.if.join(' ∧ ')} → ${step.conclusion}`
        detail=`引用${step.premises.map(refLabel).join('、')}，应用${step.rule}。`
        checkSteps(c.world,step.conclusion,{steps:c.proof.steps.slice(0,i+1),result:{source:'step',index:i}},lemmas)
        known.add(step.conclusion);add()
      }
      stage='final';label=`最后核对目标${c.target}`;detail='把最终引用指向的结论，与当前任务的目标逐字对应。'
      checkSteps(c.world,c.target,c.proof,lemmas);add('full_replay_passed')
      return {case:c,trace,verdict:{status:'proof',accepted:true,code:'full_replay_passed'}}
    }
    stage='assignment';label='核对赋值是否满足所有条件';detail='A/B/C/D真，E/F/G/H假；逐项检查事实和四条规则。'
    const values=c.proof.assignment;need(values.length===8&&values.every(v=>typeof v==='boolean'),'assignment')
    const env=Object.fromEntries(atoms.map((a,i)=>[a,values[i]]))
    need(c.world.facts.every(a=>env[a]),'countermodel_missing_fact')
    need(c.world.rules.every(r=>!r.if.every(a=>env[a])||env[r.then]),'countermodel_breaks_rule')
    known.clear();for(const a of atoms)if(env[a])known.add(a);add()
    stage='final';label=`核对目标${c.target}为假`;detail='条件真、目标假，才构成不蕴含的反例；不是证明“非H”。'
    need(!env[c.target],'countermodel_target_true');add('countermodel_checked')
    return {case:c,trace,verdict:{status:'countermodel',accepted:true,code:'countermodel_checked'}}
  } catch(error) {
    if(!error.code)throw error
    detail=codeLabels[error.code]??error.code;add(error.code,'rejected')
    return {case:c,trace,verdict:{status:'invalid',accepted:false,code:error.code}}
  }
}

export function proofView(id, cursor) {
  const result=proofTrace(id)
  if(!Number.isInteger(cursor)||cursor<0||cursor>result.trace.length)throw new RangeError('检查进度越界')
  const done=cursor===result.trace.length
  return {...result,cursor,known:cursor?result.trace[cursor-1].known:result.case.world.facts,
    status:done?result.verdict.status:'pending',message:done?(codeLabels[result.verdict.code]??result.verdict.code):'继续逐项核对；中间步骤通过还不代表原目标已经完成。'}
}

export function budgetRun(target,strategy,preset) {
  const run=budgetRuns.find(x=>x.id===`${target}/${strategy}/${preset}`)
  if(!run)throw new RangeError('请选择已有的目标、策略和预算组合')
  return run
}
export function phaseLabel(phase) {return phase==='root'?'主目标搜索':phase==='final-root'?'最终目标与回放':`引理${Number(phase.split('-')[1])+1}`}
const actions={expand_forward_state:'展开当前状态',inspect_rule:'检查规则是否可用',submit_candidate:'提交候选',verify_candidate:'验证候选',
 repair_after_missing_target:'收到缺失目标诊断，准备修复',build_backward_relevance:'建立目标相关规则集合',expand_queued_state:'展开队列状态',
 initial_plan:'形成初始引理计划',replan_after_exhausted_subgoal:'保留已证前缀并重规划',submit_lemma:'提交候选引理缓存',
 verify_lemma_cache:'重放候选引理缓存',use_proved_lemma:'引用已证引理'}
export const actionLabel = action => actions[action]??action

export function budgetView(run,cursor) {
  const {limits,events}=run.ledger,keys=Object.keys(counterLabels)
  if(!Number.isInteger(cursor)||cursor<0||cursor>events.length)throw new RangeError('账本进度越界')
  if(!equal(Object.keys(limits).sort(),[...keys].sort())||Object.values(limits).some(v=>!Number.isInteger(v)||v<0||v>1000000))throw new TypeError('预算合同不完整')
  const spent=Object.fromEntries(keys.map(k=>[k,0])),phases={}
  for(let i=0;i<cursor;i++) {
    const event=events[i]
    if(event.seq!==i||typeof event.accepted!=='boolean'||!/^(root|lemma-\d+|final-root)$/.test(event.phase))throw new TypeError('事件身份错误')
    for(const [key,value] of Object.entries(event.delta))if(!keys.includes(key)||!Number.isInteger(value)||value<0)throw new TypeError('事件计数错误')
    const failed=Object.entries(event.delta).filter(([key,value])=>spent[key]+value>limits[key]).map(([key])=>key).sort()
    if(!event.accepted) {if(!failed.length||!equal(failed,event.exhausted)||i!==events.length-1)throw new Error('预算拒绝记录不一致');continue}
    if(failed.length)throw new Error('根预算超支')
    const phase=phases[event.phase]??(phases[event.phase]=Object.fromEntries(keys.map(k=>[k,0])))
    for(const [key,value] of Object.entries(event.delta)){spent[key]+=value;phase[key]+=value}
  }
  if(cursor===events.length&&!keys.every(k=>spent[k]===run.ledger.spent[k]))throw new Error('累计账与实际记录不同')
  const current=events[cursor-1]??null,phase=current?.phase??'root'
  return {spent,phases,current,phase,status:cursor===events.length?run.status:'pending',
    phaseSpent:phases[phase]??Object.fromEntries(keys.map(k=>[k,0])),remaining:Object.fromEntries(keys.map(k=>[k,limits[k]-spent[k]]))}
}
