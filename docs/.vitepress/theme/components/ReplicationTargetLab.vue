<script setup>
import {computed,ref,useId} from 'vue'
import {sensitivityRecord,traceRecord,displayValue} from '../utils/replication-target.mjs'
import examples from '../data/replication-target-examples.json'
import challenge from '../data/replication-null-direction.json'
const props=defineProps({mode:{type:String,default:'sensitivity'}}),uid=useId()
const mode=computed(()=>props.mode==='trace'?'trace':'sensitivity')
const adapter=ref('zero'),reference=ref('missing'),dtype=ref('float64'),orientation=ref('standard'),merge=ref('yes'),step=ref('eval_once')
const fixture=ref('original')
const activeData=computed(()=>mode.value==='sensitivity' && fixture.value==='challenge'?challenge:examples)
const sensitivity=computed(()=>sensitivityRecord(activeData.value,{zero:adapter.value==='zero',reference:reference.value}))
const passes=computed(()=>activeData.value.fixture.X.map((x,i)=>sensitivity.value.rows.filter(row=>row.input===i+1 && row.passed).length))
const trace=computed(()=>traceRecord(examples,{dtype:dtype.value,fan:orientation.value==='transposed',merge:merge.value==='yes',step:step.value}))
const labels={initial_forward:'初始前向',eval_once:'第一次 eval',eval_twice:'第二次 eval',train_once:'第一次 train',train_twice:'第二次 train'}
const record=computed(()=>JSON.stringify({
  display_mode:mode.value,fixture:activeData.value.fixture,
  result:mode.value==='sensitivity'?sensitivity.value:trace.value,
  runtime:activeData.value.runtime,sources:activeData.value.sources,report_sha256:activeData.value.report_sha256
},null,2))
function reset(){fixture.value='original';adapter.value='zero';reference.value='missing';dtype.value='float64';orientation.value='standard';merge.value='yes';step.value='eval_once'}
</script>

