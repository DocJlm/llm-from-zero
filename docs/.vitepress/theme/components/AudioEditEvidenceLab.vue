<script setup>
import { computed, onMounted, onBeforeUnmount, ref, useId, watch } from 'vue'
import { withBase } from 'vitepress'
import { caseId, metricRows, stepPath, formatClock } from '../utils/audio-evidence.mjs'
const uid = useId(), task = ref(3), variant = ref('copy'), data = ref(null), curve = ref(null), loading = ref(true), curveLoading = ref(false), error = ref('')
const sourcePlayer = ref(null), outputPlayer = ref(null)
let alive = false, indexRequest = null, curveRequest = null, ticket = 0
const selected = computed(() => data.value?.cases.find(c => c.id === caseId(task.value, variant.value)) ?? null)
const instruction = computed(() => data.value?.tasks.find(t => t.id === task.value))
const metrics = computed(() => selected.value ? metricRows(selected.value) : [])
const verdict = value => value === null ? '不适用' : value ? '通过' : '未通过'
function stopAudio() { sourcePlayer.value?.pause(); outputPlayer.value?.pause() }
async function loadIndex() {
 loading.value = true; error.value = ''; data.value = null; indexRequest?.abort(); indexRequest = new AbortController()
 try { const r = await fetch(withBase('/labs/153-beat-preservation/interactive/index.json'), { signal: indexRequest.signal }); if (!r.ok) throw Error('index'); const value = await r.json(); if (value.version !== 'bp-public-evidence-v1' || value.cases.length !== 72) throw Error('schema'); if (alive) data.value = value }
 catch (e) { if (alive && e.name !== 'AbortError') error.value = '互动资料暂时没有载入。可以重试，也可以继续阅读正文。' }
 finally { if (alive) loading.value = false }
}
watch(() => selected.value?.id, async id => {
 stopAudio(); const current = ++ticket; curveRequest?.abort(); curve.value = null
 if (!id) return
 curveLoading.value = true; error.value = ''; curveRequest = new AbortController()
 try { const r = await fetch(withBase(selected.value.curve), { signal: curveRequest.signal }); if (!r.ok) throw Error('curve'); const value = await r.json(); if (value.id !== id || value.observed.length !== 4 || value.target.length !== 4) throw Error('curve identity'); for (let c = 0; c < 4; c++) { stepPath(value.observed[c], c); stepPath(value.target[c], c) } if (alive && current === ticket) curve.value = value }
 catch (e) { if (alive && current === ticket && e.name !== 'AbortError') error.value = '这条声音的曲线暂时没有载入，请重试。' }
 finally { if (alive && current === ticket) curveLoading.value = false }
})
onMounted(() => { alive = true; loadIndex() })
onBeforeUnmount(() => { alive = false; ticket++; indexRequest?.abort(); curveRequest?.abort(); stopAudio() })
function reset() { task.value = 3; variant.value = 'copy' }
</script>
<template>
 <section class="branch-lab audio-evidence" data-audio-evidence :aria-labelledby="uid+'-title'">
  <header><span>02 / 改动与保留分开看</span><small>读取已保存的WAV · 不运行模型</small></header>
  <h3 :id="uid+'-title'">只把第二声减半，其余也要留下</h3>
  <p>同一段原声有三次短音和持续背景。换一条指令，再挑一个输出：声音能播放，或某一项通过，都不等于整条要求完成。</p>
  <p v-if="loading" role="status">正在载入这组声音的测量结果……</p>
  <div v-if="error" class="evidence-error" role="alert"><p>{{error}}</p><button @click="loadIndex">重新载入</button></div>
  <template v-if="data && selected">
   <div class="branch-controls"><label :for="uid+'-task'">希望改变什么<select :id="uid+'-task'" v-model.number="task" data-control="task"><option v-for="t in data.tasks" :key="t.id" :value="t.id">{{t.label}}</option></select></label><label :for="uid+'-variant'">拿哪条输出来检查<select :id="uid+'-variant'" v-model="variant" data-control="variant"><option v-for="v in data.variants" :key="v.id" :value="v.id">{{v.label}}</option></select></label></div>
   <p class="branch-condition" data-value="instruction">{{instruction.instruction}}</p>
   <p class="example-kind" data-value="kind">{{selected.kind==='rule'?'规则构造：用来理解评分条件，不是模型学习成绩。':'实际模型输出：来自第6步检查点；本页没有重新生成声音。'}}</p>
   <div class="evidence-audio"><div><b>{{task===0?'原声：规则参照':'原声：编辑输入'}}</b><audio ref="sourcePlayer" controls preload="metadata" :src="withBase(data.sourceAudio)" :aria-label="task===0?'原声规则参照，非生成模型输入':'编辑前的原声'"></audio></div><div><b>当前输出：{{selected.label}}</b><audio :key="selected.id" ref="outputPlayer" controls preload="metadata" :src="withBase(selected.wav)" :aria-label="'当前输出：'+selected.label" data-output-audio></audio></div></div>
   <p v-if="task===0" class="branch-note">此处原声也是生成任务的规则答案，只用于读者对照。真实G模型的输入目录不含这段声音，不能把它作为生成条件。</p>
   <div class="branch-metrics evidence-verdicts" aria-live="polite"><div><span>指定窗口是否达到目标</span><strong data-value="change">{{verdict(selected.target_window_pass)}}</strong></div><div><span>编辑时是否保住其他部分</span><strong data-value="preserve">{{verdict(selected.result.preservation_applicable?selected.result.conditions.preservation:null)}}</strong></div><div><span>所有适用条件同时通过</span><strong data-value="strict" :class="{passed:selected.result.strict}">{{selected.result.strict?'严格成功':'未严格成功'}}</strong></div></div>
   <p class="branch-note">前两项帮助定位问题，完整判定还要看下面各项。生成任务没有“保留输入原声”这一项；去背景任务的背景目标为0。</p>
   <div class="curve-legend"><span><i class="expected-line"></i>规则目标</span><span><i class="measured-line"></i>从输出WAV读回的幅度</span></div>
   <p v-if="curveLoading" role="status">正在载入当前输出曲线……</p>
   <div v-if="curve" class="evidence-curves" :data-curve-id="curve.id">
    <figure v-for="(frequency,c) in data.frequencies" :key="c"><figcaption><b>{{frequency}} Hz{{c===3?'背景':'短音轨'}}</b><span>幅度系数 · {{c===3?'0至0.1':'0至0.25'}}</span></figcaption><svg viewBox="0 0 600 90" role="img" :aria-label="`${frequency}Hz频段的目标与实际输出幅度，横轴0至4秒`"><line v-for="n in 5" :key="n" :x1="(n-1)*150" y1="0" :x2="(n-1)*150" y2="90" class="curve-grid"/><path :d="stepPath(curve.observed[c],c)" class="measured"/><path :d="stepPath(curve.target[c],c)" class="expected"/></svg><div class="curve-ticks" aria-hidden="true"><span v-for="n in 5" :key="n">{{n-1}}秒</span></div></figure>
   </div>
   <dl class="evidence-results"><div v-for="metric in metrics" :key="metric.key"><dt>{{metric.label}}<small>{{metric.explanation}}</small></dt><dd :data-metric="metric.key" :class="{passed:metric.passed===true}">{{verdict(metric.passed)}}</dd></div></dl>
   <details class="evidence-numbers"><summary>展开这条WAV的数值</summary><ul><li>文件协议：{{selected.result.protocol?'通过':'未通过'}}；4秒、8000Hz、单声道PCM16。</li><li>背景轨均方根误差：{{formatClock(selected.result.background_RMSE,6)}}。</li><li>完整波形均方根误差：{{formatClock(selected.result.waveform_RMSE,6)}}。</li><li v-if="selected.target_window_error!==null">指定窗口误差：{{formatClock(selected.target_window_error,6)}}；阈值{{selected.target_window_limit}}。</li><li v-if="selected.result.preservation_applicable">非目标控制误差：{{formatClock(selected.result.preservation_control_RMSE,6)}}；窗外波形{{selected.result.outside_time_applicable?'误差：'+formatClock(selected.result.outside_time_wave_RMSE,6):'不适用（整段去背景）'}}。</li></ul></details>
   <p class="branch-note">这些是固定的程序短音与有限模型输出。两组第6步模型合计64条主要请求，文件协议64/64，严格成功0/64；不能从规则答案或单条样例推断模型已经学会。幅度减半也不等于主观响度减半。</p>
   <div class="branch-actions"><button @click="variant='correct'">改看规则答案</button><button @click="reset">恢复这页的起点</button></div>
  </template>
 </section>
