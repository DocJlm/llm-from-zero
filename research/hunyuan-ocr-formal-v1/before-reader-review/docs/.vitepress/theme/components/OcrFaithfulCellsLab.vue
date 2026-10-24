<script setup>
import {ref,computed,useId} from 'vue'
import {MUTATIONS,RESPONSES,faithfulCase,cardPixels,cellText} from '../utils/ocr-faithfulness.mjs'
const uid=useId(),mutation=ref('letter'),index=ref(0),response=ref('original')
const result=computed(()=>faithfulCase({mutation:mutation.value,index:index.value,response:response.value})),pixels=computed(()=>cardPixels(result.value.truth))
const description=computed(()=>result.value.rows.map(r=>(r.row+1)+'行'+(r.col+1)+'列：'+cellText(r.truth)).join('；'))
function reset(){mutation.value='letter';index.value=0;response.value='original'}
</script>
<template>
 <section class="branch-lab faithful-card" data-ocr-faithful :aria-labelledby="uid+'-title'">
  <header><span>01 / 照着眼前的字写</span><small>原创像素卡片 · 手写答案规则</small></header>
  <h3 :id="uid+'-title'">字都出现了，答案就对了吗？</h3>
  <p>先改图片，再选一种回答方式。这里不运行OCR模型：答案由下方规则直接生成，用来检查评分究竟看了什么。</p>
  <div class="branch-controls">
   <label :for="uid+'-mutation'">图片发生什么变化<select :id="uid+'-mutation'" v-model="mutation" data-control="mutation"><option v-for="(label,key) in MUTATIONS" :key="key" :value="key">{{label}}</option></select></label>
   <label :for="uid+'-index'">修改哪一格<select :id="uid+'-index'" v-model.number="index" data-control="index" :disabled="mutation==='empty'"><option v-for="i in 6" :key="i" :value="i-1">第{{Math.floor((i-1)/3)+1}}行 · 第{{(i-1)%3+1}}列</option></select></label>
   <label class="response-control" :for="uid+'-response'">示例怎样作答<select :id="uid+'-response'" v-model="response" data-control="response"><option v-for="(label,key) in RESPONSES" :key="key" :value="key">{{label}}</option></select></label>
  </div>
  <figure class="faithful-paper">
   <svg viewBox="0 0 160 48" role="img" :aria-labelledby="uid+'-image-title '+uid+'-image-description'" shape-rendering="crispEdges">
    <title :id="uid+'-image-title'">修改后的两行三列卡片</title><desc :id="uid+'-image-description'">{{description}}</desc>
    <rect width="160" height="48" fill="#fff" />
    <path d="M8 8H152V40H8ZM56 8V40M104 8V40M8 24H152" fill="none" stroke="#808080" stroke-width=".6" />
    <rect v-for="(point,i) in pixels" :key="i" :x="point[0]" :y="point[1]" width="1" height="1" fill="#111" />
    <template v-for="row in result.rows" :key="row.index"><rect v-if="row.truth[0]==='?'" :x="10+row.col*48" :y="11+row.row*16" width="43" height="9" fill="#c0c0c0" /><rect v-if="row.changed" :x="8.8+row.col*48" :y="8.8+row.row*16" width="46.4" height="14.4" fill="none" class="changed-outline" stroke-width=".65" /></template>
   </svg>
   <figcaption>细框标出变化。右邻换位在同一行进行，末列回到首列；灰块表示文字完全不可见。</figcaption>
  </figure>
  <div class="faithful-answer"><span>规则生成的READ正文</span><output data-value="response">{{result.raw||'（空输出）'}}</output></div>
  <div class="branch-metrics" aria-live="polite">
   <div><span>可见格文字有出现</span><strong data-value="presence">{{result.visible?(result.present+' / '+result.visible):'不适用：无可见文字'}}</strong></div>
   <div><span>文字与位置都正确</span><strong data-value="cells">{{result.correct}} / 6 格</strong></div>
   <div><span>整行字符相似度</span><strong data-value="characters">{{(result.characterScore*100).toFixed(2)}}%</strong></div>
  </div>
  <p class="faithful-format" data-value="format">READ分隔格式：<b>{{result.format?'符合六格协议':'不符合六格协议'}}</b>。空格应写 <code>_</code>，遮挡格写 <code>?</code>；空输出不是这两种答案。</p>
  <ol class="faithful-rows" aria-label="逐格核对"><li v-for="row in result.rows" :key="row.index" :data-cell="row.index"><span>{{row.row+1}}行{{row.col+1}}列</span><code>{{cellText(row.truth)}}</code><span aria-hidden="true">→</span><code>{{cellText(row.predicted)}}</code><b :class="{'correct':row.correct}" data-value="cell-match">{{row.correct?'对':'错'}}</b></li></ol>
  <details><summary>三个分母各是什么？</summary><p>“有出现”只查每个可见格的文字是否出现在整行中，不检查位置或重复次数；重复内容可能被一处出现同时命中。逐格正确固定以6格为分母；分隔格式不合格时六格都记错。字符相似度为1减编辑距离除以两行较长长度。</p><p>此处只检查READ正文的字段。完整实验还检查EOS、输出预算和带坐标的CELLS格式；这些示例不是模型准确率。</p></details>
  <div class="branch-actions"><button type="button" @click="reset">回到改字后沿用原答案</button></div>
 </section>
</template>
<style scoped>
.faithful-card{--ink:#8c4d0f;border-top:3px solid var(--ink)}.dark .faithful-card{--ink:#f4bc7a}.faithful-card .response-control{grid-column:1/-1}.faithful-paper{margin:1.2rem 0}.faithful-paper svg{display:block;width:100%;height:auto;border:1px solid var(--vp-c-divider);border-radius:4px}.faithful-paper .changed-outline{stroke:#b85b08}.faithful-paper figcaption{font-size:.78rem;line-height:1.7;color:var(--vp-c-text-2);margin-top:.4rem}.faithful-answer{padding:.9rem;background:var(--vp-c-bg);border-left:3px solid var(--ink)}.faithful-answer>span{font-size:.76rem;color:var(--vp-c-text-2);display:block;margin-bottom:.5rem}.faithful-answer output{font-family:var(--vp-font-family-mono);font-size:.9rem;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-all}.faithful-format{font-size:.85rem}.faithful-format b{color:var(--ink)}.faithful-rows{list-style:none!important;padding:0!important;margin:1rem 0!important}.faithful-rows li{display:grid;grid-template-columns:4rem minmax(0,1fr) 1rem minmax(0,1fr) 1.3rem;gap:.3rem;align-items:center;margin:0!important;padding:.5rem .1rem;border-bottom:1px solid var(--vp-c-divider);font-size:.8rem}.faithful-rows code{font-size:.78rem;overflow-wrap:anywhere;white-space:normal}.faithful-rows b{color:var(--ink)}.faithful-rows b.correct{color:var(--vp-c-text-1)}.faithful-card details{font-size:.82rem;line-height:1.8}.faithful-card button:disabled{opacity:.65;cursor:default}@media(max-width:400px){.faithful-rows li{grid-template-columns:3.3rem minmax(0,1fr) .7rem minmax(0,1fr) 1rem;gap:.2rem;font-size:.7rem}.faithful-rows code{font-size:.68rem}}@media(prefers-reduced-motion:reduce){.faithful-card *{scroll-behavior:auto}}
</style>
