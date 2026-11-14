<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import data from '../../../../research/first-edition-review/part16-vision-record/alignment.json'

const model = ref('siglip')
const selected = ref(2)
const current = computed(() => data.images[selected.value])
const scores = computed(() => data.models[model.value])
const rows = computed(() => data.captions.map((caption,i) => ({
  ...caption, logit:scores.value.scores[selected.value][i],
  probability:scores.value.probabilities[selected.value][i]
})).sort((a,b)=>b.logit-a.logit || a.id.localeCompare(b.id,'en')))
const imageName = item => data.captions.find(c=>c.id==='text_'+item.concept).zh + (item.view==='center'?' · 方形居中':' · 横幅靠左')
const path = kind => withBase('/labs/vision-input-previews/'+kind+'/'+current.value.id+'.png')
</script>

<template>
  <section class="vision-pairs" aria-label="对照实测图文分数">
    <div class="choices">
      <label>模型
        <select v-model="model"><option value="clip">CLIP</option><option value="siglip">SigLIP</option></select>
      </label>
      <label>原创图
        <select v-model.number="selected"><option v-for="(item,i) in data.images" :value="i" :key="item.id">{{ imageName(item) }}</option></select>
      </label>
    </div>
    <div class="views">
      <figure><img :src="path('original')" :alt="'原图，'+imageName(current)" /><figcaption>原图 · {{ current.width }} × {{ current.height }}</figcaption></figure>
      <figure><img :src="path(model)" :alt="model+' 输入像素的反归一化预览'" /><figcaption>送入图像塔的像素 · 224 × 224</figcaption></figure>
    </div>
    <table>
      <thead><tr><th>候选句</th><th>原始分数</th><th>{{ model==='clip'?'行 softmax':'逐对 sigmoid' }}</th></tr></thead>
      <tbody><tr v-for="row in rows" :key="row.id"><td lang="en">{{ row.en }}</td><td>{{ row.logit.toFixed(3) }}</td><td>{{ row.probability.toFixed(4) }}</td></tr></tbody>
    </table>
  </section>
</template>

<style scoped>
.vision-pairs { border: 1px solid var(--vp-c-divider); border-radius: .6rem; padding: 1rem; margin: 1.2rem 0; }
.choices,.views { display: flex; gap: 1rem; flex-wrap: wrap; }
.choices label { display: grid; gap: .2rem; font-weight: 600; }
select { color: var(--vp-c-text-1); background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .3rem; }
.views { margin-top: 1rem; }
figure { margin: 0; flex: 1 1 7rem; min-width: 0; }
figure img { width: 100%; height: clamp(5rem,18vw,10rem); object-fit: contain; background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); }
figcaption { font-size: .8rem; line-height: 1.35; padding-top: .3rem; }
.vision-pairs table { margin-bottom: 0; font-variant-numeric: tabular-nums; }
.vision-pairs th,.vision-pairs td { padding: .25rem .45rem; font-size: .87rem; }
</style>
