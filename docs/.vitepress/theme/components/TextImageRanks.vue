<script setup>
import { ref,computed } from 'vue'
import { withBase } from 'vitepress'
import data from '../../../../research/first-edition-review/part16-vision-record/alignment.json'
import { depths,rankColumns } from '../utils/text-image-ranks.mjs'
const model=ref('clip')
const depth=ref(1)
const choice=ref(0)
const results=computed(()=>rankColumns(data,model.value,depth.value))
const row=computed(()=>results.value.rows[choice.value])
const title=image=>data.captions.find(c=>c.id==='text_'+image.concept).zh+' · '+(image.view==='center'?'居中':'靠左')
</script>

<template>
  <section class="study reverse-retrieval" aria-label="按一句文字查找两张正确图片">
    <strong>把分数表按列排，看看文字能找回哪两张图。</strong>
    <div class="tools">
      <label>模型<select v-model="model"><option value="clip">CLIP</option><option value="siglip">SigLIP</option></select></label>
      <label>描述<select v-model.number="choice"><option v-for="(caption,j) in data.captions" :value="j" :key="caption.id">{{ caption.zh }}</option></select></label>
    </div>
    <div class="tools depths" role="group" aria-label="选择取回图片数">
      <button type="button" v-for="k in depths" :key="k" :aria-pressed="depth===k" @click="depth=k">前 {{ k }} 张</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="kv"><b lang="en">{{ data.captions[choice].en }}</b><span class="found">找回 {{ row.found }} / {{ row.total }} 张</span></div>
      <ol class="ranked" :class="{single:depth===1}">
        <li v-for="(item,i) in row.top" :key="item.id">
          <div class="kv"><b>第 {{ i+1 }} 名</b><span :class="{match:item.positive}">{{ item.positive?'匹配':'不匹配' }}</span></div>
          <img :src="withBase('/labs/vision-input-previews/original/'+item.id+'.png')" :alt="title(item)">
          <div class="caption">{{ title(item) }}</div>
          <div class="quiet">分数 {{ item.score.toFixed(3) }}</div>
        </li>
      </ol>
      <div class="result">
        <strong>全部六句在同一深度的结果</strong>
        <div class="kv">找到过正确图片的句子<b class="hits">{{ results.hits }} / {{ results.rows.length }}</b></div>
        <div class="kv">找回的正确图文配对<b class="covered">{{ results.covered }} / {{ results.total }}</b></div>
      </div>
    </div>
    <p class="quiet">这里展示原图。按保存的原始分数排序，分数只在同一模型、同一句话内比较。每句都有居中、靠左两张正确图。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
.tools { margin:.65em 0; }
.tools label { flex:auto; }
select,.depths button { flex:auto; min-height:44px; }
.depths button[aria-pressed=true] { background:#1757ad; color:white; }
.ranked { padding:0; margin:.5em 0; display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.6em; list-style:none; }
.ranked li { padding:.5em; border:1px solid var(--vp-c-divider); border-radius:.45em; margin:0; min-width:0; }
.ranked.single li { grid-column:1/-1; }
.ranked img { width:100%; height:8.5em; object-fit:contain; margin:.45em auto; background:#fff; border:1px solid var(--vp-c-divider); }
.match,.result b { color:var(--mark); font-weight:600; }
.caption,.ranked .quiet { text-align:center; }
.result .kv { margin-top:.4em; }
@container (max-width:26em) {
  .ranked { grid-template-columns:minmax(0,1fr); }
  .ranked img { height:6em; }
  .depths { gap:.28em; }
  .depths button { padding-inline:.1em; }
}
</style>