<template>
  <section class="rt-lab" :data-replication-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="rt-kicker">{{mode==='sensitivity'?'01 / 检查能否暴露错误':'02 / 回看模式切换'}}</span><span class="rt-origin">构造输入 · 已保存的CPU结果</span></header>
    <h3 :id="uid+'-title'">{{mode==='sensitivity'?'为什么错误的参考也能“通过”？':'切换模式后，权重到底变了几次？'}}</h3>
    <template v-if="mode==='sensitivity'">
      <p>先选非零 B，再换一组输入。找一找，哪一行即使漏乘缩放也能通过？这里回看固定上游实现的初始前向，采用 float64 和普通存储方向。两份错误参考由本书另算。</p>
      <div class="rt-controls">
        <label class="rt-wide" :for="uid+'-fixture'">采用哪组输入<select :id="uid+'-fixture'" v-model="fixture"><option value="original">原练习的三行输入</option><option value="challenge">抵消与扰动的三行输入</option></select></label>
        <label :for="uid+'-adapter'">采用哪组增量<select :id="uid+'-adapter'" v-model="adapter"><option value="zero">B 为 0</option><option value="nonzero">固定非零 B</option></select></label>
        <label :for="uid+'-reference'">与哪种参考比较<select :id="uid+'-reference'" v-model="reference"><option value="declared">按声明计算 sBA</option><option value="missing">故意漏掉缩放：BA</option><option value="double">故意重复增量：2sBA</option></select></label>
      </div>
      <div class="rt-verdict" :class="{'rt-caution':sensitivity.wrong_reference}" aria-live="polite">
        <span>满足当前比较规则的坐标</span><strong>{{sensitivity.passed_coordinates}} / 6</strong>
        <span>{{sensitivity.comparison.passed?'六个坐标均满足容差':'存在超出容差的坐标'}}</span>
      </div>
      <ol class="rt-inputs" aria-label="每个输入满足容差的坐标数">
        <li v-for="(x,i) in activeData.fixture.X" :key="i"><span>输入 {{i+1}}</span><code>[{{x.join(', ')}}]</code><strong :class="{'rt-out':passes[i]<2}">{{passes[i]}} / 2</strong></li>
      </ol>
      <p class="rt-explanation" v-if="reference==='declared'">这里比较的是声明的目标函数。输出符合规则仍不等于所有输入、训练或性能结论都已检查。</p>
      <p class="rt-explanation" v-else-if="adapter==='zero'">参考故意写错了，但B为0时增量消失，当前输入无法暴露这个错误。不能由这次“通过”证明缩放或增量次数正确。</p>
      <p class="rt-explanation" v-else-if="fixture==='challenge'">第二行的三个数都非零，经过 A 却刚好抵消。第三行只把末项从 2 改到 3，两个输出就都能揭示这份参考的错误。</p>
      <p class="rt-explanation" v-else>第一行是零输入，错误参考也能通过。换到后两行，同一份错误参考就露出了差异。</p>
      <div class="rt-scroll" tabindex="0" role="region" aria-label="六坐标对照，窄屏可横向滚动">
        <table><caption>三个输入、各两个输出；误差和阈值都取自保存记录</caption><thead><tr><th scope="col">坐标</th><th scope="col">实际输出</th><th scope="col">所选参考</th><th scope="col">绝对差</th><th scope="col">允许量</th><th scope="col">满足规则</th></tr></thead><tbody><tr v-for="row in sensitivity.rows" :key="row.input+'-'+row.output"><th scope="row">输入{{row.input}} / 输出{{row.output}}</th><td>{{displayValue(row.actual)}}</td><td>{{displayValue(row.expected)}}</td><td>{{displayValue(row.error)}}</td><td>{{displayValue(row.allowed)}}</td><td>{{row.passed?'是':'否'}}</td></tr></tbody></table>
      </div>
      <p class="rt-number-note">表格只为阅读保留有限位数；非零小误差不会显示成0。完整值可在下方记录中展开。</p>
    </template>
    <template v-else>
      <p>输入与非零A/B保持不变。选择一组已运行条件，再点选五个观察状态。这里的train只切换模式，没有执行优化器更新。</p>
      <div class="rt-controls rt-three">
        <label :for="uid+'-dtype'">数值精度<select :id="uid+'-dtype'" v-model="dtype"><option value="float64">float64</option><option value="float32">float32</option></select></label>
        <label :for="uid+'-merge'">是否允许合并<select :id="uid+'-merge'" v-model="merge"><option value="yes">允许合并</option><option value="no">禁止合并</option></select></label>
        <label :for="uid+'-orientation'">权重存储方向<select :id="uid+'-orientation'" v-model="orientation"><option value="standard">普通：[out,in]</option><option value="transposed">转置：[in,out]</option></select></label>
      </div>
      <ol class="rt-steps" aria-label="已保存的五个观察状态"><li v-for="state in trace.states" :key="state.operation"><button type="button" :aria-pressed="step===state.operation" @click="step=state.operation"><strong>{{labels[state.operation]}}</strong><span>{{state.merged?'已合并':'未合并'}}</span></button></li></ol>
      <div class="rt-current" aria-live="polite">
        <strong>{{labels[trace.step]}}</strong>
        <dl><div><dt>模式</dt><dd>{{trace.current.training?'训练模式（未做更新）':'评估模式'}}</dd></div><div><dt>merged</dt><dd>{{String(trace.current.merged)}}</dd></div><div><dt>存储形状</dt><dd>{{trace.current.stored_weight_shape.join(' × ')}}</dd></div><div><dt>模式方法返回值</dt><dd>{{trace.current.mode_method_return==='not_called'?'此步未调用切换':trace.current.mode_method_return}}</dd></div></dl>
      </div>
      <div class="rt-matrices">
        <div class="rt-matrix-scroll" tabindex="0" role="region" aria-label="权重矩阵，窄屏可横向滚动"><table><caption>按数学方向还原的权重W</caption><tbody><tr v-for="(row,i) in trace.current.logical_weight" :key="i"><td v-for="(value,j) in row" :key="j">{{displayValue(value)}}</td></tr></tbody></table></div>
        <div class="rt-matrix-scroll" tabindex="0" role="region" aria-label="输出矩阵，窄屏可横向滚动"><table><caption>三个输入的实际输出</caption><tbody><tr v-for="(row,i) in trace.current.output" :key="i"><td v-for="(value,j) in row" :key="j">{{displayValue(value)}}</td></tr></tbody></table></div>
      </div>
      <dl class="rt-errors"><div><dt>输出相对舍入参考的最大绝对差</dt><dd>{{displayValue(trace.current.output_comparison.max_abs_error)}}</dd></div><div><dt>权重相对舍入参考的最大绝对差</dt><dd>{{displayValue(trace.current.weight_comparison.max_abs_error)}}</dd></div></dl>
      <p class="rt-explanation">{{merge==='yes'?'eval可合并，重复eval不会再叠加；train会取消合并，重复train不会再减一次。':'禁止合并时，eval仍保留独立增量分支；标记为false并不表示输出错误。'}} 表中取自对应的实际记录，只覆盖本例的条件和输入。</p>
      <p class="rt-number-note">该固定子类的模式方法返回None，所以使用原对象分两行调用。小数显示保留有限位，原值在记录中；模式与数值检查不证明训练质量或速度。</p>
    </template>
    <footer><span>本页只查看记录，不执行上游代码</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="rt-record"><summary>查看完整数值、条件和来源身份</summary><pre tabindex="0">{{record}}</pre></details>
  </section>
</template>

