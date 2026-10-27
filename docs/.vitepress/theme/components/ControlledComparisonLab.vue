<script setup>
import {computed,ref,useId} from 'vue'
import examples from '../data/controlled-comparisons-examples.json'
import {factorialRecord,randomStateRecord} from '../utils/controlled-comparisons.mjs'
const props=defineProps({mode:{type:String,default:'factorial'}}),uid=useId()
const mode=computed(()=>props.mode==='rng'?'rng':'factorial')
const weighting=ref('question'),factor=ref('a'),organization=ref('shared'),draws=ref(3)
const factorial=computed(()=>factorialRecord(examples,{weighting:weighting.value,factor:factor.value}))
const randomState=computed(()=>randomStateRecord(examples,{organization:organization.value,draws:draws.value}))
const record=computed(()=>JSON.stringify({display_mode:mode.value,result:mode.value==='factorial'?factorial.value:randomState.value,runtime:examples.runtime,sources:examples.sources},null,2))
function reset(){weighting.value='question';factor.value='a';organization.value='shared';draws.value=3}
</script>

<template>
  <section class="cc-lab" :data-comparison-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="cc-kicker">{{mode==='factorial'?'01 / 同一表，先说清比较':'02 / 同一种子，状态走到哪里'}}</span><span class="cc-origin">{{mode==='factorial'?'作者构造表 · 已保存的精确计算':'标准库真实取数 · 已保存的记录'}}</span></header>
    <h3 :id="uid+'-title'">{{mode==='factorial'?'四个格子，哪个差值在回答你的问题？':'前面多取一个数，后面会跟着变吗？'}}</h3>
    <template v-if="mode==='factorial'">
      <p>A从两段资料改为四段，B增加逐项标明依据的要求。这里的32个分数由作者构造；切换权重不会产生新的模型结果。</p>
      <div class="cc-controls">
        <label :for="uid+'-weighting'">题表怎样加权<select :id="uid+'-weighting'" v-model="weighting"><option value="question">八道题各占相同权重</option><option value="parent">三份父材料各占相同权重</option></select></label>
        <label :for="uid+'-factor'">观察哪项改动<select :id="uid+'-factor'" v-model="factor"><option value="a">A：资料从两段到四段</option><option value="b">B：增加依据要求</option></select></label>
      </div>
      <div class="cc-grid" aria-label="四种条件的保存均值">
        <div v-for="cell in factorial.cells" :key="cell.key" class="cc-cell"><span>A={{cell.a}} · B={{cell.b}}</span><strong>{{cell.mean}}</strong><small>{{cell.a?'四段资料':'两段资料'}} / {{cell.b?'增加依据要求':'基础要求'}}</small></div>
      </div>
      <div class="cc-conditional"><div v-for="(value,i) in factorial.conditional" :key="i"><span>{{factorial.other.toUpperCase()}}={{i}}时，改变{{factor.toUpperCase()}}</span><strong>{{value}}</strong></div></div>
      <dl class="cc-metrics" aria-live="polite">
        <div><dt>两种背景各占一半的平均作用</dt><dd>{{factorial.average}}</dd></div>
        <div class="cc-main"><dt>差中之差 I</dt><dd>{{factorial.interaction}}</dd></div>
        <div><dt>11相对00的整体增益</dt><dd>{{factorial.joint}}</dd></div>
        <div><dt>从11分别删A、删B的下降相加</dt><dd>{{factorial.drops}}</dd></div>
      </dl>
      <p class="cc-explanation">逐题差中之差只有Q6为1。{{weighting==='question'?'它占总权重1/8，所以I为1/8。':'它属于P3，P3的四题平分总权重1/3，所以I为1/12。'}} 改权重改变了所问的平均，不会让同源题自动独立。</p>
      <div class="cc-scroll" tabindex="0" role="region" aria-label="逐题四格与权重，窄屏可横向滚动">
        <table><caption>保留题目与父材料身份；每个分数都是教学设定</caption><thead><tr><th scope="col">题目</th><th scope="col">父材料</th><th scope="col">权重</th><th scope="col">00</th><th scope="col">10</th><th scope="col">01</th><th scope="col">11</th><th scope="col">逐题 I</th></tr></thead><tbody><tr v-for="row in factorial.rows" :key="row.id" :class="{'cc-highlight':row.interaction!==0}"><th scope="row">{{row.id}}</th><td>{{row.parent}}</td><td>{{row.weight}}</td><td v-for="(value,i) in row.scores" :key="i">{{value}}</td><td>{{row.interaction}}</td></tr></tbody></table>
      </div>
      <p class="cc-note">分数、权重与差值均保留精确分数。没有置信区间、显著性检验或内部机制判断。</p>
    </template>
    <template v-else>
      <p>前段与后段只用来示意两种用途，没有建立模型或做数据增广。切换会显示已运行的四条取数路径，不在浏览器重新生成随机数。</p>
      <div class="cc-controls">
        <label :for="uid+'-organization'">随机状态怎样组织<select :id="uid+'-organization'" v-model="organization"><option value="shared">两个用途共用一个状态</option><option value="separate">每个用途使用自己的状态</option></select></label>
        <label :for="uid+'-draws'">前段取数次数<select :id="uid+'-draws'" v-model="draws"><option :value="2">先取2次</option><option :value="3">先取3次</option></select></label>
      </div>
      <div class="cc-verdict" :class="{'cc-changed':!randomState.same}" aria-live="polite"><span>与同一组织方式“前段取2次”的后段比较</span><strong>{{randomState.same?'后段三数相同':'后段三数改变'}}</strong></div>
      <p class="cc-explanation" v-if="organization==='shared'&&draws===3">种子仍是0，但前段多取了一次，后段进入时的状态已经改变。相同seed数字没有保证后段对应。</p>
      <p class="cc-explanation" v-else-if="organization==='shared'">当前就是“前段取2次”的参考路径。它与自身相同，不能证明前段改变后仍相同；切到3次查看。</p>
      <p class="cc-explanation" v-else>前段实例用种子0，后段实例用种子1。前段多取一次不会推进后段实例的状态；不共享状态不等于统计独立。</p>
      <div class="cc-stream"><h4>先取的数 <span>初始化示意 · 种子0</span></h4><ol><li v-for="(value,i) in randomState.current.initialization_draws" :key="i"><span>第{{i+1}}次</span><code>{{value}}</code></li></ol></div>
      <div class="cc-stream cc-after"><h4>后段三数 <span>{{organization==='shared'?'继续同一状态':'另一个实例 · 种子1'}}</span></h4><ol><li v-for="(value,i) in randomState.current.augmentation_draws" :key="i"><span>第{{i+1}}次</span><code>{{value}}</code></li></ol></div>
      <details class="cc-reference"><summary>对照：前段取2次时的后段三数</summary><ol><li v-for="(value,i) in randomState.reference.augmentation_draws" :key="i"><span>第{{i+1}}次</span><code>{{value}}</code></li></ol></details>
      <p class="cc-note">显示保存记录中的完整小数，不将本例称作训练波动、独立性证明或跨版本一致性保证。</p>
    </template>
    <footer><span>本页查看已有记录，不执行模型</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="cc-record"><summary>查看完整结果与来源身份</summary><pre tabindex="0">{{record}}</pre></details>
  </section>
