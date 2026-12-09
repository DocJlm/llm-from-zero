<script setup>
import { computed, ref } from 'vue'
import cases from '../data/field-evidence.json'

const names = ['原样', '补零', '指数', '末位加一', '往前一位', '略小于四']
const index = ref(0)
const row = computed(() => cases[index.value])
</script>

<template>
  <section class="field-evidence" aria-label="梯度原文与两种读法">
    <div class="choices" role="group" aria-label="只改梯度">
      <button v-for="(name,i) in names" :key="name" type="button"
              :aria-pressed="index === i" @click="index = i">{{ name }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="raw">梯度原文 <samp>{{ row.token }}</samp></div>
      <dl>
        <div>
          <dt>普通解析</dt>
          <dd><samp>{{ row.usual }}</samp>
            <strong>{{ row.passed ? '等于 4' : '不等于 4' }}</strong>
          </dd>
        </div>
        <div :class="{ different: row.passed !== row.equal }">
          <dt>十进制核算</dt>
          <dd><samp>{{ row.exact }}</samp>
            <strong>{{ row.equal ? '等于 4' : '不等于 4' }}</strong>
          </dd>
        </div>
      </dl>
      <p>Lab85 · {{ row.passed ? '自动检查通过，等待人工复核。' : '梯度与卡片不符，内容被拒绝。' }}</p>
    </div>
  </section>
</template>

<style scoped>
.field-evidence {
  margin: 1.4em 0;
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  padding: clamp(10px, 3vw, 20px);
  overflow-wrap: anywhere;
}
.choices, dl { display: grid; gap: 8px; }
.choices { grid-template-columns: repeat(auto-fit, minmax(min(100%, 6em), 1fr)); }
button {
  min-height: 44px;
  padding: .25em;
  border: 1px solid var(--vp-c-divider);
  border-radius: 8px;
  font: inherit;
  line-height: 1.5;
}
button:hover { border-color: var(--vp-c-brand-1); }
button:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
button[aria-pressed=true] { background: var(--vp-c-brand-soft); color: var(--vp-c-brand-1); font-weight: 600; }
.raw { display: flex; flex-wrap: wrap; gap: .2em 1em; margin: 1em 0 .6em; }
dl { grid-template-columns: repeat(auto-fit, minmax(min(100%, 13em), 1fr)); margin: 0; }
dl > div { background: var(--vp-c-bg-soft); border-radius: 8px; padding: .65em; }
dl > .different { background: var(--vp-c-warning-soft); color: var(--vp-c-warning-1); }
samp { font: .95em/1.7 var(--vp-font-family-mono); }
dd { display: grid; margin: .2em 0 0; }
.field-evidence p { margin: .8em 0 0; }
</style>