<style scoped>
.rt-wide{grid-column:1/-1}
.rt-lab .rt-inputs{list-style:none;margin:0;padding:0;font-size:13px}
.rt-inputs li{display:grid;grid-template-columns:auto 1fr auto;align-items:baseline;gap:8px;margin:0;padding:9px 0;border-bottom:1px solid var(--vp-c-divider)}
.rt-inputs code{min-width:0;overflow-wrap:anywhere;color:inherit;background:none}
.rt-inputs strong{font:600 14px/1.5 var(--vp-font-family-mono);color:var(--rt-ink)}
.rt-inputs .rt-out{color:var(--rt-warm)}
.rt-lab{--rt-ink:#225e94;--rt-warm:#8b4f21;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--rt-ink);background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);min-width:0;border-radius:4px}
.rt-lab header,.rt-lab footer{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}.rt-kicker{font:600 12px/1.6 var(--vp-font-family-mono);letter-spacing:.04em;color:var(--rt-ink)}.rt-origin,.rt-lab footer>span{font-size:12px;color:var(--vp-c-text-2)}.rt-lab h3{font-size:23px;line-height:1.5;margin:12px 0 20px}.rt-lab p{font-size:14px;line-height:1.9;margin:16px 0}.rt-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.rt-three{grid-template-columns:repeat(3,minmax(0,1fr))}.rt-lab label{display:block;font-size:13px;font-weight:600;min-width:0}.rt-lab select{display:block;width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit}.rt-lab button{min-height:44px;padding:9px 14px;background:var(--vp-c-bg);color:var(--rt-ink);border:1px solid var(--vp-c-divider);border-radius:3px;font:600 13px/1.4 var(--vp-font-family-base);cursor:pointer}.rt-lab :is(select,button,summary,pre,.rt-scroll,.rt-matrix-scroll):focus-visible{outline:3px solid var(--rt-ink);outline-offset:3px}.rt-verdict{margin:22px 0;padding:20px;border-left:3px solid var(--rt-ink);background:var(--vp-c-bg);display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}.rt-verdict>span{font-size:13px}.rt-verdict>strong{font:600 30px/1.3 var(--vp-font-family-mono);color:var(--rt-ink)}.rt-verdict.rt-caution{border-left-color:var(--rt-warm)}.rt-verdict.rt-caution>strong{color:var(--rt-warm)}.rt-explanation{border-left:2px solid var(--rt-warm);padding-left:14px}.rt-scroll{overflow-x:auto;max-width:100%;margin:22px 0}.rt-scroll table{display:table;width:100%;min-width:610px;margin:0;border-collapse:collapse;font-size:calc(var(--ev-table-unit) * 12);white-space:nowrap}.rt-lab table caption{font-size:calc(var(--ev-table-unit) * 12);color:var(--vp-c-text-2);text-align:left;padding-bottom:10px;white-space:normal}.rt-lab table :is(td,th){padding:9px 8px;text-align:center;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);color:var(--vp-c-text-1)}.rt-lab table td{font-family:var(--vp-font-family-mono)}.rt-scroll th{font-weight:600}.rt-lab .rt-number-note{font-size:12px;color:var(--vp-c-text-2)}.rt-steps{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:7px;list-style:none;padding:0;margin:24px 0}.rt-steps li{margin:0;min-width:0}.rt-steps button{width:100%;padding:12px 4px;display:flex;flex-direction:column;gap:8px;align-items:center;color:var(--vp-c-text-1)}.rt-steps button[aria-pressed="true"]{border:2px solid var(--rt-ink);padding:11px 3px}.rt-steps strong{font-size:12px}.rt-steps span{font-size:11px;color:var(--vp-c-text-2)}.rt-current{padding:18px;background:var(--vp-c-bg);border-left:3px solid var(--rt-ink)}.rt-current>strong{font-size:16px;color:var(--rt-ink)}.rt-current dl{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:16px 0 0}.rt-current dt,.rt-errors dt{font-size:12px;color:var(--vp-c-text-2)}.rt-current dd{font-size:13px;margin:5px 0 0}.rt-matrices{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:22px 0;align-items:start;min-width:0}.rt-matrix-scroll{min-width:0;max-width:100%;overflow-x:auto}.rt-matrices table{display:table;width:100%;margin:0;font-size:calc(var(--ev-table-unit) * 12)}.rt-matrices td{padding:8px 5px}.rt-errors{margin:20px 0}.rt-errors>div{padding:10px 0;border-bottom:1px solid var(--vp-c-divider)}.rt-errors dd{margin:6px 0 0;font:600 17px/1.5 var(--vp-font-family-mono);color:var(--rt-ink)}.rt-lab footer{border-top:1px solid var(--vp-c-divider);padding-top:18px;margin-top:24px}.rt-record{margin-top:14px}.rt-record summary{font-size:13px;min-height:44px;line-height:1.8;padding:10px 0;cursor:pointer}.rt-record pre{max-height:320px;overflow:auto;white-space:pre;background:var(--vp-c-bg);padding:16px;font-size:12px}
.dark .rt-lab{--rt-ink:#9cc9ed;--rt-warm:#f1bf88}
@media(max-width:620px){.rt-lab{padding:18px 14px}.rt-lab h3{font-size:21px}.rt-origin{width:100%}.rt-controls,.rt-three,.rt-matrices,.rt-current dl{grid-template-columns:1fr}.rt-verdict{padding:16px;gap:10px}.rt-verdict>span:first-child{flex-basis:100%}.rt-steps{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.rt-steps li:last-child{grid-column:1/-1}.rt-current{padding:16px}.rt-matrices td{font-size:calc(var(--ev-table-unit) * 12)}}
</style>
