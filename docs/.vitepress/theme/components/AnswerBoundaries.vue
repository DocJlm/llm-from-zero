<script setup>
import { computed, ref } from 'vue'
import examples from '../data/answer-boundaries.json'
import { boundarySteps, visibleSpace } from '../utils/answer-boundaries.mjs'

const names = ['拼单词', '换行再答', '空格归前缀', '空格归回答', '问号后换行', '去掉空格', '只剩尾字母']
const index = ref(0)
const item = computed(() => examples[index.value])
const result = computed(() => boundarySteps(item.value))
</script>

<template>
  <section class="study boundary" aria-label="前缀与回答的分词边界">
    <div role="group" aria-label="切换拼接方法" class="options">
      <button type="button" v-for="(name,i) in names" :key="name"
              :aria-pressed="i === index" @click="index = i">{{ name }}</button>
    </div>
    <div class="quiet legend">␣ 表示空格，↵ 表示换行。竖线只标边界。</div>
    <div aria-live="polite" aria-atomic="true">
      <div class="string">
        <span>{{ visibleSpace(item.prefix) }}</span><span class="response">{{ visibleSpace(item.answer) }}</span>
      </div>
      <div class="strip">前缀单独编码 <b>{{ item.before.join(' · ') }}</b></div>
      <div class="strip">回答单独编码 <b>{{ item.answer_ids.join(' · ') }}</b></div>
      <div class="strip lead">连起来编码，再遮住前 {{ item.before.length }} 格</div>
      <div class="pieces">
        <div v-for="(row,i) in result.rows" :key="i" class="piece"
             :class="{ mixed: row.role === '跨界', used: row.counted }">
          <strong>{{ visibleSpace(row.piece) }}</strong>
          <span>{{ row.id }}</span>
          <small>{{ row.role }} · {{ row.counted ? '计分' : '遮住' }}</small>
        </div>
      </div>
      <div class="result" :class="{ warn: !result.stable }">
        <strong>{{ result.stable ? '前缀编号相同' : '前缀编号变了' }}</strong>
        <div v-if="!result.kept">回答没有留下任何计分目标。</div>
        <div v-else-if="!result.stable">只剩「{{ visibleSpace(result.kept) }}」计分，开头漏掉了。</div>
        <div v-else>完整回答「{{ visibleSpace(result.kept) }}」留下来计分。</div>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.boundary { --mark:#155b74; --cool:#e1f1f6; --rust:#904216; --warm:#fff1e4; }
.dark .boundary { --mark:#9cd5ef; --cool:#163645; --rust:#ffbe8e; --warm:#39281d; }
.options, .pieces { display:flex; flex-wrap:wrap; gap:.45em; }
.options button { min-height:2.7em; padding:.38em .58em; }
.options button[aria-pressed=true] { background:var(--mark); color:var(--vp-c-bg); }
.legend { margin:.8em 0 .3em; }
.string, .piece strong { font-family:var(--vp-font-family-mono); font-weight:600; }
.string { display:flex; align-items:baseline; flex-wrap:wrap; margin:.5em 0 .75em; font-size:1.14em; }
.string span { overflow-wrap:anywhere; }
.string .response { border-left:.13em solid var(--mark); padding:0 .14em; color:var(--mark); background:var(--cool); }
.strip { display:flex; flex-wrap:wrap; gap:0 .6em; margin-top:.2em; }
.lead { margin:.85em 0 .5em; font-weight:600; }
.piece { display:grid; gap:.15em; justify-items:center; padding:.4em; min-width:5em;
  border:1px solid var(--vp-c-divider); border-radius:.35em; background:var(--tint); }
.piece small { font-size:.84em; }
.piece.used, .result { background:var(--cool); color:var(--mark); }
.piece.mixed, .warn { background:var(--warm); color:var(--rust); }
.piece.mixed { border:1px dashed currentColor; }
.piece strong, .result strong { color:inherit; }
.result { border-left:3px solid currentColor; }
@container (max-width:24rem) {
  .options { display:grid; grid-template-columns:1fr 1fr; }
  .options button { font-size:.94em; padding:.35em .15em; }
  .string { font-size:1em; }
}
</style>
