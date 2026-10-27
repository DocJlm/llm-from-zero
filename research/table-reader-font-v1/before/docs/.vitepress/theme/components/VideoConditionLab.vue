<script setup>
import { computed, ref, useId, watch } from 'vue'
import { withBase } from 'vitepress'
import { VIDEO_MODES, conditionState } from '../utils/video-conditions.mjs'
const props = defineProps({ initialMode: { type: String, default: 'concat' } })
const uid = useId(), mode = ref(props.initialMode), frame = ref(0), step = ref(0), q = ref(8), shift = ref(1)
watch(q, () => { step.value = 0 })
const s = computed(() => conditionState({ mode: mode.value, frame: frame.value, step: step.value, q: q.value, shift: shift.value }))
const show = n => n === null ? '—' : Number(n.toFixed(6)).toString()
function reset() { mode.value = props.initialMode; frame.value = 0; step.value = 0; q.value = 8; shift.value = 1 }
</script>
<template>
 <section class="branch-lab video-condition" data-video-condition :aria-labelledby="uid+'-title'">
  <header><span>01 / 两把时间尺</span><small>Lab152条件示意 · 不运行模型</small></header>
  <h3 :id="uid+'-title'">改一遍数字，不是多拍一帧</h3>
  <p>先选视频里的一个画面，再选求解过程的一个边界。去噪每走一步，会一起更新未来12帧；第0帧最终由程序复制。</p>
  <div class="branch-controls">
   <label :for="uid+'-mode'">首图怎样进入模型<select :id="uid+'-mode'" v-model="mode" data-control="mode"><option v-for="(label,key) in VIDEO_MODES" :key="key" :value="key">{{key}} · {{label}}</option></select></label>
   <label :for="uid+'-q'">整个视频的去噪次数 Q<select :id="uid+'-q'" v-model.number="q" data-control="q"><option v-for="n in [5,8,16]" :key="n" :value="n">{{n}} 次</option></select></label>
   <label :for="uid+'-shift'">求解点的分配<select :id="uid+'-shift'" v-model.number="shift" data-control="shift"><option :value="1">均匀：shift 1（Lab实际设置）</option><option :value="7">shift 7（论文网格示例）</option><option :value="17">shift 17（论文网格示例）</option></select></label>
   <label :for="uid+'-step'">已走过 {{step}} / {{q}} 次更新<input :id="uid+'-step'" v-model.number="step" data-control="step" type="range" min="0" :max="q" step="1"></label>
  </div>
  <div class="video-axes">
   <div class="frame-axis"><b>视频时间 f：0 → 12</b><div class="frame-buttons" role="group" aria-label="选择视频帧"><button v-for="n in 13" :key="n" :aria-pressed="frame===n-1" :data-frame="n-1" @click="frame=n-1">{{n-1}}</button></div>
    <figure><img class="no-viewer" :src="withBase(`/labs/152-turning-boat/rule-frames/${frame}.png`)" :alt="`先左移4步再上移8步：规则参照第${frame}帧，非模型生成`" width="128" height="128"><figcaption>规则参照 · {{s.frameTime.toFixed(1)}} 秒<br>先左移4步，再上移8步。<br>切换去噪边界不改变参照图。</figcaption></figure>
   </div>
   <div class="solve-axis"><b>去噪时间 t：1 → 0</b><ol aria-label="Q加1个积分边界"><li v-for="(t,i) in s.times" :key="i" :class="{current:i===step}" :aria-current="i===step?'step':undefined"><span>{{i===q?'终点':`边界 ${i}`}}</span><code>{{show(t)}}</code></li></ol></div>
  </div>
  <div class="branch-metrics" aria-live="polite"><div><span>输出画面数</span><strong data-value="frames">13</strong></div><div><span>模型求值次数 / 总次数</span><strong data-value="calls">{{s.calls}} / {{q}}</strong></div><div><span>当前 t → 下一边界</span><strong data-value="times">{{show(s.t)}} → {{show(s.next)}}</strong></div></div>
  <p class="branch-condition" data-value="phase" aria-live="polite">{{s.terminal?'已到终点：不在t=0额外求值。下面保留的是终态输入规则示意。':'下一次求值读取整个13帧数组，Euler更新只作用于未来12帧。'}} 此例每步只调用一次网络，没有额外CFG双分支。</p>
  <dl class="condition-slots" aria-live="polite"><div><dt>选中第{{frame}}帧：视频3通道</dt><dd data-value="video">{{s.video}}</dd></div><div><dt>额外图像3通道</dt><dd data-value="image">{{s.image}}</dd></div><div><dt>条件mask 1通道</dt><dd data-value="mask">{{s.mask}}</dd></div><div><dt>该帧的模型时间信息</dt><dd data-value="model-time">{{show(s.modelTime)}}</dd></div></dl>
  <p class="branch-note">所有组共用7通道入口与74256参数。时间信息另行提供；它不是第8个图像通道。这里按原创像素模型解释条件，混元视频还包含VAE等模块。shift 7/17只改变此处的网格示意，不代表Lab已经运行这两种设置。</p>
  <div class="branch-actions"><button @click="reset">恢复这页的起点</button></div>
 </section>
</template>
<style scoped>
.video-condition{--ink:#236879;border-top:3px solid var(--ink)}.dark .video-condition{--ink:#8ed1dc}.video-axes{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:1rem;margin:1.2rem 0}.video-axes>div{min-width:0}.video-axes b{font-size:.88rem}.frame-buttons{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:.25rem;margin:.6rem 0}.frame-buttons button{padding:.45rem .1rem}.frame-axis figure{margin:.8rem 0;display:flex;align-items:center;gap:.8rem}.frame-axis img{width:112px;height:112px;image-rendering:pixelated;flex:none;border:1px solid var(--ink)}.frame-axis figcaption{font-size:.78rem;line-height:1.8;color:var(--vp-c-text-2)}.solve-axis ol{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.25rem;list-style:none!important;margin:.6rem 0!important;padding:0!important}.solve-axis li{margin:0!important;padding:.35rem .15rem;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);text-align:center;min-width:0}.solve-axis li.current{outline:2px solid var(--ink);outline-offset:-2px}.solve-axis li span,.solve-axis code{display:block;font-size:.7rem;overflow-wrap:anywhere}.condition-slots{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.5rem;margin:1rem 0}.condition-slots>div{padding:.65rem;background:var(--vp-c-bg);border-left:2px solid var(--ink);min-width:0}.condition-slots dt{font-size:.78rem;color:var(--vp-c-text-2)}.condition-slots dd{margin:.3rem 0 0;font-size:.9rem;font-weight:600;overflow-wrap:anywhere}@media(max-width:600px){.video-axes{grid-template-columns:1fr}.condition-slots{grid-template-columns:1fr}.solve-axis ol{grid-template-columns:repeat(4,minmax(0,1fr))}}
</style>
