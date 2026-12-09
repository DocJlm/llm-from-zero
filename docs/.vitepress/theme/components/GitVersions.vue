<script setup>
import { computed, ref } from 'vue'
import { versions, compare, change } from '../utils/git-versions.mjs'

const state = ref(versions())
const view = computed(() => compare(state.value))
const rows = [
  ['head', '最近提交', 'HEAD'],
  ['staged', '暂存区', '下次提交'],
  ['work', '工作区', '磁盘文件']
]
const commands = [
  ['endpoints', 'git diff HEAD'],
  ['staged', 'git diff --staged'],
  ['working', 'git diff']
]
const actionNote = ref('文件已经改回 10 题。')
const outcome = computed(() => {
  const { head, staged, work } = state.value
  if (head === work && head !== staged) return '首尾相同，暂存区却存着 ' + staged + ' 题。'
  if (head !== staged) return '磁盘与暂存区一致，可以提交这次修改。'
  if (work !== head) return '只有磁盘文件改了。再暂存一次，才能提交这个版本。'
  return '三处完全相同，没有待提交的改动。'
})

function apply(action) {
  const next = change(state.value, action)
  const messages = {
    edit: '已把磁盘文件改为 ' + next.work + ' 题。',
    stage: '已暂存 ' + next.staged + ' 题。',
    unstage: '已撤回暂存，磁盘文件没变。',
    commit: '刚提交的是 ' + next.head + ' 题。',
    restart: '从三个 10 开始。',
    puzzle: '回到改回原样的那一步。'
  }
  state.value = next
  actionNote.value = messages[action]
}
</script>

<template>
  <section class="git-versions" aria-label="第一条练习的题数会提交哪个版本">
    <header>
      <div>第一条题数 <small>data/practice.json</small></div>
      <div class="tools">
        <button @click="apply('restart')">从头试</button>
        <button @click="apply('puzzle')">回到难题</button>
      </div>
    </header>
    <div class="copies">
      <div v-for="[key, name, hint] in rows" :key="key" :class="key" :data-copy="key">
        <span>{{ name }}</span>
        <div><b>{{ state[key] }}</b> 题</div>
        <small>{{ hint }}</small>
      </div>
    </div>
    <div class="actions" role="group" aria-label="模拟编辑和 Git 操作">
      <button @click="apply('edit')">改成 {{ state.work === 10 ? 12 : 10 }} 题</button>
      <button @click="apply('stage')" :disabled="state.work === state.staged">暂存</button>
      <button @click="apply('unstage')" :disabled="!view.canCommit">撤回暂存</button>
      <button class="save" @click="apply('commit')" :disabled="!view.canCommit">提交暂存内容</button>
    </div>
    <div class="feedback" role="status" aria-atomic="true">{{ actionNote }}{{ outcome }}</div>
    <div class="results">
      <div class="reading">
        <div>现在运行报告 <strong>24 / {{ state.work + 30 }}</strong></div>
        <div>{{ view.canCommit ? '只取下次提交' : '只取最近提交' }} <strong>24 / {{ state.staged + 30 }}</strong></div>
      </div>
      <div class="compare">
        <div class="short">
          <span>git status --short</span>
          <b v-if="view.status" :aria-label="'暂存区' + (view.canCommit ? '已改' : '未改') +
              '，工作区' + (state.work !== state.staged ? '已改' : '未改')">
            <i v-for="(c, i) in view.status" :key="i" :class="{marked:c==='M'}">{{ c === ' ' ? '·' : c }}</i>
          </b>
          <span v-else>无输出</span>
        </div>
        <div v-for="[key, command] in commands" :key="key" :data-diff="key">
          <span>{{ command }}</span>
          <strong v-if="view.diffs[key].length">{{ view.diffs[key].join(' → ') }}</strong>
          <span v-else>无输出</span>
        </div>
      </div>
    </div>
    <footer>差异只列第一条题数。状态中的点代表空格，左格看暂存，右格看工作区。</footer>
  </section>
</template>

<style scoped>
.git-versions {
  --ink: #184c4a;
  --tint: #e5f4ef;
  --ochre: #80410c;
  --page: #fff0d2;
  --line: color-mix(in srgb, var(--ink) 25%, transparent);
  margin: 1.35rem 0;
  background: var(--vp-c-bg);
  color: var(--vp-c-text-1);
  border-block: 2px solid var(--ink);
  font-size: var(--ev-doc-font-size, 17px);
  line-height: 1.5;
  font-variant-numeric: tabular-nums;
  container-type: inline-size;
}
.dark .git-versions { --ink: #a7e6d4; --tint: #153b36; --ochre: #ffd18b; --page: #43301c; }
header, .tools, .actions, .results { display: flex; flex-wrap: wrap; align-items: center; gap: .5em; }
header { justify-content: space-between; padding-block: .4em; font-weight: 650; }
small, footer { display: block; font-size: .83em; font-weight: 450; overflow-wrap: anywhere; }
header small, .compare, strong, .copies b { font-family: var(--vp-font-family-mono); }
.tools button { padding-inline: .55em; border-color: transparent; text-decoration: underline; text-underline-offset: 4px; }
button {
  min-height: 44px; padding: .42em .72em; font-size: .92em; font-weight: 600;
  border: 1px solid var(--line); border-radius: 5px; color: var(--ink); cursor: pointer;
}
button:disabled { color: var(--vp-c-text-2); background: var(--vp-c-bg-soft); border-style: dashed; cursor: default; }
button:enabled:hover { border-color: currentColor; text-decoration: underline; }
button:focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.save:enabled { background: var(--ink); color: var(--vp-c-bg); }
.copies { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); color: var(--ink); background: var(--tint); }
.copies > div { padding: .8em .15em; text-align: center; border-top: 3px solid; overflow-wrap: anywhere; }
.copies .staged { color: var(--ochre); background: var(--page); }
.copies span { font-weight: 650; }
.copies b { font-size: 2.2em; line-height: 1.4; letter-spacing: -.06em; }
.actions { margin-block: .8em .5em; }
.actions button { flex: 1 1 auto; }
.feedback { padding: .25em 0 .75em; color: var(--ink); font-weight: 550; }
.results { align-items: stretch; gap: 1em; padding-block: .85em; border-block: 1px solid var(--line); }
.reading { display: grid; flex: 1 1 9em; grid-template-columns: repeat(auto-fit,minmax(min(100%,8em),1fr)); gap: .65em; }
.reading strong { display: block; color: var(--ink); font-size: 1.28em; white-space: nowrap; }
.reading div:last-child strong { color: var(--ochre); }
.compare { flex: 1.6 1 17em; font-size: .88em; }
.compare > div { display: flex; justify-content: space-between; align-items: center; gap: .4em; flex-wrap: wrap; padding: .25em 0; overflow-wrap: anywhere; }
.compare > div + div { border-top: 1px dashed var(--line); }
.short b { display: flex; gap: 3px; }
.short i { font-style: normal; text-align: center; min-width: 1.6em; color: var(--ink); background: var(--tint); }
.short .marked { color: var(--ochre); background: var(--page); }
footer { padding: .65em 0; color: var(--vp-c-text-2); }
@container (width < 28em) {
  .actions { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .actions button { padding-inline: .1em; }
  .copies b { font-size: 1.65em; }
  .copies { font-size: .93em; }
  .reading { flex-basis: 100%; grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@container (width < 13em) {
  .reading { grid-template-columns: 1fr; }
  .reading > div { display: flex; align-items: baseline; justify-content: space-between; flex-wrap: wrap; gap: .25em; }
  .actions { gap: .35em; }
  .actions button { font-size: .89em; }
}
</style>
