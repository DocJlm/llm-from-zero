<script setup>
import { computed, ref } from 'vue'
import { headLayout } from '../utils/head-layout.mjs'

const direct = ref(false)
const changed = ref(false)
const data = computed(() => headLayout(direct.value, changed.value))
const pair = values => '[' + values.join(', ') + ']'
</script>

<template>
  <section class="head-layout" aria-label="追踪多头注意力的特征来源">
    <p class="lead">从两行输入追到两个头</p>
    <div class="inputs">
      <div v-for="(row, t) in data.rows" :key="t">
        输入位置 {{ t }}
        <span>{{ pair(row) }}</span>
      </div>
    </div>
    <div class="switches" role="group" aria-label="分组方法">
      <button type="button" :aria-pressed="!direct" @click="direct = false">先拆再换轴</button>
      <button type="button" :aria-pressed="direct" @click="direct = true">直接分组</button>
    </div>
    <label>
      <input type="checkbox" v-model="changed">
      把 10 改成 90
    </label>
    <div class="heads">
      <div v-for="(head, h) in data.heads" :key="h" class="block">
        <strong>头 {{ h }}</strong>
        <div v-for="(part, t) in head" :key="t" class="slot" :class="{ wrong: t !== part.position }">
          <span>位置 {{ t }}</span>
          <b>{{ pair(part.values) }}</b>
          <small>取自输入位置 {{ part.position }}{{ t !== part.position ? ' · 错位' : '' }}</small>
        </div>
      </div>
    </div>
    <p role="status" aria-atomic="true">
      {{ changed ? 90 : 10 }} 落在{{ direct ? '头 1 的位置 0' : '头 0 的位置 1' }}。
      {{ direct ? '头 1 把下一行的值当成了当前位置的值。' : '两个头在位置 0 读到的值都来自第一行。' }}
    </p>
  </section>
</template>

<style scoped>
.head-layout { margin: 1.6em 0; padding: clamp(12px, 3vw, 22px); background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: 14px; }
.head-layout p { margin: 0; }
.lead { font-size: 1.07em; font-weight: 650; }
.inputs, .heads { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 13em), 1fr)); gap: .7em; margin-block: .8em; }
.inputs div, .slot span { color: var(--vp-c-text-2); }
.inputs span, b { display: block; font-family: var(--vp-font-family-mono); color: var(--vp-c-text-1); font-weight: 600; }
.switches { display: flex; flex-wrap: wrap; gap: 8px; }
button { font: inherit; flex: 1 0 auto; min-height: 44px; padding: .35em .65em; border: 1px solid var(--vp-c-divider); border-radius: 8px; background: var(--vp-c-bg); font-weight: 600; color: var(--vp-c-text-1); }
button[aria-pressed="true"] { background: var(--vp-c-brand-3); border-color: var(--vp-c-brand-3); color: var(--vp-c-white); }
button:focus-visible, input:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 3px; }
label { display: flex; align-items: center; min-height: 44px; margin-top: .5em; cursor: pointer; gap: .6em; }
input { width: 1.1em; height: 1.1em; flex: none; accent-color: var(--vp-c-brand-1); }
.block { border-radius: 10px; border: 1px solid var(--vp-c-divider); background: var(--vp-c-bg); overflow: hidden; }
strong { display: block; padding: .35em .8em; }
.slot { display: flex; flex-wrap: wrap; gap: 0 .5em; justify-content: space-between; border-top: 1px solid var(--vp-c-divider); padding: .45em .8em; }
small { width: 100%; color: var(--vp-c-text-2); font-size: .88em; }
.wrong { background: var(--vp-c-warning-soft); }
.wrong small { color: var(--vp-c-warning-1); font-weight: 600; }
[role="status"] { border-left: 3px solid var(--vp-c-brand-1); padding-left: .7em; }
</style>