</template>
<style scoped>
.audio-evidence{--ink:#236879;--actual:#a24b2e;border-top:3px solid var(--actual)}.dark .audio-evidence{--ink:#8ed1dc;--actual:#f1b18e}.example-kind{border-left:3px solid var(--actual);padding-left:.7rem;font-size:.83rem;color:var(--vp-c-text-2)}.evidence-audio{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem;margin:1rem 0}.evidence-audio>div{min-width:0}.evidence-audio b{display:block;font-size:.84rem;margin-bottom:.45rem;overflow-wrap:anywhere}.evidence-audio audio{display:block;width:100%;max-width:100%;min-width:0;height:42px}.evidence-verdicts .passed,.evidence-results .passed{color:var(--ink)}.curve-legend{display:flex;gap:.7rem 1.2rem;flex-wrap:wrap;font-size:.78rem;margin:1.2rem 0 .7rem}.curve-legend span{display:inline-flex;align-items:center;gap:.4rem}.curve-legend i{display:inline-block;width:1.4rem;height:0;border-top:3px solid}.expected-line{color:var(--ink)}.measured-line{color:var(--actual)}.evidence-curves{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.8rem}.evidence-curves figure{margin:0;min-width:0;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:7px;padding:.65rem}.evidence-curves figcaption{display:flex;justify-content:space-between;flex-wrap:wrap;gap:.4rem;font-size:.77rem;line-height:1.7;margin-bottom:.4rem}.evidence-curves figcaption span{color:var(--vp-c-text-2)}.evidence-curves svg{display:block;width:100%;overflow:visible}.curve-grid{stroke:var(--vp-c-divider);stroke-width:1;stroke-dasharray:4 5}.measured{stroke:var(--actual);stroke-width:1.8;fill:none;opacity:.8;vector-effect:non-scaling-stroke}.expected{stroke:var(--ink);stroke-width:2.4;fill:none;vector-effect:non-scaling-stroke}.curve-ticks{display:flex;justify-content:space-between;font-size:.68rem;color:var(--vp-c-text-2)}.evidence-results{margin:1.3rem 0}.evidence-results>div{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:1rem;padding:.7rem 0;border-bottom:1px solid var(--vp-c-divider);align-items:center}.evidence-results dt{font-size:.9rem;font-weight:600}.evidence-results dt small{display:block;font-size:.76rem;line-height:1.7;font-weight:400;color:var(--vp-c-text-2);margin-top:.2rem}.evidence-results dd{margin:0;font-size:.85rem;font-weight:700}.evidence-numbers{font-size:.83rem}.evidence-numbers summary{cursor:pointer;line-height:1.7}.evidence-numbers li{overflow-wrap:anywhere}.evidence-error{border:1px solid var(--actual);padding:.8rem;border-radius:6px}@media(max-width:650px){.evidence-audio,.evidence-curves{grid-template-columns:1fr}.evidence-results>div{gap:.55rem}.evidence-results dd{font-size:.8rem}.curve-legend{font-size:.76rem}}
</style>
