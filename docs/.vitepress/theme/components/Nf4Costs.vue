<script setup>
import { ref, computed } from 'vue'
import { nf4Budget } from '../utils/nf4-costs.mjs'
import data from '../data/nf4-costs.json'

const count = ref(128)
const split = ref(false)
const bill = computed(() => nf4Budget(count.value, split.value))
const saving = computed(() => bill.value.saved)
</script>

<template>
  <section class="nf4-costs" aria-label="两种尺度保存方式占多少字节">
    <label>权重总数
      <select v-model.number="count">
        <option v-for="row in data.records" :key="row.n" :value="row.n">{{ row.n }}</option>
      </select>
    </label>
    <div class="mode" role="group" aria-label="矩阵数量">
      <button type="button" :aria-pressed="!split" @click="split = false">一张矩阵</button>
      <button type="button" :aria-pressed="split" @click="split = true">分成两张</button>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <strong class="verdict">双量化{{ saving > 0 ? '节省' : '多用' }} {{ Math.abs(saving) }} 字节</strong>
      <div class="groups">
        <div v-for="(m,i) in bill.perMatrix" :key="i">
          <b>第 {{ i + 1 }} 张 · {{ m.size }} 个权重</b>
          <div>一级 {{ m.first }} 组，二级 {{ m.second }} 组</div>
          <div>权重编号占 {{ m.codes }} 字节</div>
        </div>
      </div>
      <div class="line">
        <b>普通 NF4</b>
        <span class="plain">{{ bill.codes }} + {{ bill.first * 4 }} = {{ bill.plain }} 字节</span>
        <small>权重编号 + 一级尺度</small>
      </div>
      <div class="line">
        <b>NF4 加双量化</b>
        <span class="double">{{ bill.codes }} + {{ bill.first }} + {{ 4 * bill.second }} + {{ bill.offset }} = {{ bill.double }} 字节</span>
        <small>权重编号 + 尺度编号 + 二级尺度 + 偏移量</small>
      </div>
    </div>
    <div class="note">每张矩阵单独分组。只比较这几项的字节数，未计共享码本与运行时开销。</div>
  </section>
</template>

<style scoped>
.nf4-costs {
  margin: 1.3em 0; padding: clamp(12px,3vw,22px);
  border: 1px solid var(--vp-c-divider); border-radius: 14px;
  background: var(--vp-c-bg-soft); line-height: 1.6;
}
label, .mode { display: flex; gap: .5em; align-items: center; flex-wrap: wrap; }
select, button {
  flex: 1 0 auto; font: inherit; min-height: 44px;
  border: 1px solid var(--vp-c-divider);
  background: var(--vp-c-bg); color: var(--vp-c-text-1);
  border-radius: .45em; padding: .3em .55em;
}
select { appearance: auto; }
.mode { margin: .6em 0 1em; }
button[aria-pressed=true] { background: var(--vp-c-brand-1); color: var(--vp-c-bg); }
button:focus-visible,select:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.verdict { font-size: 1.12em; color: var(--vp-c-brand-1); }
.groups { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,13em),1fr)); gap: .5em; margin: .6em 0; }
.groups > div { padding: .65em; background: var(--vp-c-bg); border-radius: .5em; }
.line { display: grid; margin: .75em 0; font-variant-numeric: tabular-nums; }
.line span { text-wrap: balance; }
small,.note { font-size: .9em; color: var(--vp-c-text-2); }
.note { padding-top: .5em; border-top: 1px solid var(--vp-c-divider); }
</style>
