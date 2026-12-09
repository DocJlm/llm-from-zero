<script setup>
import {computed,ref,useId} from 'vue'
import extra from '../data/failure-intervals-v2.json'
import examples from '../data/failure-evidence-examples.json'
import {archivedRecord,intervalRecord,intervalPosition as x,decisionText} from '../utils/failure-evidence.mjs'
const props=defineProps({mode:{type:String,default:'archive'}}),uid=useId()
const mode=computed(()=>props.mode==='intervals'?'intervals':'archive')
const archiveId=ref('saved_check_path'),scenarioId=ref('wide_near_zero')
const archive=computed(()=>archivedRecord(examples,archiveId.value))
const alpha=ref(0.05),digits=ref(4)
const series=computed(()=>extra.views.find(v=>v.alpha===alpha.value))
const scenario=computed(()=>intervalRecord({report:series.value},scenarioId.value))
const level=t=>Math.round(100*t.interval_level)+'%'
const zeroLevel=computed(()=>level(scenario.value.zero_test))
const equivalenceLevel=computed(()=>level(scenario.value.equivalence_test))
const sourceIndex=computed(()=>examples.report.cases.some(c=>c.id===scenarioId.value)?0:1)
const archiveText={
  saved_check_path:{title:'PPO：保存验证入口报错',observation:'数值检查已经完成，随后Python在保存路径身份检查中抛出ValueError；外层终端却报告退出码0。',limits:'没有据此证明PPO数学失败、原报告无效或训练成绩改善。'},
  fixture_identity_blind:{title:'DPO：改了标签，身份却没变',observation:'历史静态回归记录显示：只改内存fixture的一个标签，修复前的身份仍然相同。这不是一次修改标签后的训练。',limits:'没有运行坏标签训练，也没有证明DPO无效；增加摘要也不能证明数据科学上适当。'},
  zero_increment_control:{title:'LoRA：错误参考也能通过',observation:'原题的非零 B 组能识别漏乘缩放和重复添加增量这两种错误参考。B 为零时，两种参考都能通过。',limits:'没有修改上游实现，也没有验证所有LoRA输入或证明训练质量提高。'}
}
const interpretation={
  wide_near_zero:'两种区间都还容许较大的差异。现在没有足够精度判断“接近零”是否也意味着“足够小”。',
  precise_near_zero:'90%区间完全在预定边界内，而95%区间包含零。在这些假设下支持小范围等效，仍不能宣布真实差异恰好为零。',
  small_positive_precise:'95%区间完全在零右侧，90%区间仍在预定边界内。可以同时支持非零正差与实际等效，两种问题并不冲突。',
  large_positive_precise:'两个区间都位于正侧，90%区间超出等效范围。这是给定条件下的正方向证据，采用决定还需任务与资源判断。',
  negative_precise:'两个区间都位于负侧。它与上一情形有相同的两项检验标签，方向却相反，不能只读“拒绝”两字。'
}
const record=computed(()=>JSON.stringify({mode:mode.value,result:mode.value==='archive'?archive.value:scenario.value,
  assumption:mode.value==='intervals'?examples.report.assumption:undefined,
  provenance:mode.value==='intervals'?examples.report.input_provenance:undefined,
  sources:mode.value==='archive'?examples.sources:{
    entry_sha256:extra.entry_sha256,core_sha256:extra.core_sha256,precision_audit_sha256:extra.precision_audit_sha256,
    input_sha256:series.value.inputs[sourceIndex.value],report_sha256:series.value.reports[sourceIndex.value]
  }},null,2))
const fmt=v=>Number(v).toFixed(digits.value)
const explanation=computed(()=>{
  const c=scenario.value
  if(c.near_numeric_boundary) return '有一项靠近浮点切点。该项的判断保留为空，另一项仍可单独读取。显示更多位数不能提高原计算精度。'
  if(c.alpha===0.05 && interpretation[c.id]) return interpretation[c.id]
  const [a,b]=c.zero_test.interval
  const [l,r]=c.equivalence_test.interval
  const first=a>0?'区间在零右侧':b<0?'区间在零左侧':'区间包含零'
  const second=l<=c.bounds[0]&&r>=c.bounds[1]?'两端均到达或越过界限':
    l<=c.bounds[0]?'左端点到达或越过下界':r>=c.bounds[1]?'右端点到达或越过上界':'两个端点都严格在界内'
  return zeroLevel.value+' '+first+'。'+equivalenceLevel.value+' 区间的'+second+'。'
})
function reset(){archiveId.value='saved_check_path';scenarioId.value='wide_near_zero';alpha.value=0.05;digits.value=4}
</script>

