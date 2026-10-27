<script setup>
import {computed,ref,useId} from 'vue'
import {imageTokenBudget} from '../utils/minimax01.mjs'
const uid=useId(),width=ref(672),height=ref(336)
const valid=computed(()=>[width.value,height.value].every(v=>Number.isInteger(v)&&v>=14&&v<=4096))
const result=computed(()=>valid.value?imageTokenBudget(width.value,height.value):null)
const box=computed(()=>{if(!result.value)return null;const r=result.value,s=Math.min(230/r.cols,150/r.rows);return {w:r.cols*s,h:r.rows*s,s}})
function choose(w,h){width.value=w;height.value=h}
</script>
<template>
  <section class="branch-lab image-budget" data-minimax-image :aria-labelledby="uid+'-title'">
    <header><span>视觉位置工作台</span><small>固定MiniMax‑VL‑01的28种网格</small></header>
    <h3 :id="uid+'-title'">横过来，为什么词元数变了？</h3>
    <div class="branch-controls"><label :for="uid+'-width'">原图宽度（像素）<input :id="uid+'-width'" v-model.number="width" data-control="width" type="number" min="14" max="4096" step="1" :aria-invalid="!valid" :aria-describedby="!valid?uid+'-error':undefined"></label><label :for="uid+'-height'">原图高度（像素）<input :id="uid+'-height'" v-model.number="height" data-control="height" type="number" min="14" max="4096" step="1" :aria-invalid="!valid" :aria-describedby="!valid?uid+'-error':undefined"></label></div>
    <div class="branch-actions" role="group" aria-label="选择图像尺寸"><button type="button" @click="choose(336,336)">336×336</button><button type="button" @click="choose(672,336)">672×336 横图</button><button type="button" @click="choose(336,672)">336×672 竖图</button><button type="button" @click="choose(1008,2016)">1008×2016 长图</button><button type="button" @click="choose(height,width)">交换宽高</button></div>
    <p v-if="!valid" :id="uid+'-error'" class="branch-condition" role="alert">请输入14到4096之间的整数宽高，填完整后再计算。</p>
    <template v-else>
      <figure class="grid-figure"><svg viewBox="0 0 440 210" role="img" :aria-labelledby="uid+'-svgtitle'"><title :id="uid+'-svgtitle'">缩略图576位置，加上{{result.keptRows}}行{{result.keptCols}}列局部特征及{{result.newlines}}个行尾位置</title>
        <rect x="12" y="65" width="78" height="78" rx="5" fill="var(--vp-c-brand-soft)" stroke="var(--vp-c-brand-1)"/><text x="51" y="97" text-anchor="middle">缩略图</text><text x="51" y="121" text-anchor="middle">24×24</text><text x="113" y="110" text-anchor="middle" font-size="24">＋</text>
        <g :transform="`translate(150,${35+(150-box.h)/2})`"><rect :width="box.w" :height="box.h" fill="var(--vp-c-bg)" stroke="var(--vp-c-divider)"/>
          <rect :x="(result.cols-result.keptCols)*box.s/2" :y="(result.rows-result.keptRows)*box.s/2" :width="result.keptCols*box.s" :height="result.keptRows*box.s" fill="var(--vp-c-brand-soft)"/>
          <line v-for="n in result.tileCols-1" :key="'x'+n" :x1="n*24*box.s" :x2="n*24*box.s" y1="0" :y2="box.h" stroke="var(--vp-c-divider)"/><line v-for="n in result.tileRows-1" :key="'y'+n" x1="0" :x2="box.w" :y1="n*24*box.s" :y2="n*24*box.s" stroke="var(--vp-c-divider)"/>
          <rect :x="(result.cols+result.keptCols)*box.s/2+3" :y="(result.rows-result.keptRows)*box.s/2" width="5" :height="result.keptRows*box.s" fill="var(--vp-c-brand-1)"/>
        </g><text x="265" y="204" text-anchor="middle">局部网格 · 右侧色条表示逐行换行</text>
      </svg><figcaption>蓝色是保留的特征区域，浅色边距会裁去。方格线表示336像素图块边界，不是每一个14像素patch。</figcaption></figure>
      <p>选择网格 <b data-value="grid">{{result.gridWidth}}×{{result.gridHeight}}</b>，共有 <b data-value="tiles">{{result.tiles}}</b> 个编码器输入（包含1张缩略图）。局部保留 <b data-value="shape">{{result.keptRows}}×{{result.keptCols}}</b> 行列。</p>
      <div class="branch-metrics" aria-live="polite"><div><span>缩略图</span><strong data-value="thumbnail">{{result.thumbnail}}</strong></div><div><span>局部特征＋行尾</span><strong><b data-value="local">{{result.local}}</b>＋<b data-value="newlines">{{result.newlines}}</b></strong></div><div><span>视觉位置合计</span><strong data-value="tokens">{{result.tokens}}</strong></div></div>
      <p class="branch-condition">576＋{{result.keptRows}}×({{result.keptCols}}＋1)＝{{result.tokens}}。交换宽高时，面积可能不变，行尾向量数会变化。</p>
      <p class="branch-note">这里算的是固定配置的特征形状，不上传图片、不执行视觉模型；不包含文本提示、回答或批量padding的位置。维度投影改变每个向量的宽度，不改变上述向量数量。</p>
    </template>
  </section>
</template>
<style scoped>
.image-budget input[type=number]{font:inherit;padding:.5rem;border:1px solid var(--vp-c-divider);border-radius:7px;background:var(--vp-c-bg);color:var(--vp-c-text-1);width:100%;min-width:0}.grid-figure{margin:1rem 0}.grid-figure svg{width:100%;height:auto;display:block;overflow:visible;color:var(--vp-c-text-1)}.grid-figure text{fill:currentColor;font-size:14px}.grid-figure figcaption{font-size:.78rem;line-height:1.6;color:var(--vp-c-text-2)}
</style>