</template>

<style scoped>
.cc-lab{--cc-ink:#225e94;--cc-warm:#8b4f21;margin:32px 0;padding:26px;min-width:0;border:1px solid var(--vp-c-divider);border-top:3px solid var(--cc-ink);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
.cc-lab header,.cc-lab footer{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}.cc-kicker{font:600 12px/1.6 var(--vp-font-family-mono);color:var(--cc-ink);letter-spacing:.03em}.cc-origin,.cc-lab footer>span{font-size:12px;color:var(--vp-c-text-2)}.cc-lab h3{font-size:23px;line-height:1.5;margin:12px 0 20px}.cc-lab p{font-size:14px;line-height:1.9;margin:16px 0}.cc-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.cc-controls label{font-size:13px;font-weight:600;min-width:0}.cc-lab select{display:block;width:100%;min-height:44px;padding:10px;margin-top:8px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit}.cc-lab button{min-height:44px;padding:9px 14px;font:600 13px/1.4 var(--vp-font-family-base);border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:var(--cc-ink);cursor:pointer}.cc-lab :is(select,button,summary,pre,.cc-scroll):focus-visible{outline:3px solid var(--cc-ink);outline-offset:3px}.cc-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:24px 0}.cc-cell{padding:16px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);min-width:0;display:flex;flex-direction:column;gap:8px}.cc-cell>span{font:600 12px/1.5 var(--vp-font-family-mono);color:var(--vp-c-text-2)}.cc-cell>strong{font:600 28px/1.3 var(--vp-font-family-mono);color:var(--cc-ink)}.cc-cell small{font-size:12px;line-height:1.7;color:var(--vp-c-text-2)}.cc-conditional{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.cc-conditional>div{padding:14px;border-left:2px solid var(--cc-ink);background:var(--vp-c-bg);display:flex;flex-direction:column;gap:8px}.cc-conditional span{font-size:13px}.cc-conditional strong{font:600 23px/1.4 var(--vp-font-family-mono);color:var(--cc-ink)}.cc-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:22px 0}.cc-metrics>div{padding:12px 0;border-bottom:1px solid var(--vp-c-divider)}.cc-metrics dt{font-size:12px;line-height:1.7;color:var(--vp-c-text-2)}.cc-metrics dd{margin:8px 0 0;font:600 22px/1.4 var(--vp-font-family-mono);color:var(--cc-ink)}.cc-metrics .cc-main dd{color:var(--cc-warm)}.cc-explanation{border-left:2px solid var(--cc-warm);padding-left:14px}.cc-scroll{max-width:100%;overflow-x:auto;margin:22px 0}.cc-scroll table{display:table;min-width:570px;width:100%;margin:0;font-size:calc(var(--ev-table-unit) * 12);border-collapse:collapse;white-space:nowrap}.cc-scroll caption{font-size:calc(var(--ev-table-unit) * 12);text-align:left;white-space:normal;color:var(--vp-c-text-2);padding-bottom:10px}.cc-scroll :is(th,td){padding:9px 8px;text-align:center;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);color:var(--vp-c-text-1)}.cc-scroll td{font-family:var(--vp-font-family-mono)}.cc-highlight th{box-shadow:inset 3px 0 var(--cc-warm)}.cc-lab .cc-note{font-size:12px;color:var(--vp-c-text-2)}.cc-verdict{padding:18px;margin:22px 0;background:var(--vp-c-bg);border-left:3px solid var(--cc-ink);display:flex;flex-direction:column;gap:10px}.cc-verdict span{font-size:12px;color:var(--vp-c-text-2)}.cc-verdict strong{font-size:20px;line-height:1.5;color:var(--cc-ink)}.cc-verdict.cc-changed{border-left-color:var(--cc-warm)}.cc-verdict.cc-changed strong{color:var(--cc-warm)}.cc-stream{padding:16px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);margin:18px 0;min-width:0}.cc-stream h4{font-size:14px;margin:0 0 12px;line-height:1.8}.cc-stream h4 span{font-size:12px;color:var(--vp-c-text-2);font-weight:400;margin-left:8px}.cc-stream ol,.cc-reference ol{list-style:none;padding:0;margin:0}.cc-stream li,.cc-reference li{display:flex;align-items:baseline;flex-wrap:wrap;gap:10px;justify-content:space-between;margin:0;padding:9px 0;border-top:1px solid var(--vp-c-divider)}.cc-stream li span,.cc-reference li span{font-size:12px;color:var(--vp-c-text-2)}.cc-lab code{font:13px/1.7 var(--vp-font-family-mono);font-variant-numeric:tabular-nums;padding:0;background:none;color:var(--vp-c-text-1);overflow-wrap:anywhere}.cc-after{border-left:3px solid var(--cc-ink)}.cc-lab footer{margin-top:24px;border-top:1px solid var(--vp-c-divider);padding-top:18px}.cc-record,.cc-reference{margin-top:14px}.cc-lab summary{min-height:44px;font-size:13px;line-height:1.8;padding:10px 0;cursor:pointer}.cc-record pre{padding:16px;max-height:320px;overflow:auto;white-space:pre;background:var(--vp-c-bg);font-size:12px}
.dark .cc-lab{--cc-ink:#9cc9ed;--cc-warm:#f1bf88}
@media(max-width:620px){.cc-lab{padding:18px 14px}.cc-lab h3{font-size:21px}.cc-origin{width:100%}.cc-controls,.cc-metrics{grid-template-columns:1fr}.cc-cell{padding:12px}.cc-cell>strong{font-size:25px}.cc-conditional{grid-template-columns:1fr}.cc-stream{padding:12px}.cc-stream h4 span{display:block;margin-left:0}.cc-stream li,.cc-reference li{gap:6px}.cc-verdict{padding:16px}}
</style>
