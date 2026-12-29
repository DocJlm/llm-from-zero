<script setup>
import { computed, ref, useId } from 'vue'
import { candidates, comparePrefixes } from '../utils/prefix-choice.mjs'

const id = useId()
const target = ref(4)
const method = ref('ticket')
const ticket = ref(55)
const result = computed(() => comparePrefixes(target.value, method.value, ticket.value))
</script>

<template>
  <section class="prefix-lab" aria-label="比较训练和生成的下一步前文">
    <div class="row" role="group" aria-label="训练原文">
      <strong>训练原文</strong>
      <button v-for="word in candidates.slice(0, 2)" :key="word.id" type="button"
        :aria-pressed="target === word.id" @click="target = word.id">我在学{{ word.text }}。</button>
    </div>
    <div class="row" role="group" aria-label="生成方式">
      <strong>生成方式</strong>
      <button type="button" :aria-pressed="method === 'greedy'" @click="method = 'greedy'">贪心选择</button>
      <button type="button" :aria-pressed="method === 'ticket'" @click="method = 'ticket'">按签号选</button>
    </div>
    <div v-if="method === 'ticket'" class="draw">
      <label :for="id">假设抽到第 <b>{{ ticket }}</b> 号签</label>
      <input :id="id" v-model.number="ticket" type="range" min="1" max="100" step="1">
      <div class="shortcuts" role="group" aria-label="试一试分界处的签号">
        <button v-for="n in [55, 56, 86, 96]" :key="n" type="button"
          :aria-pressed="ticket === n" @click="ticket = n">{{ n }} 号</button>
      </div>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <div v-if="method === 'ticket'">{{ result.chosen.start }} 到 {{ result.chosen.end }} 号都选“{{ result.chosen.text }}”。</div>
      <div v-else>“Python”的概率最高，选它。</div>
      <div class="paths">
        <div><span>训练时看原文</span><strong>我在学<em>{{ result.target.text }}</em></strong></div>
        <div><span>生成时看已选的块</span><strong>我在学<em>{{ result.chosen.text }}</em></strong></div>
      </div>
      <div class="why">
        {{ result.same ? '这次两边的前文碰巧一样。' : '两边的前文分开了。' }}训练的下一目标是句号。生成时要用“我在学{{ result.chosen.text }}”重新算概率。
        <template v-if="result.chosen.id === 6">句号的编号是 6，结束标记的编号是 7。这里没有规定遇到句号就停。</template>
      </div>
    </div>
  </section>
</template>

<style scoped>
.prefix-lab {
  container-type: inline-size;
  margin: 1.3em 0;
  padding: clamp(12px, 4%, 22px);
  border: 1px solid var(--vp-c-divider);
  border-radius: 12px;
  line-height: 1.55;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}
.row, .shortcuts, .paths { display: grid; gap: 8px; align-items: center; }
.row button { align-self: stretch; }
.row { grid-template-columns: 5em repeat(2, minmax(0, 1fr)); margin-bottom: 12px; }
button {
  border-radius: 8px;
  border: 1px solid var(--vp-c-divider);
  min-height: 44px;
  padding: 5px 4px;
  font-size: .92em;
  line-height: 1.4;
}
button[aria-pressed="true"] { border-color: var(--vp-c-brand-1); background: var(--vp-c-brand-soft); font-weight: 650; }
button:hover { border-color: var(--vp-c-brand-1); }
:is(button, input):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.draw { padding: 12px 0; border-top: 1px solid var(--vp-c-divider); }
input { display: block; margin: 6px 0 8px; width: 100%; height: 44px; accent-color: var(--vp-c-brand-1); cursor: pointer; }
.shortcuts { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.result { margin-top: 6px; }
.paths { grid-template-columns: 1fr 1fr; margin-block: 12px; }
.paths div { padding: 10px 12px; background: var(--vp-c-bg-soft); border-radius: 8px; }
.paths span { display: block; color: var(--vp-c-text-2); font-size: .9em; }
.paths em { font-style: normal; color: var(--vp-c-brand-1); border-bottom: 2px solid; }
@container (max-width: 26em) {
  .row { grid-template-columns: 1fr 1fr; }
  .row strong { grid-column: 1 / -1; }
  .paths { grid-template-columns: 1fr; }
}
@container (max-width: 17em) {
  .row:first-child button { grid-column: 1 / -1; }
}
@container (max-width: 14em) {
  .shortcuts { grid-template-columns: 1fr 1fr; }
}
</style>
