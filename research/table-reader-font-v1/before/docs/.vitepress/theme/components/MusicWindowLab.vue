<script setup>
import {ref,computed,useId,watch} from 'vue'
import {musicWindows} from '../utils/music-hierarchy.mjs'
const uid=useId(),frames=ref(300),steps=ref(30),cfg=ref(true),crop=ref(true),chosen=ref(0)
const valid=computed(()=>Number.isInteger(frames.value)&&frames.value>=1&&frames.value<=9000)
const result=computed(()=>valid.value?musicWindows({frames:frames.value,steps:steps.value,cfg:cfg.value,crop:crop.value}):null)
watch(frames,()=>{chosen.value=0})
const chunk=computed(()=>result.value?.chunks[Math.min(chosen.value,result.value.chunks.length-1)])
const band=range=>({left:(100*range[0]/chunk.value.latent)+'%',width:(100*(range[1]-range[0])/chunk.value.latent)+'%'})
const reset=()=>{frames.value=300;steps.value=30;cfg.value=true;crop.value=true;chosen.value=0}
const num=n=>new Intl.NumberFormat('zh-CN',{maximumFractionDigits:0}).format(n)
</script>
<template>
 <section class="branch-lab music-window" data-music-window :aria-labelledby="uid+'-title'">
  <header><span>把重叠部分算清楚</span><small>固定端口 · 44.1kHz</small></header>
  <h3 :id="uid+'-title'">多出一帧，为什么又多开一个窗口？</h3>
  <div class="branch-controls">
   <label :for="uid+'-frames'">离散帧数（1–9000整数）<input :id="uid+'-frames'" v-model.number="frames" data-control="frames" type="number" min="1" max="9000" step="1" :aria-invalid="!valid"></label>
   <label :for="uid+'-steps'">每窗Flow更新数<select :id="uid+'-steps'" v-model.number="steps" data-control="steps"><option v-for="n in [10,20,30]" :key="n" :value="n">{{n}}步</option></select></label>
   <label class="branch-check" :for="uid+'-cfg'"><input :id="uid+'-cfg'" v-model="cfg" data-control="cfg" type="checkbox">使用默认双分支CFG（系数1.7）</label>
   <label class="branch-check" :for="uid+'-crop'"><input :id="uid+'-crop'" v-model="crop" data-control="crop" type="checkbox">按86/258规则裁掉重叠波形</label>
  </div>
  <div class="branch-actions" role="group" aria-label="窗口边界算例"><button v-for="n in [200,201,300,301,7500]" :key="n" type="button" @click="frames=n">{{n}}帧</button></div>
  <p v-if="!result" class="branch-condition" role="status">请输入1到9000之间的整数帧数。</p>
  <template v-else>
   <div class="branch-metrics" aria-live="polite"><div><span>窗口数量</span><strong data-value="chunks">{{result.chunks.length}}</strong></div><div><span>Flow主干调用</span><strong data-value="calls">{{num(result.calls)}}</strong></div><div><span>裁掉的潜在位置</span><strong data-value="dropped">{{num(result.droppedLatents)}}</strong></div></div>
   <label class="music-window-select" :for="uid+'-chosen'">查看某个窗口<select :id="uid+'-chosen'" v-model.number="chosen" data-control="chosen"><option v-for="c in result.chunks" :key="c.index" :value="c.index">窗口{{c.index+1}} · 离散帧[{{c.start}}, {{c.end}})</option></select></label>
   <div class="music-window-detail" aria-live="polite">
    <p>这个窗口有 <b data-value="latent">{{chunk.latent}}</b> 个潜在位置，下面两条带共用0至{{chunk.latent}}的坐标。</p>
    <div><strong>传给下一窗</strong><span data-value="carry">{{chunk.carryUsed?`[${chunk.carryRange[0]}, ${chunk.carryRange[1]})`:'最后一窗，无需传递'}}</span><div class="music-band"><i v-if="chunk.carryUsed" :style="band(chunk.carryRange)"></i></div></div>
    <div><strong>最终保留波形的范围</strong><span data-value="keep">[{{chunk.keepRange[0]}}, {{chunk.keepRange[1]}}) · {{chunk.kept}}位置</span><div class="music-band kept"><i :style="band(chunk.keepRange)"></i></div></div>
   </div>
   <p class="branch-condition" aria-live="polite"><span data-value="samples">{{num(result.samples)}}个采样/声道</span>，按44.1kHz计算 <strong data-value="seconds">{{result.seconds.toFixed(6)}}秒</strong>；离散帧的名义时长为{{result.nominalSeconds.toFixed(3)}}秒。</p>
   <p class="branch-note">{{crop?'每对相邻窗的左右裁切合计344个潜在位置；传递172个位置是另一个步骤。':result.chunks.length===1?'这里只有一窗，没有重叠，取消裁切不改变长度。':'未裁切：相邻窗的重叠波形会被保留两遍。这是错误拼接的长度示意，不是增加了有效音乐内容。'}} 区间采用左闭右开。最后窗口可以较短；逐窗取整会累积微小时长差。图中只核代码几何与调用数，不估计真实音质或耗时。</p>
  </template>
  <button type="button" @click="reset">恢复分窗算例</button>
 </section>
</template>
<style scoped>
.music-window input[type=number],.music-window-select select{width:100%;min-width:0;font:inherit;background:var(--vp-c-bg);color:var(--vp-c-text-1);border:1px solid var(--vp-c-divider);border-radius:7px;padding:.55rem}.music-window-select{display:flex;flex-direction:column;gap:.4rem;margin:.8rem 0;font-size:.85rem}.music-window-detail{padding:.8rem;background:var(--vp-c-bg);border-radius:8px}.music-window-detail p{font-size:.8rem;margin:0 0 .8rem!important}.music-window-detail>div{margin:.9rem 0}.music-window-detail strong,.music-window-detail span{display:block;font-size:.8rem}.music-window-detail span{font-variant-numeric:tabular-nums;color:var(--vp-c-text-2);margin:.3rem 0}.music-band{height:.8rem;background:var(--vp-c-divider);position:relative;border-radius:3px;overflow:hidden}.music-band i{position:absolute;top:0;bottom:0;background:var(--vp-c-brand-1)}.music-band.kept i{background:#aa6a24}.music-window [data-value=samples]{font-variant-numeric:tabular-nums}.music-window .branch-condition{font-size:.9rem}
</style>