<template>
  <section class="fe-lab" :data-failure-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="fe-kicker">{{mode==='archive'?'01 / 先定位证据':'02 / 两个不同的问题'}}</span><span class="fe-origin">{{mode==='archive'?'历史存档 · 分开的作者解释':'作者假设 · 已保存的条件算术'}}</span></header>
    <h3 :id="uid+'-title'">{{mode==='archive'?'同样叫“失败”，证据停在哪一步？':'没有拒绝零差异，就能说足够小吗？'}}</h3>
    <template v-if="mode==='archive'">
      <p>三个案例来自本书已有记录。这里查看当时的观察与解释，不重跑旧实验，也不自动替你的研究判定原因。</p>
      <label :for="uid+'-archive'">选择历史案例<select :id="uid+'-archive'" v-model="archiveId"><option v-for="(item,id) in archiveText" :key="id" :value="id">{{item.title}}</option></select></label>
      <div class="fe-evidence" aria-live="polite">
        <article><h4>存档实际观察</h4><p>{{archiveText[archiveId].observation}}</p></article>
        <article><h4>作者怎样解释</h4><p>{{archive.author_interpretation}}</p></article>
        <article><h4>能区分解释的检查</h4><p>{{archive.next_discriminating_check}}</p></article>
        <article class="fe-limit"><h4>这份证据还没有证明</h4><p>{{archiveText[archiveId].limits}}</p></article>
      </div>
      <div v-if="archiveId==='zero_increment_control'" class="fe-scroll" tabindex="0" role="region" aria-label="四条历史对照记录，窄屏可横向滚动">
        <table><caption>原CPU线性检查的保存值；错误参考由作者故意构造</caption><thead><tr><th scope="col">输入</th><th scope="col">错误参考</th><th scope="col">检查结果</th><th scope="col">最大绝对误差</th></tr></thead><tbody><tr v-for="row in archive.observed" :key="row.pointer"><th scope="row">{{row.zero_b?'零B':'非零B'}}</th><td>{{row.reference_variant==='missing'?'漏乘缩放':'增量加两遍'}}</td><td>{{row.passed?'通过':'失败'}}</td><td>{{row.max_abs_error}}</td></tr></tbody></table>
      </div>
      <details class="fe-identities"><summary>展开原件路径、范围与校验值（{{archive.evidence.length}}项）</summary><ul><li v-for="e in archive.evidence" :key="e.path"><code>{{e.path}}</code><span>{{e.bytes}}字节 · {{e.location}}</span><code>SHA256 {{e.sha256}}</code></li></ul></details>
      <p class="fe-note">建议检查是在解释旧证据的辨别路径；已经做过的历史检查不因切换案例而成为新的待跑任务。</p>
    </template>
    <template v-else>
      <p>估计差值为“新减旧”。下面有五个原例和六个临界附近的例子，均假定估计服从正态分布，标准误 s 已知。先选正向甲、正向乙，比较两个右端点。</p>
      <label :for="uid+'-scenario'">选择假设情形<select :id="uid+'-scenario'" v-model="scenarioId">
        <optgroup label="五个原例"><option v-for="c in series.cases.slice(0,5)" :key="c.id" :value="c.id">{{c.title}}</option></optgroup>
        <optgroup label="靠近 α = 0.05 的切点"><option v-for="c in series.cases.slice(5)" :key="c.id" :value="c.id">{{c.title}}</option></optgroup>
      </select></label>
      <div class="fe-settings">
        <label :for="uid+'-alpha'">显著性水平 α<select :id="uid+'-alpha'" v-model="alpha">
          <option v-for="a in [0.01,0.05,0.1]" :key="a" :value="a">{{a.toFixed(2)}} · {{Math.round((1-a)*100)}}% 与 {{Math.round((1-2*a)*100)}}%</option>
        </select></label>
        <label :for="uid+'-digits'">端点显示位数<select :id="uid+'-digits'" v-model="digits">
          <option :value="4">小数点后 4 位</option><option :value="8">小数点后 8 位</option>
        </select></label>
      </div>
      <dl class="fe-inputs" :class="{'fe-long':scenario.estimate.toString().length>10}"><div><dt>估计差值</dt><dd>{{scenario.estimate}}</dd></div><div><dt>给定已知s</dt><dd>{{scenario.known_se}}</dd></div><div><dt>等效边界</dt><dd>(−0.2, 0.2)</dd></div></dl>
      <div class="fe-chart">
        <svg viewBox="0 -22 620 242" role="img" :aria-labelledby="uid+'-chart-title '+uid+'-chart-desc'">
          <title :id="uid+'-chart-title'">{{scenario.title}}：{{zeroLevel}} 与 {{equivalenceLevel}} 区间</title>
          <desc :id="uid+'-chart-desc'">横轴为新减旧的抽象分数差。阴影为预定等效范围，竖虚线为零，圆点为估计。两行分别显示双侧零差异检验和双单侧等效检验采用的区间。</desc>
          <rect :x="x(-.2)" y="20" :width="x(.2)-x(-.2)" height="140" class="fe-band"/>
          <line :x1="x(0)" y1="20" :x2="x(0)" y2="160" class="fe-zero"/>
          <text :x="x(0)" y="11" text-anchor="middle" class="fe-axis-text">预定等效范围</text>
          <g v-for="(test,i) in [scenario.zero_test,scenario.equivalence_test]" :key="i" :class="i?'fe-tost':'fe-null'">
            <text x="6" :y="62+i*64" dominant-baseline="central" class="fe-row-label">{{level(test)}}</text>
            <line :x1="x(test.interval[0])" :x2="x(test.interval[1])" :y1="62+i*64" :y2="62+i*64" class="fe-interval"/>
            <line v-for="(v,j) in test.interval" :key="j" :x1="x(v)" :x2="x(v)" :y1="54+i*64" :y2="70+i*64" class="fe-cap"/>
            <circle :cx="x(scenario.estimate)" :cy="62+i*64" r="5"/>
          </g>
          <line x1="70" x2="550" y1="166" y2="166" class="fe-axis"/>
          <g v-for="v in [-.6,-.4,-.2,0,.2,.4,.6]" :key="v"><line :x1="x(v)" :x2="x(v)" y1="166" y2="172" class="fe-axis"/><text :x="x(v)" y="202" text-anchor="middle" class="fe-axis-text">{{v}}</text></g>
        </svg>
      </div>
      <div class="fe-decisions" aria-live="polite">
        <article><h4>问题一：零差异</h4><strong>{{decisionText(scenario.zero_test.reject,'zero')}}</strong><p>{{zeroLevel}} 区间 [{{fmt(scenario.zero_test.interval[0])}}, {{fmt(scenario.zero_test.interval[1])}}]</p></article>
        <article class="fe-equivalence"><h4>问题二：所设范围内等效</h4><strong>{{decisionText(scenario.equivalence_test.reject_union_null,'equivalence')}}</strong><p>{{equivalenceLevel}} 区间 [{{fmt(scenario.equivalence_test.interval[0])}}, {{fmt(scenario.equivalence_test.interval[1])}}]</p></article>
      </div>
      <p class="fe-explanation">{{explanation}}</p>
      <p class="fe-note">两种检验都取 α = {{alpha.toFixed(2)}}。换 α 会切换预先计算的记录。改变小数位只调整显示，判定仍读取同一份报告。</p>
      <p class="fe-note">s 由题目给定。切换这些假设不能证明实际数据满足正态、已知标准误或预先停止的要求。</p>
    </template>
    <footer><span>查看已有记录，不执行模型</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="fe-record"><summary>查看完整记录与来源身份</summary><pre tabindex="0">{{record}}</pre></details>
  </section>
