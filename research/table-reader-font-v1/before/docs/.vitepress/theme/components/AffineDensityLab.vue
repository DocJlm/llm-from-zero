<script setup>
import {ref,computed,useId} from 'vue'
import {affineDensity,AFFINE_SCALES} from '../utils/reference-voice.mjs'
const uid=useId(),mu=ref(0),sigma=ref(1),scale=ref(.5),shift=ref(0),omit=ref(false)
const result=computed(()=>affineDensity({mu:mu.value,sigma:sigma.value,scale:scale.value,shift:shift.value,omit:omit.value}))
const f=x=>(Math.abs(x)<.0000005?0:x).toFixed(6)
const px=x=>70+(x-result.value.lo)/(result.value.hi-result.value.lo)*424
const py=y=>194-y/result.value.peak*144
const line=key=>result.value.points.map((p,i)=>`${i?'L':'M'}${px(p.x).toFixed(2)},${py(p[key]).toFixed(2)}`).join(' ')
const ticks=computed(()=>Array.from({length:5},(_,i)=>result.value.lo+(result.value.hi-result.value.lo)*i/4))
const reset=()=>{mu.value=0;sigma.value=1;scale.value=.5;shift.value=0;omit.value=false}
</script>
<template>
 <section class="branch-lab affine-density" data-affine-density :aria-labelledby="uid+'-title'">
  <header><span>概率质量不能随拉伸改变</span><small>原创一维算例 · u = az + b</small></header>
  <h3 :id="uid+'-title'">把区间缩成一半，密度该变多高？</h3>
  <div class="branch-controls">
   <label :for="uid+'-mu'">原均值 μ：{{mu}}<input :id="uid+'-mu'" v-model.number="mu" data-control="mu" type="range" min="-1" max="1" step="1"></label>
   <label :for="uid+'-sigma'">原标准差 σ<select :id="uid+'-sigma'" v-model.number="sigma" data-control="sigma"><option v-for="s in [.5,1,2]" :key="s" :value="s">{{s}}</option></select></label>
   <label :for="uid+'-scale'">缩放 a（负值会翻转）<select :id="uid+'-scale'" v-model.number="scale" data-control="scale"><option v-for="s in AFFINE_SCALES" :key="s" :value="s">{{s}}</option></select></label>
   <label :for="uid+'-shift'">平移 b：{{shift}}<input :id="uid+'-shift'" v-model.number="shift" data-control="shift" type="range" min="-1" max="1" step="1"></label>
  </div>
  <label class="density-toggle" :for="uid+'-omit'"><input :id="uid+'-omit'" v-model="omit" data-control="omit" type="checkbox">漏掉雅可比：不除以 |a|</label>
  <div class="density-legend"><span><i :class="['density-solid',{omitted:omit}]"></i>{{omit?'漏项后的曲线':'正确变换密度'}}</span><span><i class="density-dashed"></i>标准正态参考</span></div>
  <svg class="density-plot" viewBox="0 0 520 240" role="img" :aria-labelledby="uid+'-plot-title '+uid+'-plot-desc'"><title :id="uid+'-plot-title'">变换后密度与标准正态，共用坐标</title><desc :id="uid+'-plot-desc'">横轴为u，纵轴为密度。当前曲线全区间积分为{{f(result.mass)}}，均值{{f(result.mean)}}，标准差{{f(result.std)}}。</desc><line x1="70" y1="194" x2="494" y2="194" class="density-axis"/><line x1="70" y1="50" x2="70" y2="194" class="density-axis"/><text x="12" y="25">密度</text><text x="500" y="213">u</text><g v-for="(t,i) in ticks" :key="t"><line :x1="px(t)" y1="194" :x2="px(t)" y2="200" class="density-axis"/><text :x="px(t)" y="225" :text-anchor="i===0?'start':i===4?'end':'middle'">{{t.toFixed(1)}}</text></g><text x="64" y="197" text-anchor="end">0</text><text x="64" y="54" text-anchor="end">{{result.peak.toFixed(2)}}</text><path :d="line('reference')" class="density-reference"/><path :d="line('transformed')" :class="['density-current',{omitted:omit}]"/></svg>
  <div class="branch-metrics" aria-live="polite"><div><span>变换后均值</span><strong data-value="mean">{{f(result.mean)}}</strong></div><div><span>变换后标准差</span><strong data-value="std">{{f(result.std)}}</strong></div><div><span>当前曲线总质量</span><strong data-value="mass">{{f(result.mass)}}</strong></div></div>
  <dl class="density-results"><div><dt>正确密度的KL</dt><dd data-value="kl">{{f(result.kl)}}</dd></div><div :class="{omitted:omit}"><dt>{{omit?'漏项后的平均对数差':'当前算式的平均对数差'}}</dt><dd data-value="average">{{f(result.average)}}</dd></div><div><dt>正确密度在 z = μ 处的单样本对数差</dt><dd data-value="point">{{f(result.point)}}</dd></div></dl>
  <p class="branch-condition" aria-live="polite">{{omit?(result.validDensity?'此时 |a| = 1，雅可比大小也是1，漏项恰好没有数值影响；换一个缩放再检查。':'漏项后曲线不再归一化，当前平均值不能称为KL。'):'正确密度的总质量为1；KL取期望，单个样本的对数差仍可能为负。'}}</p>
  <p class="branch-note">两条线共用坐标。图只显示有限范围，总质量与KL用全分布解析式计算；独立积分结果可在正文下载。这里没有训练模型，也不复现未公开的Flow-VAE网络。</p>
  <button type="button" @click="reset">恢复密度算例</button>
 </section>
</template>
<style scoped>
.density-toggle{display:flex;gap:.5rem;align-items:flex-start;font-size:.85rem;line-height:1.6}.density-toggle input{flex:none;margin-top:.3em}.density-legend{display:flex;flex-wrap:wrap;gap:.6rem 1rem;font-size:.75rem;margin-top:1rem}.density-legend span{display:flex;align-items:center;gap:.4rem}.density-legend i{display:inline-block;width:20px;height:0;border-top:3px solid var(--vp-c-brand-1)}.density-legend .density-dashed{border-top:2px dashed var(--vp-c-text-2)}.density-legend .omitted{border-top-color:var(--vp-c-warning-1)}.density-plot{display:block;width:100%;height:auto;margin:.4rem 0 .8rem;background:var(--vp-c-bg);border-radius:7px;overflow:visible}.density-plot text{fill:var(--vp-c-text-2);font-size:16px}.density-axis{stroke:var(--vp-c-divider);stroke-width:1}.density-reference{fill:none;stroke:var(--vp-c-text-2);stroke-width:2;stroke-dasharray:6 4}.density-current{fill:none;stroke:var(--vp-c-brand-1);stroke-width:3}.density-current.omitted{stroke:var(--vp-c-warning-1)}.density-results{margin:1rem 0;display:grid;gap:.45rem}.density-results>div{display:flex;justify-content:space-between;gap:.6rem;border-bottom:1px solid var(--vp-c-divider);padding:.45rem 0;align-items:baseline}.density-results dt{font-size:.8rem;line-height:1.5}.density-results dd{margin:0;font-variant-numeric:tabular-nums;font-size:.95rem;font-weight:600;flex:none}.density-results .omitted dd{color:var(--vp-c-warning-1)}.affine-density .branch-metrics strong{font-size:1.05rem}@media(max-width:420px){.density-results>div{display:block}.density-results dd{margin-top:.2rem}.density-plot text{font-size:24px}.density-legend{font-size:.72rem}}
</style>
