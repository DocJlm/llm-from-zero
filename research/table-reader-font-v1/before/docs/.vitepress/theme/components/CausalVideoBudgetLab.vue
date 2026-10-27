<script setup>
import { computed, ref, useId } from 'vue'
import { causalVideoBudget, pipelineCost } from '../utils/seed-video.mjs'
const uid = useId(), frames = ref(121), shape = ref('720x1280'), bytes = ref(2)
const ditSpeed = ref(4), vaeSpeed = ref(2), fixed = ref(20)
const budget = computed(() => { const [h, w] = shape.value.split('x').map(Number); return causalVideoBudget(frames.value, h, w, bytes.value) })
const cost = computed(() => pipelineCost(100, 20, fixed.value, ditSpeed.value, vaeSpeed.value))
const count = n => n.toLocaleString('en-US')
function reset() { frames.value = 121; shape.value = '720x1280'; bytes.value = 2; ditSpeed.value = 4; vaeSpeed.value = 2; fixed.value = 20 }
</script>
<template>
  <section class="seed-video-lab" data-causal-video :aria-labelledby="uid + '-title'">
    <header>01 / 首帧与预算 <span>按公开形状计算 · 耗时为原创示例</span></header>
    <h3 :id="uid + '-title'">把第一帧算进去</h3>
    <p>第一帧单独保留，后面的帧每四帧压成一个时间位置。选择的高、宽均可被16整除，不替模型猜测其他尺寸的填充规则。</p>
    <div class="sv-controls">
      <label :for="uid+'-frames'">输入帧数<select :id="uid+'-frames'" v-model.number="frames" data-video-frames><option v-for="n in [1,5,13,49,121,241]" :key="n" :value="n">{{n}} 帧</option></select></label>
      <label :for="uid+'-shape'">画面高 × 宽<select :id="uid+'-shape'" v-model="shape" data-video-shape><option value="256x256">256 × 256</option><option value="720x1280">720 × 1280</option><option value="1024x1024">1024 × 1024</option></select></label>
      <label :for="uid+'-bytes'">每个标量的存储<select :id="uid+'-bytes'" v-model.number="bytes" data-video-bytes><option :value="2">2 字节</option><option :value="4">4 字节</option></select></label>
    </div>
    <div class="sv-ledger" role="status" aria-live="polite">
      <div><span>潜时间位置</span><strong data-video-latent-frames>{{budget.latentFrames}}</strong></div>
      <div><span>潜空间位置总数</span><strong data-video-tokens>{{count(budget.tokens)}}</strong></div>
      <div><span>潜变量数组</span><strong data-video-mib>{{budget.latentMiB.toFixed(2)}} MiB</strong></div>
    </div>
    <div class="sv-verdict"><strong data-video-ratio>标量数量约缩小 {{budget.inverseRatio.toFixed(2)}} 倍</strong><p>这里每个潜空间位置有48个通道。比较的是RGB数组与潜数组的标量数；潜数组内存不包含模型权重、激活或采样缓存，也不代表压缩视频文件大小。</p></div>
    <p class="sv-note" data-video-formula>潜帧数 = ({{frames}} − 1) ÷ 4 + 1 = {{budget.latentFrames}}。单图时比例是1/16；长视频才逐渐接近1/64。</p>
    <h4>各段提速后，还剩多少工作</h4>
    <p>设生成主干原来花100份时间，解码花20份，其他工作由下面的滑块决定。时间份数是教学输入。</p>
    <div class="sv-controls">
      <label :for="uid+'-dit'">生成主干加速<select :id="uid+'-dit'" v-model.number="ditSpeed" data-video-dit><option v-for="n in [1,2,4,8]" :key="n" :value="n">{{n}} 倍</option></select></label>
      <label :for="uid+'-vae'">解码器加速<select :id="uid+'-vae'" v-model.number="vaeSpeed" data-video-vae><option v-for="n in [1,2,4]" :key="n" :value="n">{{n}} 倍</option></select></label>
      <label :for="uid+'-fixed'">其他工作：{{fixed}} 份<input :id="uid+'-fixed'" v-model.number="fixed" type="range" min="0" max="100" step="5" data-video-fixed /></label>
    </div>
    <div class="sv-cost" v-for="(parts,i) in [[100,20,fixed],cost.parts]" :key="i">
      <div class="sv-cost-label"><span>{{i ? '优化后' : '优化前'}}</span><b :data-video-cost="i">{{parts.reduce((a,b)=>a+b,0).toFixed(1)}} 份</b></div>
      <div class="sv-track" aria-hidden="true"><span v-for="(n,j) in parts" :key="j" :class="'sv-part-'+j" :style="{width:100*n/cost.before+'%'}"></span></div>
    </div>
    <p class="sv-note">条形顺序：生成主干、解码、其他工作。</p>
    <div class="sv-verdict" role="status" aria-live="polite"><strong data-video-speed>整条流程加速 {{cost.speedup.toFixed(2)}} 倍</strong><p>各段耗时相加后再求比值。{{ditSpeed}} × {{vaeSpeed}} = {{ditSpeed*vaeSpeed}} 不是这条流程的加速倍数。</p></div>
    <button type="button" @click="reset" data-video-budget-reset>恢复初始例子</button>
  </section>
</template>
<style scoped src="./seed-video-lab.css"></style>
