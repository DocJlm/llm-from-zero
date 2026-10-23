<script setup>
import {ref,computed,useId} from 'vue'
import {SHAPES,LENGTHS,headGeometry} from '../utils/mode-boundaries.mjs'
import {bytesLabel} from '../utils/expert-cache.mjs'
const uid=useId(),preset=ref('d05'),tokens=ref(262144),batch=ref(1),bytes=ref(2)
const result=computed(()=>headGeometry({preset:preset.value,tokens:tokens.value,batch:batch.value,bytes:bytes.value}))
const reset=()=>{preset.value='d05';tokens.value=262144;batch.value=1;bytes.value=2}
</script>
<template>
 <section class="branch-lab head-geometry" data-head-geometry :aria-labelledby="uid+'-title'">
  <header><span>01 / 从配置走到形状</span><small>算式 · 不分配张量</small></header>
  <h3 :id="uid+'-title'">头维一定等于隐藏宽度除以头数吗？</h3>
  <div class="branch-controls">
   <label :for="uid+'-shape'">模型形状<select :id="uid+'-shape'" v-model="preset" data-control="preset"><option v-for="(p,key) in SHAPES" :key="key" :value="key">{{p.name}}</option></select></label>
   <label :for="uid+'-tokens'">历史词元数<select :id="uid+'-tokens'" v-model.number="tokens" data-control="tokens"><option v-for="n in LENGTHS" :key="n" :value="n">{{n.toLocaleString()}}</option></select></label>
   <label :for="uid+'-batch'">同时处理的序列<select :id="uid+'-batch'" v-model.number="batch" data-control="batch"><option :value="1">1 条</option><option :value="2">2 条</option></select></label>
   <label :for="uid+'-bytes'">每个数的存储<select :id="uid+'-bytes'" v-model.number="bytes" data-control="bytes"><option :value="2">BF16：2 字节</option><option :value="4">FP32：4 字节</option></select></label>
  </div>
  <ol class="head-flow" aria-label="查询投影的形状变化"><li><small>输入隐藏宽度</small><b>{{result.h}}</b></li><li><small>Q 投影输出</small><b data-value="qWidth">{{result.qWidth}}</b></li><li><small>分成 {{result.q}} 个头</small><b>每头 {{result.d}} 维</b></li><li><small>输出投影返回</small><b>{{result.h}}</b></li></ol>
  <div class="head-comparison" aria-live="polite">
   <div><span>采用配置明示的头维 {{result.d}}</span><strong data-value="cacheBytes" :data-number="result.cacheBytes">{{bytesLabel(result.cacheBytes)}}</strong><small>{{result.layers}} 层 × {{result.kv}} KV头 × {{result.d}} 维 × K与V × 长度 × 批量 × 字节</small></div>
   <div><span>如果误用 H / Q = {{result.naiveD}}</span><strong data-value="naiveBytes" :data-number="result.naiveBytes">{{bytesLabel(result.naiveBytes)}}</strong><small>{{result.ratio===1?'这组形状碰巧相等，不能推广给其他尺寸。':'这个较小的结果漏算了显式投影宽度。'}}</small></div>
  </div>
  <p class="branch-note">这里只算逐层 KV，不含权重、激活和临时空间。256K 是统一外推条件，不能证明所选加载器已支持该长度；Lab146 默认只支持256位置。各发布版本的长度字段与实际位置规则另行核对。</p>
  <div class="branch-actions"><button type="button" @click="reset">回到 0.5B 的 24GiB 算例</button></div>
 </section>
</template>
<style scoped>
.head-geometry{--head-ink:#1c5b62;border-top:3px solid var(--head-ink)}.dark .head-geometry{--head-ink:#9cd5d7}.head-flow{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.6rem;list-style:none!important;padding:0!important;margin:1rem 0!important}.head-flow li{margin:0!important;padding:.6rem;background:var(--vp-c-bg);border-bottom:2px solid var(--head-ink);min-width:0}.head-flow small,.head-flow b{display:block;overflow-wrap:anywhere}.head-flow small{font-size:.75rem;color:var(--vp-c-text-2)}.head-flow b{font-size:1rem;color:var(--head-ink)}.head-comparison{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.8rem}.head-comparison>div{border:1px solid var(--vp-c-divider);padding:.8rem;min-width:0}.head-comparison>div:first-child{border-left:4px solid var(--head-ink);background:var(--vp-c-bg)}.head-comparison span,.head-comparison small{display:block;font-size:.78rem;line-height:1.8;overflow-wrap:anywhere}.head-comparison strong{display:block;font-size:1.45rem;color:var(--head-ink);line-height:1.8;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.head-comparison small{color:var(--vp-c-text-2)}@media(max-width:480px){.head-comparison{grid-template-columns:1fr}}
</style>
