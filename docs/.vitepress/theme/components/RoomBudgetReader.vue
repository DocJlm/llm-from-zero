<script setup>
import { computed, ref } from 'vue'
import pairs from '../data/room-budgets.json'

const selected = ref('N02')
const row = computed(() => pairs.find(pair => pair.id === selected.value))
</script>

<template>
  <section class="room-budgets" aria-label="核对两档上限的查号回答">
    <label for="room-budget-id">选择一道题</label>
    <select id="room-budget-id" v-model="selected">
      <option v-for="pair in pairs" :key="pair.id" :value="pair.id">
        {{ pair.id }} · {{ pair.question }}
      </option>
    </select>
    <p class="question">{{ row.question }}</p>
    <ol class="passages" aria-label="实际输入的四段资料">
      <li v-for="line in row.rows" :key="line">{{ line }}</li>
    </ol>
    <p class="expected">应答 <strong>{{ row.target }}</strong>，依据第 <strong>{{ row.cite }}</strong> 段。</p>
    <div class="outputs">
      <div v-for="answer in row.outputs" :key="answer.cap" class="response">
        <b>上限 {{ answer.cap }} 词元</b>
        <span class="stop">{{ answer.stop === 'limit' ? '达到上限' : '正常结束' }} · 实际 {{ answer.count }} 词元</span>
        <div class="original" :aria-label="answer.cap + ' 词元上限的原始回答'">{{ answer.text }}</div>
        <span class="grade">首行 {{ answer.first }} 分 · 整份 {{ answer.full }} 分</span>
      </div>
    </div>
    <p class="comparison" aria-live="polite">
      {{ row.id }} 先运行 {{ row.first_cap }} 档。{{
        row.identical ? '两份完整输出的词元序列相同。' :
        row.prefix ? '长档开头的 ' + row.outputs[0].count + ' 个词元与短档逐个相同。' :
        '两档的输出在短档结束之前已经分开。'
      }}
    </p>
  </section>
</template>

<style scoped>
.room-budgets {
  container-type: inline-size;
  border-block: 2px solid var(--vp-c-divider);
  padding-block: 1em;
  margin-block: 1.4em;
  font-variant-numeric: tabular-nums;
  overflow-wrap: anywhere;
}
label, .question, .expected strong { font-weight: 650; }
select {
  display: block;
  width: 100%;
  min-width: 0;
  min-height: 44px;
  margin-top: .3em;
  border: 1px solid var(--vp-c-divider);
  border-radius: .3em;
  background: var(--vp-c-bg);
  color: inherit;
  font: inherit;
  appearance: auto;
}
select:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.passages {
  list-style: none;
  margin: 0;
  padding: .65em .8em;
  background: var(--vp-c-bg-soft);
}
.passages li + li { margin-top: .25em; }
.room-budgets p { margin-block: .75em; }
.outputs { display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: 1em; }
.response { min-width: 0; border-block-start: 1px solid var(--vp-c-divider); padding-block-start: .55em; }
.stop, .grade { display: block; }
.stop { color: var(--vp-c-text-2); font-size: .9em; }
.original {
  margin-block: .55em;
  padding: .45em .7em;
  border-inline-start: 3px solid var(--vp-c-brand-1);
  background: var(--vp-c-bg-soft);
  white-space: pre-wrap;
  font: .9em/1.6 var(--vp-font-family-mono);
}
@container (max-width: 32em) {
  .outputs { grid-template-columns: minmax(0,1fr); }
}
</style>
