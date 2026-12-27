<script setup>
import { computed, ref } from 'vue'
import { assembleHandbook, rankings } from '../utils/handbook-context.mjs'

const order = ref(0)
const limit = ref(50)
const state = computed(() => assembleHandbook(order.value, limit.value))
const message = {
  skipped: '检索找到了 v2，但轮到它时只剩 26 个位置。试试让 v2 排在最前面。',
  present: '输入里有 v2 和它替代 v1 的说明。按这批材料，可以答周五 19:30。',
  missing: '检索结果里没有 v2。把预算加到 70，仍然只能看到旧时间。'
}
function reset() {
  order.value = 0
  limit.value = 50
}
</script>

<template>
  <section class="handbook" aria-label="手册检索和输入预算练习">
    <header>
      <strong>这期什么时候讲评？</strong>
      <button type="button" class="reset" @click="reset">还原</button>
    </header>
    <div class="setting" role="group" aria-label="检索结果">
      <span>检索结果</span>
      <div class="choices">
        <button v-for="(choice, i) in rankings" :key="choice.label" type="button"
          :aria-pressed="order === i" @click="order = i">{{ choice.label }}</button>
      </div>
    </div>
    <div class="setting" role="group" aria-label="资料预算">
      <span>资料预算</span>
      <div class="choices">
        <button v-for="n in [50, 56, 70]" :key="n" type="button"
          :aria-pressed="limit === n" @click="limit = n">{{ n }}</button>
      </div>
    </div>
    <div class="receipt">
      <div class="total">
        <span>按顺序放入</span><strong>已用 {{ state.used }} / {{ state.limit }}</strong>
      </div>
      <div class="strip" aria-hidden="true">
        <span v-for="item in state.included" :key="item.id" :class="item.id"
          :style="{ width: (100 * item.cost / limit) + '%' }">{{ item.cost }}</span>
      </div>
      <ol>
        <li v-for="item in state.rows" :key="item.id" :class="{ skipped: !item.kept }">
          <span class="source"><i :class="item.id" aria-hidden="true"></i>{{ item.label }}</span>
          <span>{{ item.cost }} 格</span>
          <b>{{ item.kept ? '放入' : '跳过' }}</b>
          <span>余 {{ item.left }}</span>
        </li>
      </ol>
    </div>
    <div class="input">
      <strong>模型能看到的资料</strong>
      <p v-for="item in state.included" :key="item.id">
        <span>{{ item.label }}</span>{{ item.text }}
      </p>
    </div>
    <p role="status" aria-atomic="true">{{ message[state.outcome] }}</p>
  </section>
</template>

<style scoped>
.handbook {
  --accent: #00655d;
  --v1: #535e78;
  --form: #8b541c;
  --hint: #e5f4f1;
  container-type: inline-size;
  margin: 22px 0;
  padding: clamp(12px, 3%, 22px);
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  font-variant-numeric: tabular-nums;
  line-height: 1.6;
}
:global(.dark .handbook) { --hint: #143933; }
header, .total { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
header { margin-bottom: 12px; }
header strong { text-wrap: balance; }
button { min-height: 44px; border-radius: 7px; font-size: 15px; line-height: 1.35; }
button:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 3px; }
.reset { padding: 0 8px; white-space: nowrap; color: var(--vp-c-brand-1); }
.setting { display: grid; grid-template-columns: 5em 1fr; align-items: center; gap: 8px; margin: 10px 0; }
.setting > span, .total, ol, .input > strong { font-size: 15px; }
.choices { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 6px; }
.choices button { padding: 5px 2px; background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); }
.choices button:hover { border-color: var(--vp-c-brand-1); }
.choices button[aria-pressed="true"] { color: white; background: var(--accent); font-weight: 700; border-color: var(--accent); }
.receipt { margin-top: 20px; padding-block: 14px 4px; border-block: 1px dashed var(--vp-c-divider); }
.strip { display: flex; margin: 8px 0; overflow: hidden; border-radius: 6px;
  background: repeating-linear-gradient(130deg,var(--vp-c-bg-soft) 0 4px,var(--vp-c-divider) 4px 5px); }
.strip span { color: white; font-size: 14px; text-align: center; line-height: 26px; }
.v1 { background: var(--v1); }
.v2 { background: var(--accent); }
.form { background: var(--form); }
.handbook ol { list-style: none; padding: 0; margin: 10px 0; }
.handbook li { display: grid; grid-template-columns: 1fr 3.6em 2.7em 3em; align-items: center; margin: 5px 0; text-align: right; }
.source { text-align: left; }
.source i { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 6px; }
.skipped b { color: var(--vp-c-text-2); text-decoration: underline dashed; text-underline-offset: 4px; }
.input { margin: 14px 0; }
.handbook .input p { margin: 6px 0; line-height: 1.55; }
.input p span { font-weight: 600; margin-right: .5em; }
.handbook p[role="status"] { padding: 10px 12px; background: var(--hint); margin: 0;
  border-radius: 6px; line-height: 1.6; color: var(--vp-c-text-1); }
@container (max-width: 410px) {
  .setting { grid-template-columns: minmax(0,1fr); gap: 4px; }
  .handbook li { grid-template-columns: 1fr 3.1em 2.4em 3.2em; font-size: 14px; }
}
</style>
