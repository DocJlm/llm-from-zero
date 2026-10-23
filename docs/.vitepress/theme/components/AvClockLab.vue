<script setup>
import {computed,ref,useId,watch} from 'vue'
import {AV_CANVASES,videoBudget,dualSchedule} from '../utils/av-layout.mjs'
const uid=useId(),frames=ref(240),canvas=ref(1),points=ref(20),step=ref(9)
watch(points,()=>{step.value=Math.min(step.value,points.value-1)})
const validInput=computed(()=>Number.isInteger(frames.value)&&frames.value>=1&&frames.value<=400)
const budget=computed(()=>validInput.value?videoBudget({frames:frames.value,canvas:canvas.value}):null)
const schedule=computed(()=>dualSchedule(points.value,Math.min(step.value,points.value-1)))
const number=n=>new Intl.NumberFormat('zh-CN',{maximumFractionDigits:3}).format(n)
const reset=()=>{frames.value=240;canvas.value=1;points.value=20;step.value=9}
</script>
<template>
  <section class="branch-lab av-clock" data-av-clock :aria-labelledby="uid+'-title'">
    <header><span>两套时间，分别核算</span><small>固定实现 · 24fps</small></header>
    <h3 :id="uid+'-title'">十秒的画面，不是十秒的去噪</h3>
    <div class="branch-controls">
      <label :for="uid+'-frames'">请求帧数（1–400整数）<input :id="uid+'-frames'" v-model.number="frames" data-control="frames" type="number" min="1" max="400" step="1" :aria-invalid="!validInput"></label>
      <label :for="uid+'-canvas'">画布：高×宽<select :id="uid+'-canvas'" v-model.number="canvas" data-control="canvas"><option v-for="(c,i) in AV_CANVASES" :key="i" :value="i">{{c[0]}}×{{c[1]}}</option></select></label>
    </div>
    <div class="branch-actions" role="group" aria-label="帧数边界算例"><button v-for="n in [96,240,346]" :key="n" type="button" @click="frames=n">请求{{n}}帧</button></div>
    <p v-if="!budget" class="branch-condition" role="status">请输入1到400之间的整数帧数。</p>
    <template v-else>
      <div class="branch-metrics" aria-live="polite"><div><span>对齐帧数 → 潜在帧</span><strong data-value="frames">{{budget.aligned}} → {{budget.latent}}</strong></div><div><span>实际播放时长</span><strong data-value="seconds">{{number(budget.seconds)}}秒</strong></div><div><span>所选端口是否接受</span><strong data-value="valid">{{budget.valid?'接受':'拒绝'}}</strong></div></div>
      <p class="branch-note">帧数向上对齐17n+5，再按对齐后时长检查5–15秒。这个限制属于所选Diffusers端口，与模型卡通用的4–15秒分开。拒绝项下面只显示算术，不代表可运行请求。</p>
      <div class="av-budget"><span>100条件行 + {{number(budget.videoRows)}}视频行 + {{budget.audioRows}}音频行</span><strong data-value="rows">{{number(budget.rows)}}行</strong><span>一份BF16、5376维状态；未计权重与其他张量</span><strong data-value="bytes">{{number(budget.stateBytes)}}字节</strong></div>
    </template>
    <div class="branch-controls">
      <label :for="uid+'-points'">去噪网格点数<select :id="uid+'-points'" v-model.number="points" data-control="points"><option v-for="n in [5,10,20]" :key="n" :value="n">{{n}}点（包含终点）</option></select></label>
      <label :for="uid+'-step'">当前网格位置：{{step}} / {{points-1}}<input :id="uid+'-step'" v-model.number="step" data-control="step" type="range" min="0" :max="points-1" step="1"></label>
    </div>
    <div class="av-lanes" aria-live="polite">
      <div v-for="lane in [{name:'视频',sigma:schedule.videoSigma,t:schedule.videoT,kind:'video'},{name:'音频',sigma:schedule.audioSigma,t:schedule.audioT,kind:'audio'}]" :key="lane.kind">
        <b>{{lane.name}}</b><div class="av-bar" aria-hidden="true"><span :style="{width:(100*lane.sigma)+'%'}"></span></div><span :data-value="lane.kind+'-sigma'">σ={{lane.sigma.toFixed(4)}} · t={{lane.t.toFixed(4)}}</span>
      </div>
    </div>
    <p class="branch-condition" aria-live="polite"><strong data-value="calls">{{schedule.calls}}次主干调用</strong>；<span data-value="terminal">{{schedule.terminal?'当前是终点，不再调用主干。':'一次主干同时预测视频与音频速度。'}}</span></p>
    <p class="branch-note">色条长表示噪声比例σ高，t=1−σ。视频shift12，音频shift3；相同网格序号可以对应不同进度。视觉参考行t={{schedule.visualConditionT.toFixed(3)}}，音频参考行t=1，条件内容保持固定。这里只演示调度与张量算术，不运行生成模型。</p>
    <button type="button" @click="reset">恢复双时钟算例</button>
  </section>
</template>
<style scoped>
.av-clock input[type=number]{width:100%;min-width:0;font:inherit;padding:.55rem;background:var(--vp-c-bg);color:var(--vp-c-text-1);border:1px solid var(--vp-c-divider);border-radius:7px}.av-budget{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:.55rem;padding:.8rem;background:var(--vp-c-bg);font-size:.8rem}.av-budget strong{text-align:right;font-variant-numeric:tabular-nums}.av-lanes{display:grid;gap:.75rem;margin:1rem 0}.av-lanes>div{display:grid;grid-template-columns:2.5rem minmax(0,1fr);gap:.3rem .7rem;align-items:center}.av-lanes>div>span{grid-column:2;font-size:.8rem;font-variant-numeric:tabular-nums}.av-bar{height:.6rem;background:var(--vp-c-divider);border-radius:4px;overflow:hidden}.av-bar span{display:block;height:100%;background:var(--vp-c-brand-1)}.av-lanes>div:nth-child(2) .av-bar span{background:#aa6a24}@media(max-width:600px){.av-budget{grid-template-columns:1fr}.av-budget strong{text-align:left;padding-bottom:.4rem}}
</style>