</template>

<style scoped>
.fe-lab{--fe-ink:#225e94;--fe-warm:#8b4f21;margin:32px 0;padding:26px;min-width:0;border:1px solid var(--vp-c-divider);border-top:3px solid var(--fe-ink);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
.fe-lab header,.fe-lab footer{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}.fe-kicker{font:600 12px/1.6 var(--vp-font-family-mono);color:var(--fe-ink)}.fe-origin,.fe-lab footer>span{font-size:12px;color:var(--vp-c-text-2)}.fe-lab h3{font-size:23px;line-height:1.5;margin:12px 0 20px}.fe-lab p{font-size:14px;line-height:1.9;margin:12px 0}.fe-lab label{display:block;font-size:13px;font-weight:600;min-width:0}.fe-lab select{display:block;width:100%;min-height:44px;padding:10px;margin-top:8px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit}.fe-lab button{min-height:44px;padding:9px 14px;font:600 13px/1.4 var(--vp-font-family-base);border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:var(--fe-ink);cursor:pointer}.fe-lab :is(select,button,summary,pre,.fe-scroll):focus-visible{outline:3px solid var(--fe-ink);outline-offset:3px}.fe-evidence{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:24px 0}.fe-evidence article,.fe-decisions article{padding:16px;background:var(--vp-c-bg);border-left:2px solid var(--fe-ink);min-width:0}.fe-lab h4{font-size:13px;line-height:1.8;margin:0 0 10px;color:var(--fe-ink)}.fe-evidence p{margin:0}.fe-evidence .fe-limit{border-left-color:var(--fe-warm)}.fe-limit h4{color:var(--fe-warm)}.fe-scroll{max-width:100%;overflow-x:auto;margin:22px 0}.fe-scroll table{display:table;min-width:540px;width:100%;margin:0;font-size:calc(var(--ev-table-unit) * 12);border-collapse:collapse;white-space:nowrap}.fe-scroll caption{font-size:calc(var(--ev-table-unit) * 12);text-align:left;white-space:normal;color:var(--vp-c-text-2);padding-bottom:10px}.fe-scroll :is(th,td){padding:9px 8px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);color:var(--vp-c-text-1)}.fe-scroll td:last-child{font-family:var(--vp-font-family-mono)}.fe-lab summary{min-height:44px;font-size:13px;line-height:1.8;padding:10px 0;cursor:pointer}.fe-identities ul{padding-left:18px}.fe-identities li{margin:14px 0}.fe-identities code{display:block;overflow-wrap:anywhere;white-space:normal;font-size:12px;color:var(--vp-c-text-1)}.fe-identities span{display:block;font-size:12px;overflow-wrap:anywhere;margin:6px 0;color:var(--vp-c-text-2)}.fe-inputs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:22px 0}.fe-inputs>div{min-width:0;padding:10px 0;border-bottom:1px solid var(--vp-c-divider)}.fe-inputs dt{font-size:12px;color:var(--vp-c-text-2)}.fe-inputs dd{font:600 20px/1.6 var(--vp-font-family-mono);margin:6px 0 0;color:var(--fe-ink)}.fe-band{fill:var(--fe-ink);opacity:.08}.fe-zero{stroke:var(--vp-c-text-2);stroke-dasharray:4 4}.fe-axis{stroke:var(--vp-c-text-2)}.fe-axis-text{fill:var(--vp-c-text-2);font:12px var(--vp-font-family-base)}.fe-null{color:var(--fe-ink)}.fe-tost{color:var(--fe-warm)}.fe-row-label{fill:currentColor;font:600 14px var(--vp-font-family-mono)}.fe-interval{stroke:currentColor;stroke-width:3}.fe-cap{stroke:currentColor;stroke-width:2}.fe-lab circle{fill:currentColor}.fe-decisions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.fe-decisions strong{font-size:18px;line-height:1.6;color:var(--fe-ink)}.fe-decisions p{font:12px/1.8 var(--vp-font-family-mono);overflow-wrap:anywhere;margin-bottom:0}.fe-decisions .fe-equivalence{border-left-color:var(--fe-warm)}.fe-equivalence h4,.fe-equivalence strong{color:var(--fe-warm)}.fe-explanation{border-left:2px solid var(--fe-warm);padding-left:14px}.fe-lab .fe-note{font-size:12px;color:var(--vp-c-text-2)}.fe-lab footer{margin-top:24px;border-top:1px solid var(--vp-c-divider);padding-top:18px}.fe-record{margin-top:14px}.fe-record pre{padding:16px;max-height:320px;overflow:auto;white-space:pre;background:var(--vp-c-bg);font-size:12px}
.dark .fe-lab{--fe-ink:#9cc9ed;--fe-warm:#f1bf88}
@media(max-width:620px){.fe-lab{padding:18px 14px}.fe-lab h3{font-size:21px}.fe-origin{width:100%}.fe-evidence,.fe-decisions{grid-template-columns:1fr}.fe-inputs{grid-template-columns:repeat(2,minmax(0,1fr))}.fe-inputs>div:last-child{grid-column:1/-1}.fe-evidence article,.fe-decisions article{padding:14px}}
.fe-settings{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:14px}
.fe-inputs dd{font-size:clamp(15px,2vw,18px);overflow-wrap:anywhere}
.fe-inputs.fe-long>div:first-child{grid-column:1/-1}
.fe-inputs.fe-long>div:last-child{grid-column:auto}
.fe-inputs.fe-long{grid-template-columns:1fr 1fr}
@media(max-width:520px){.fe-settings{grid-template-columns:1fr}.fe-inputs dd{font-size:15px}}
.fe-chart{container-type:inline-size;max-width:100%;margin:18px 0}
.fe-chart svg{display:block;width:100%;height:auto}
.fe-chart .fe-axis-text{font-size:16px}
.fe-chart .fe-row-label{font-size:17px}
@container (max-width:470px){
  .fe-chart .fe-axis-text,.fe-chart .fe-row-label{font-size:21px}
  .fe-chart .fe-interval{stroke-width:4}
}
@container (max-width:350px){
  .fe-chart .fe-axis-text,.fe-chart .fe-row-label{font-size:26px}
  .fe-chart .fe-interval{stroke-width:5}
  .fe-chart .fe-cap,.fe-chart .fe-zero,.fe-chart .fe-axis{stroke-width:2.5}
  .fe-chart circle{r:8px}
}
@container (max-width:268px){
  .fe-chart .fe-axis-text,.fe-chart .fe-row-label{font-size:30px}
}
</style>
