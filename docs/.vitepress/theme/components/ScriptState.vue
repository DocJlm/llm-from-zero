<script setup>
import { computed, ref, watch } from 'vue'
import { replay } from '../utils/scriptState.mjs'

const scene = ref('exhibit')
const sorted = ref(false)
const exampleRank = ref(false)
const turn = ref(0)
const result = computed(() => replay(scene.value, exampleRank.value ? 5 : 2, sorted.value, turn.value))
watch([scene, sorted, exampleRank], () => { turn.value = 0 })
</script>

<template>
  <section class="script-state" aria-label="跟踪三个关键词的处理顺序">
    <div class="control">
      <label>输入句子
        <select v-model="scene">
          <option value="exhibit">展览开门早</option>
          <option value="badge">胸牌坏了</option>
          <option value="drawing">展品像画</option>
        </select>
      </label>
      <label><input v-model="sorted" type="checkbox"> 全部按分数排序</label>
      <label><input v-model="exampleRank" type="checkbox"> 把 MY 从 2 改为 5</label>
    </div>

    <div class="paper">
      <div class="line">
        <span v-for="word in result.words" :key="word" :class="{token: result.keys.includes(word)}">{{ word }}</span>
      </div>
      <p class="gloss">{{ result.translation }}</p>
      <div class="steps" aria-label="从左往右扫描，数字代表优先级">
        <div v-for="(row,i) in result.steps" :key="i" class="step">
          <span class="read">读到 {{ result.keys[i] }}</span>
          <div class="queue">
            <span v-for="key in row" :key="key" class="tile"
              :class="{won:i===result.steps.length-1 && key===result.winner, skipped:i===result.steps.length-1 && result.rejected.includes(key)}">
              {{ key }} <small>{{ result.ranks[key] }}</small>
            </span>
          </div>
        </div>
      </div>
      <div aria-live="polite" aria-atomic="true" class="report">
        <p v-if="result.rejected.length">LIKE 前缺少指定的系词，划去它。轮到 <strong>{{ result.winner }}</strong>。</p>
        <p v-else-if="result.matches">LIKE 前有 IS，保留 <strong>LIKE</strong>，转到相似性问题。</p>
        <p v-else>两个词中，<strong>{{ result.winner }}</strong> 的优先级更高。</p>
        <div class="answer">
          <div class="slot">第 {{ turn + 1 }} 次发送 · 用第 {{ result.slot }} 句，共 {{ result.count }} 句</div>
          <div class="reply">{{ result.text }}</div>
        </div>
      </div>
      <div class="actions">
        <button type="button" @click="turn++">再发同一句</button>
        <button type="button" class="reset" @click="turn = 0">回到第一句</button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.script-state {
  --ink: #08594e;
  --wash: #e1f3eb;
  --strike: #9f3926;
  --sheet: #fffefa;
  margin: 1.4em 0;
  border: 1px solid var(--vp-c-divider);
  border-radius: 9px;
  overflow: hidden;
  container-type: inline-size;
  text-align: left;
  line-height: 1.6;
  color: var(--vp-c-text-1);
}
.dark .script-state { --ink: #8ce6cd; --wash: #193b35; --strike: #ffac93; --sheet: #1d2023; }
.control, .actions, label, .line, .queue { display: flex; align-items: center; flex-wrap: wrap; }
.control { gap: .1em 1.2em; background: var(--vp-c-bg-soft); padding: .6em 1em; font-size: .9em; }
label { gap: .5em; min-height: 44px; cursor: pointer; }
select { appearance: auto; border: 1px solid var(--vp-c-divider); color: inherit; background: var(--vp-c-bg); padding: .35em; border-radius: 5px; max-width: 100%; }
input { width: 1.2em; height: 1.2em; accent-color: var(--ink); }
:is(input, select, button):focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.paper { padding: 1.2em; background: var(--sheet); border-top: 1px dashed var(--vp-c-divider); }
.line, .tile, .reply { font-family: var(--vp-font-family-mono), monospace; }
.line { gap: .22em .62em; font-weight: 600; font-size: .96em; }
.token { color: var(--ink); box-shadow: inset 0 -.42em var(--wash); }
.script-state p { margin: .6em 0 1em; line-height: 1.7; }
.gloss, .read, .slot { color: var(--vp-c-text-2); font-size: .9em; }
.step { display: grid; grid-template-columns: 7em 1fr; gap: .5em; align-items: center; border-top: 1px solid var(--vp-c-divider); padding: .45em 0; }
.queue { gap: .45em; }
.tile { border: 1px solid var(--vp-c-divider); border-radius: 3px; padding: .15em .48em; font-size: .94em; }
.tile small { font: inherit; font-weight: 700; }
.tile.won { border-color: var(--ink); color: var(--ink); background: var(--wash); font-weight: 700; }
.tile.skipped { text-decoration: line-through 2px; color: var(--strike); }
.answer { padding: .75em 1em; border-left: 3px solid var(--ink); background: var(--wash); }
.slot { color: var(--ink); text-wrap: balance; }
.reply { margin-top: .4em; overflow-wrap: anywhere; font-weight: 600; }
.actions { gap: .4em 1em; margin-top: 1em; }
button { min-height: 44px; padding: .45em .9em; color: var(--sheet); background: var(--ink); border-radius: 5px; font-weight: 600; }
.reset { color: var(--ink); background: transparent; text-decoration: underline; text-underline-offset: 4px; }
button:hover { box-shadow: 0 0 0 1px var(--ink); }
@container (max-width: 470px) {
  .control, .paper { padding: .8em; }
  .control { display: grid; }
  .step { grid-template-columns: 1fr; gap: .22em; }
  .queue { gap: .34em; }
  .tile { padding: .15em .33em; font-size: .86em; }
  .actions { gap: .3em; }
  button { padding: .4em .58em; font-size: .92em; }
}
</style>
