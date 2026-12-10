<script setup>
import { computed, ref } from 'vue'
import record from '../../../../research/reading/smolvlm-cards-20261210.json'

const pictures = import.meta.glob('../../../../labs/195-smolvlm-views/images/*.png', { eager:true, import:'default' })
const cases = ['三张卡，左下有一张', '只留左上卡', '三张卡，左下移到右下', '空桌面']
const selected = ref(0)
const rows = computed(() => record.rows.filter(r => r.case === selected.value))
const source = (suffix='') => pictures['../../../../labs/195-smolvlm-views/images/case-'+selected.value+suffix+'.png']
const names = { global:['全景'], tiles:['左块','右块','全景'] }
</script>

<template>
  <section class="smol-views" aria-label="卡片计数的真实模型回答">
    <label>选择原图
      <select v-model.number="selected"><option v-for="(label,i) in cases" :key="i" :value="i">{{ label }}</option></select>
    </label>
    <figure class="original"><img :src="source()" width="200" height="100" :alt="cases[selected]">
      <figcaption>原图 200 × 100 · 实际 {{ rows[0].reference }} 张</figcaption>
    </figure>
    <div class="settings" aria-live="polite">
      <section v-for="row in rows" :key="row.mode" :aria-label="row.mode === 'global' ? '只给全景' : '局部与全景'">
        <h4>{{ row.mode === 'global' ? '只给全景' : '左块、右块和全景' }}</h4>
        <div class="views">
          <figure v-for="(label,j) in names[row.mode]" :key="label">
            <img :src="source('-'+row.mode+'-'+j)" width="512" height="512" :alt="cases[selected]+'的处理结果：'+label">
            <figcaption>{{ label }}</figcaption>
          </figure>
        </div>
        <dl>
          <div><dt>视觉位置 / 输入总长</dt><dd>{{ row.image_tokens }} / {{ row.input_length }}</dd></div>
          <div><dt>模型回答</dt><dd>{{ row.answer }} · {{ row.exact ? '命中' : '未命中' }}</dd></div>
        </dl>
        <details><summary>查看生成的编号</summary><code>{{ row.new_tokens.join('，') }}</code></details>
      </section>
    </div>
  </section>
</template>

<style scoped>
.smol-views { border: 1px solid var(--vp-c-divider); border-radius: .5rem; padding: 1rem; margin: 1rem 0; }
.smol-views label { display: grid; gap: .4rem; font-weight: 600; }
.smol-views select { width: 100%; min-width: 0; font: inherit; color: var(--vp-c-text-1); background: var(--vp-c-bg); padding: .3rem .5rem; border: 1px solid var(--vp-c-divider); border-radius: .3rem; }
.smol-views figure { margin: 0; }
.smol-views img { height: auto; margin: 0 auto; border: 1px solid var(--vp-c-divider); }
.smol-views figcaption { font-size: .85em; text-align: center; color: var(--vp-c-text-2); }
.smol-views .original { margin: 1rem auto; }
.settings { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit,minmax(min(100%,15rem),1fr)); }
.settings section { min-width: 0; border-top: 1px solid var(--vp-c-divider); }
.smol-views h4 { font-size: 1em; margin: .65rem 0; }
.views { display: flex; gap: .3rem; align-items: start; }
.views figure { flex: 1; max-width: 7rem; min-width: 0; }
.views img { width: 100%; }
.smol-views dl { margin: .65rem 0; }
.smol-views dl div { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 .75rem; }
.smol-views dt { color: var(--vp-c-text-2); }
.smol-views dd { margin: 0; font-weight: 600; }
.smol-views summary { cursor: pointer; }
</style>
