<script setup>
import { computed, ref } from 'vue'
import spec from '../../../../labs/194-card-points/scene.json'
import scores from '../../../../labs/194-card-points/results.json'
import cards from '../../../../labs/194-card-points/cards.png'
import empty from '../../../../labs/194-card-points/empty.png'

const selected = ref('repeated')
const example = computed(() => spec.cases.find(c => c.id === selected.value))
const score = computed(() => scores[selected.value])
const percent = n => (100 * n).toFixed(1) + '%'
const letter = i => ['A', 'B', 'C'][i]
const matches = computed(() => score.value.hits.map(([i,j]) => '点 '+(i+1)+' 命中 '+letter(j)).join('，') || '没有命中')
</script>

<template>
  <section class="point-reader" aria-label="卡片与预测点">
    <label>选择一份答卷
      <select v-model="selected"><option v-for="c in spec.cases" :key="c.id" :value="c.id">{{ c.label }}</option></select>
    </label>
    <figure>
      <div class="card-image">
        <img :src="example.scene === 'cards' ? cards : empty" width="200" height="100"
             :alt="example.scene === 'cards' ? '200×100 像素的桌面，A 在左上，B 在右上，C 在左下' : '200×100 像素的空桌面'">
        <template v-if="example.scene === 'cards'">
          <span v-for="(b,i) in spec.boxes" :key="i" class="card-label" aria-hidden="true"
                :style="{left:100*b[0]/spec.size[0]+'%', top:100*b[1]/spec.size[1]+'%'}">{{ letter(i) }}</span>
        </template>
        <span v-for="([x,y],i) in example.percent" :key="'point'+i" class="point" aria-hidden="true"
              :style="{left:x+'%',top:y+'%'}">{{ i+1 }}</span>
      </div>
      <figcaption>圆心是预测位置，数字是提交顺序。矩形内的字母标记参考对象。</figcaption>
    </figure>
    <div aria-live="polite">
      <p class="coords">预测像素坐标为 {{ score.points.map(([x,y]) => '('+x+', '+y+')').join('、') || '无' }}。{{ matches }}。</p>
      <dl>
        <div><dt>预测点 / 目标</dt><dd>{{ score.points.length }} / {{ score.reference_count }}</dd></div>
        <div><dt>精确率</dt><dd>{{ percent(score.precision) }}</dd></div>
        <div><dt>召回率</dt><dd>{{ percent(score.recall) }}</dd></div>
        <div><dt>F1</dt><dd>{{ percent(score.f1) }}</dd></div>
      </dl>
    </div>
  </section>
</template>

<style scoped>
.point-reader { border: 1px solid var(--vp-c-divider); border-radius: .5rem; padding: 1rem; margin: 1.25rem 0; }
.point-reader label { display: grid; gap: .35rem; font-weight: 600; }
.point-reader select { color: var(--vp-c-text-1); background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .4rem .6rem; width: 100%; min-width: 0; font: inherit; }
.point-reader figure { margin: 1.2rem .4rem .6rem; }
.card-image { position: relative; outline: 1px solid #9c988b; }
.card-image img { display: block; width: 100%; height: auto; margin: 0; }
.card-label { position: absolute; padding: .08em .3em; color: white; font: 650 clamp(.65rem,1.6vw,.95rem)/1.15 system-ui; }
.point { position: absolute; transform: translate(-50%,-50%); width: 1.2rem; height: 1.2rem; border-radius: 50%; background: #fae5aa; border: 2px solid #392b12; color: #221b0c; display: grid; place-items: center; font: bold .75rem/1 system-ui; }
.point-reader figcaption { font-size: .875em; color: var(--vp-c-text-2); margin-top: .55rem; }
.coords { overflow-wrap: anywhere; }
.point-reader dl { display: flex; flex-wrap: wrap; gap: .5rem 1.25rem; margin: .5rem 0 0; }
.point-reader dt { color: var(--vp-c-text-2); font-size: .875em; }
.point-reader dd { margin: 0; font-weight: 650; }
</style>
