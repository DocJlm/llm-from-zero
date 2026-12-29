<script setup>
import { computed, ref } from 'vue'
import rows from '../data/second-block.json'

const tokens = ['<bos>', '我', '学习', '注意力', '记录']
const modes = [
  ['standard', '按原位置'],
  ['reset', '只重置旋转'],
  ['mask', '只重置遮挡'],
  ['pi', '两倍位置插值']
]
const mode = ref('standard')
const position = ref(3)
const head = ref(0)
const row = computed(() => rows.find(r => r.mode === mode.value && r.position === position.value && r.head === head.value))
const note = computed(() => {
  switch (mode.value) {
    case 'reset': return '旧键没有移动，新块却从 0 开始旋转。可见的键没变，打分变了。'
    case 'mask': return '误把块内行号当成整段的位置，连当前词也被遮住了。'
    case 'pi': return '新旧位置都除以 2 来旋转。遮挡仍用原来的整数位置。'
    default: return '前三个键来自缓存。当前词能看自己，也能看到它之前的所有位置。'
  }
})
</script>

<template>
  <section class="second-block" aria-label="Lab43 第二块的注意力权重">
    <label>位置规则
      <select v-model="mode">
        <option v-for="[key, name] in modes" :key="key" :value="key">{{ name }}</option>
      </select>
    </label>
    <div role="group" aria-label="第二块的查询位置">
      <button v-for="p in [3, 4]" :key="p" type="button" :aria-pressed="position === p"
              @click="position = p">{{ p }} · {{ tokens[p] }}</button>
    </div>
    <div role="group" aria-label="查询头">
      <button v-for="h in [0, 1, 2, 3]" :key="h" type="button" :aria-label="'查询头 ' + h"
              :aria-pressed="head === h" @click="head = h">{{ h }}</button>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <strong>查询头 {{ head }} → 键值头 {{ row.kv }}</strong>
      <div class="coordinate">旋转坐标 {{ row.coordinate }} · 看见 {{ row.last + 1 }} 个键</div>
      <dl aria-label="按原位置列出的键和权重">
        <div v-for="(prob, i) in row.probabilities" :key="i" :class="{ blocked: i > row.last }">
          <dt>{{ i }} · {{ tokens[i] }}</dt>
          <dd><span>{{ i > row.last ? '已遮住' : (100 * prob).toFixed(2) + '%' }}</span>
          <span class="track" aria-hidden="true"><i :style="{width: (100 * prob) + '%'}"></i></span></dd>
        </div>
      </dl>
      <p>{{ note }}</p>
    </div>
  </section>
</template>

<style scoped>
.second-block {
  margin: 1.4em 0;
  padding: clamp(12px, 3vw, 22px);
  border: 1px solid var(--vp-c-divider);
  border-radius: 14px;
  background: var(--vp-c-bg-soft);
  font-variant-numeric: tabular-nums;
  line-height: 1.5;
}
select, button {
  min-height: 44px;
  padding: .35em .25em;
  border: 1px solid var(--vp-c-divider);
  border-radius: .45em;
  color: var(--vp-c-text-1);
  background: var(--vp-c-bg);
  font: inherit;
  cursor: pointer;
}
label { display: block; font-weight: 600; }
select { display: block; appearance: auto; width: 100%; margin-top: .25em; }
[role=group] { display: flex; gap: .35em; flex-wrap: wrap; margin-top: .5em; }
button { flex: 1 1 auto; min-width: 44px; }
button[aria-pressed=true] { background: #125b9d; color: #fff; border-color: #125b9d; }
:is(select,button):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.result { margin-top: 1em; }
.coordinate { font-size: .9em; color: var(--vp-c-text-2); }
dl { padding: .3em .75em; margin: .7em 0; border-radius: .65em; background: var(--vp-c-bg); }
dl > div { display: grid; grid-template-columns: 1fr auto; gap: .15em .3em; padding: .45em 0; }
dd { display: contents; margin: 0; font-weight: 600; }
.track { display: block; grid-column: 1 / -1; background: var(--vp-c-divider); border-radius: .3em; height: 9px; overflow: hidden; }
i { display: block; height: 100%; background: var(--vp-c-brand-1); }
.blocked { color: var(--vp-c-text-2); }
.blocked .track { background: repeating-linear-gradient(120deg, var(--vp-c-divider) 0 3px, transparent 3px 6px); }
p { margin: 0; }
</style>
