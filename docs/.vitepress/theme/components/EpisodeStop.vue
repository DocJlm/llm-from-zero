<script setup>
import { computed, ref } from 'vue'
import runs from '../data/episode-stop.json'

const cap = ref(3)
const rule = ref('past')
const separate = ref(false)
const rules = [['either', '先到就停'], ['limit', '只看上限'], ['past', '超限才停']]
const pick = computed(() => runs.find(r => r.cap === cap.value && r.rule === rule.value && r.separate === separate.value))
const lines = computed(() => [['采集', pick.value.collected], ['重放', pick.value.replay]])
const summary = computed(() => {
  const r = pick.value
  if (!r.within_budget && r.exact_end) return '碰到了结束符，却超过了步数上限。两次分数相等也要查长度。'
  if (r.collected.events.length > 2) {
    const extra = r.collected.score - r.replay.score
    return '结束后多记了 ' + extra + ' 分。' + (r.same_next ? '独立抽题保住了下一题的题号。' : '采集时还提前用掉了重放时的下一张题卡。')
  }
  if (!r.exact_end) return '预算用完，只有回答，没有结束符。两次都只读到了前缀。'
  if (rule.value !== 'either') return '这次上限恰好等于结束步。把上限改成 3 步再检查。'
  return '两次都把结束符计入一次，随后停下。'
})
</script>

<template>
  <section class="episode-stop" aria-label="采集和重放的停止规则">
    <div class="settings">
      <div class="budget" role="group" aria-label="步数上限">
        <span>最多走</span>
        <button v-for="n in [1, 2, 3]" :key="n" type="button"
                :aria-pressed="cap === n" @click="cap = n">{{ n }} 步</button>
      </div>
      <div class="rules" role="group" aria-label="采集规则">
        <button v-for="[id, label] in rules" :key="id" type="button"
                :aria-pressed="rule === id" @click="rule = id">{{ label }}</button>
      </div>
      <label class="switch">
        <input v-model="separate" type="checkbox">
        抽题单独用一串号码
      </label>
    </div>
    <div class="deck">
      <div v-if="!separate"><b>共用</b><span>3 · 8 · 2 · 6 · 1 · 5</span></div>
      <template v-else>
        <div><b>题号</b><span>3 · 6</span></div>
        <div><b>步骤</b><span>8 · 2 · 1 · 5</span></div>
      </template>
    </div>
    <div v-for="[title, line] in lines" :key="title" class="record">
      <div class="caption">
        <strong>{{ title }}</strong>
        <span>第 {{ line.first }} 题 · {{ line.events.length }} 步</span>
        <b>{{ line.score }} 分</b>
      </div>
      <ol class="steps">
        <li v-for="e in line.events" :key="e.step"
            :class="{ invalid: e.after_eos || e.over_budget, ended: e.step === 2 }">
          <span class="number">{{ e.draw }}</span>
          <span class="event">{{ e.after_eos ? '重复' : e.action === 'EOS' ? '结束' : '作答' }}</span>
          <b>+{{ e.reward }}</b>
          <span v-if="e.over_budget" class="flag">超限</span>
        </li>
        <li class="next"><span class="number">{{ line.next_prompt }}</span><span>下题</span></li>
      </ol>
    </div>
    <div class="verdict" role="status" aria-atomic="true">
      <strong>{{ pick.same_next ? '题号相同' : '题号不同' }} · 按正确规则应记 {{ pick.expected_score }} 分</strong>
      <span>{{ summary }}</span>
    </div>
  </section>
</template>

<style scoped>
.episode-stop {
  --pen: #145a54; --wash: #e4f4ef; --warn: #923614; --error-bg: #fff0e4;
  --paper: var(--vp-c-bg); --edge: var(--vp-c-divider);
  container-type: inline-size;
  margin: 1.5rem 0; border: 1px solid var(--edge); border-radius: 12px;
  background-color: var(--paper); line-height: 1.45; font-variant-numeric: tabular-nums;
}
.dark .episode-stop {
  --pen: #9ce4d6; --wash: #123b36; --warn: #ffc39e; --error-bg: #502b1a;
}
.settings, .record, .deck, .verdict { padding: .85em 1em; }
.settings { display: grid; gap: .5em; }
.budget, .rules, .switch, .caption, .deck div {
  display: flex; flex-wrap: wrap; gap: .45em; align-items: center;
}
.budget span { margin-right: auto; font-weight: 600; }
button {
  font: inherit; font-weight: 600; line-height: 1.4; cursor: pointer;
  border-radius: .45em; padding: .4em .75em; min-height: 44px;
  background: var(--vp-c-bg-soft); color: var(--vp-c-text-1);
}
.rules button { flex: 1 1 auto; }
button[aria-pressed="true"] { background: var(--pen); color: var(--paper); }
button:hover { box-shadow: inset 0 0 0 1px var(--pen); }
button:focus-visible, input:focus-visible { outline: 2px solid var(--pen); outline-offset: 2px; }
.switch { cursor: pointer; min-height: 44px; }
.switch input { appearance: auto; flex: none; margin: 0; width: 1.1em; height: 1.1em; accent-color: var(--pen); }
.deck { color: var(--pen); background: var(--wash); padding-block: .65em; }
.deck div { justify-content: space-between; }
.deck span { font-weight: 600; letter-spacing: .07em; }
.record + .record { border-top: 1px dashed var(--edge); }
.caption { justify-content: space-between; margin-bottom: .6em; }
.caption span { color: var(--vp-c-text-2); font-size: .87em; }
.caption b { font-size: 1.1em; }
.episode-stop .steps {
  display: grid; grid-template-columns: repeat(5,minmax(0,1fr)); gap: .4em;
  margin: 0; padding: 0; list-style: none; align-items: stretch;
}
.episode-stop .steps li {
  min-width: 0; display: flex; flex-direction: column; align-items: center;
  padding: .4em 0; margin: 0; border-radius: 6px; gap: .2em;
  font-size: .87em; line-height: 1.35; background: var(--vp-c-bg-soft);
}
.number {
  display: grid; place-items: center; border-radius: 50%; width: 1.68em; height: 1.68em;
  font-weight: 700; border: 1px solid currentColor; margin-bottom: .1em;
}
.episode-stop .steps .ended { color: var(--pen); background: var(--wash); }
.episode-stop .steps .invalid { color: var(--warn); background: var(--error-bg); }
.episode-stop .steps .next {
  grid-column: 5; border: 1px dashed currentColor; color: var(--pen);
  background: transparent; font-weight: 600;
}
.next .number { color: var(--paper); background: var(--pen); border-color: var(--pen); }
.flag { font-weight: 650; }
.verdict { border-top: 1px solid var(--edge); }
.verdict span { display: block; margin-top: .25em; }
@container (max-width: 24em) {
  .settings,.record,.deck,.verdict { padding-inline: .65em; }
  .budget,.rules { gap: .28em; }
  .episode-stop .steps { gap: .22em; }
  button { padding-inline: .42em; }
  .rules button { font-size: .91em; }
}
@container (max-width: 17em) {
  .settings,.record,.deck,.verdict { padding-inline: .5em; }
  .episode-stop .steps li { font-size: .78em; }
  .caption span { font-size: .8em; }
  .deck span { letter-spacing: 0; }
  .budget, .rules { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); }
  .budget { grid-template-columns: auto repeat(3,minmax(0,1fr)); }
  .rules button { padding-inline: 0; font-size: .83em; }
  .budget button { padding-inline: 0; font-size: .9em; }
}
</style>
