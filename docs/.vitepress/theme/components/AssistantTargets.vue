<script setup>
import { computed, ref } from 'vue'
import { assistantTargets } from '../utils/assistant-targets.mjs'

const later = ref(true)
const thinking = ref(false)
const erase = ref(false)
const run = computed(() => assistantTargets({ later: later.value, thinking: thinking.value, erase: erase.value }))
const focus = ref(25)
const active = computed(() => run.value.cells.find(c => c.position === focus.value))
function mode(value) {
  thinking.value = value
  focus.value = run.value.answer + 1
}
const status = cell => cell.lost ? '误删' : cell.counted ? '计分' : '跳过'
</script>

<template>
  <section class="answer-tape" aria-label="对比两版助手标签">
    <div class="options">
      <div role="group" aria-label="聊天模板">
        <button type="button" :aria-pressed="!later" @click="later = false">前版</button>
        <button type="button" :aria-pressed="later" @click="later = true">后版</button>
      </div>
      <div role="group" aria-label="思考开关">
        <button type="button" :aria-pressed="!thinking" @click="mode(false)">关闭思考</button>
        <button type="button" :aria-pressed="thinking" @click="mode(true)">开启思考</button>
      </div>
    </div>
    <div class="readout" aria-live="polite" aria-atomic="true">
      <span>全段 <b>{{ run.total }}</b> 格</span>
      <span>计分 <b>{{ run.targets.length }}</b> 格</span>
    </div>
    <div class="tape" role="group" aria-label="从助手开头起，选一格看标签">
      <button v-for="c in run.cells" :key="c.position" type="button"
        :aria-label="'位置 ' + c.position + '，' + c.name + '，' + status(c)"
        :aria-pressed="active.position === c.position"
        :class="{ scored: c.counted, lost: c.lost }"
        @click="focus = c.position">
        <span>{{ c.position }}</span>
        <strong>{{ c.name }}</strong>
        <span>{{ status(c) }}</span>
      </button>
    </div>
    <div class="detail" role="status" aria-atomic="true">
      第 {{ active.position }} 格的编号是 {{ active.id }}。
      <template v-if="active.lost">这是回答结束符。按编号删补齐符，把它也删掉了。</template>
      <template v-else-if="active.counted">用第 {{ active.position - 1 }} 格的输出预测它。</template>
      <template v-else>模板已经写好这一格，模型能读到它，训练时跳过这道题。</template>
    </div>
    <label><input v-model="erase" type="checkbox">试试按补齐编号删标签</label>
    <div v-if="erase" class="warning">第 {{ run.answer + 1 }} 格被误删。当前样本根本没有补齐。</div>
  </section>
</template>

<style scoped>
.answer-tape {
  --mark: #106054; --paper: #e2f4ed; --warning: #973713; --tint: #ffede4;
  margin: 1.4em 0; border: 1px solid var(--vp-c-divider); border-top: 3px solid var(--mark);
  container-type: inline-size; font-variant-numeric: tabular-nums; line-height: 1.45;
}
.dark .answer-tape {
  --mark: #99e3d3; --paper: #133932; --warning: #ffbd93; --tint: #502a19;
}
.options, .readout { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: .45em; }
.options { margin: .85em 1em .45em; }
.options [role="group"] { display: flex; gap: .22em; }
button {
  font: inherit; cursor: pointer; background: var(--vp-c-bg-soft);
  border-radius: .42em; min-height: 44px; color: var(--vp-c-text-1);
}
.options button { padding: .4em .7em; font-weight: 600; }
.options [aria-pressed="true"] { color: var(--vp-c-bg); background: var(--mark); }
.readout { margin: 0 1em; padding: .6em 0; }
.readout b { font-size: 1.45em; color: var(--mark); }
.tape { display: grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap: .4em; margin: 0 1em .85em; }
.tape button { display: grid; gap: .15em; justify-items: center; padding: .35em 0; border: 1px dashed var(--vp-c-divider); }
.tape button[aria-pressed="true"] { box-shadow: inset 0 0 0 2px currentColor; }
.tape span { font-size: .82em; }
.tape strong { font-size: .95em; }
.tape .scored { background: var(--paper); color: var(--mark); border-style: solid; }
.tape .lost, .warning { background: var(--tint); color: var(--warning); }
button:focus-visible, input:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.detail { border-top: 1px solid var(--vp-c-divider); margin: 0 1em; padding-top: .65em; }
.warning { padding: .65em 1em; }
label { margin: .35em 1em .55em; display: flex; align-items: center; gap: .5em; min-height: 44px; cursor: pointer; }
input { flex: none; width: 1.1em; height: 1.1em; accent-color: var(--mark); }
@container (max-width: 25em) {
  .options { display: grid; }
  .options [role="group"] { display: grid; grid-template-columns: 1fr 1fr; }
  .options button { padding: .3em .14em; font-size: .88em; }
  .tape { grid-template-columns: repeat(3, minmax(0,1fr)); }
  .options, .readout, .tape, .detail, label { margin-inline: .6em; }
}
@container (max-width: 16em) {
  .readout b { font-size: 1.15em; }
  .tape strong { font-size: .83em; }
}
</style>
