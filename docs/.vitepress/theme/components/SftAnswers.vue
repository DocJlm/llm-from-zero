<script setup>
import { ref, computed } from 'vue'
import data from '../data/sft-answers.json'
import { summarizeAnswers } from '../utils/sft-answers.mjs'

const group = ref('all')
const part = ref('all')
const index = ref(0)
const names = ['扩表起点', 'full 第 100 步', 'assistant 第 40 步']
const summary = computed(() => summarizeAnswers(data.answers, group.value, part.value))
const current = computed(() => summary.value.rows[index.value])
</script>

<template>
  <section class="sft-answers" aria-label="十二个回答的参考损失与实际生成">
    <div class="choices">
      <label>挑哪些回答
        <select v-model="group" @change="index = 0">
          <option value="all">全部回答</option>
          <option value="known">答案能写全</option>
          <option value="missing">答案有缺字</option>
        </select>
      </label>
      <label>哪些位置计分
        <select v-model="part">
          <option value="all">正文和结束符</option>
          <option value="content">只看正文</option>
          <option value="end">只看结束符</option>
        </select>
      </label>
    </div>
    <div class="scores" role="status" aria-atomic="true">
      <strong><span>{{ summary.rows.length }} 个回答，</span><span>共 {{ summary.count }} 个目标</span></strong>
      <div class="hint">用参考前文计算的平均 NLL，越低越好</div>
      <div v-for="(name,i) in names" :key="i" class="score">
        <div class="pair"><span>{{ name }}</span><b>{{ summary.scores[i].toFixed(6) }}</b></div>
        <div class="track" aria-hidden="true"><i :style="{width: summary.scores[i] / 7 * 100 + '%'}"></i></div>
      </div>
    </div>
    <label>查看组内的一次回答
      <select v-model.number="index">
        <option v-for="(row,i) in summary.rows" :key="row.question" :value="i">{{ i+1 }}. {{ row.question }}</option>
      </select>
    </label>
    <div class="answer" aria-live="polite" aria-atomic="true">
      <strong>{{ current.turn }} · {{ current.question }}</strong>
      <div>参考答案为「{{ current.reference }}」</div>
      <div class="hint">{{ current.missing ? '词表缺少「' + current.missing + '」' : '词表能写全这个答案' }}</div>
      <div class="ids">目标编号 {{ current.targets.join(' · ') }}</div>
      <div class="hint">1 表示未知字符，285 表示结束。</div>
      <div v-for="(model,i) in current.models" :key="i" class="output">
        <div class="hint"><span>{{ names[i] }}</span> · <span>{{ model.stop ? '已结束' : '未等到结束符' }}</span></div>
        <b>{{ model.text || '〈空〉' }}</b>
      </div>
    </div>
    <div class="hint">生成时每步取分数最高的词。双轮的第二问接在第一轮参考答案之后。这里的 12 次回答，三个模型都没有一次与参考原文完全匹配。</div>
  </section>
</template>

<style scoped>
.sft-answers {
  border: 1px solid var(--vp-c-divider);
  border-radius: 14px;
  background: var(--vp-c-bg-soft);
  margin: 1.4em 0;
  padding: clamp(12px, 3vw, 22px);
  line-height: 1.55;
  overflow-wrap: anywhere;
}
.choices { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,12em),1fr)); gap: .6em; }
label { display: block; font-weight: 600; min-width: 0; }
select {
  display: block;
  margin-top: .3em;
  width: 100%;
  color: var(--vp-c-text-1);
  font: inherit;
  min-height: 44px;
  appearance: auto;
  background: var(--vp-c-bg);
  border: 1px solid var(--vp-c-divider);
  border-radius: 6px;
  padding: .4em;
}
select:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.scores, .answer { background: var(--vp-c-bg); border-radius: 10px; margin: .85em 0; padding: .75em; }
.hint { color: var(--vp-c-text-2); font-size: .91em; }
.score { margin-top: .6em; }
.pair { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; column-gap: .5em; }
.pair b { font-variant-numeric: tabular-nums; color: var(--vp-c-brand-1); }
.track { margin-top: .2em; height: .32em; background: var(--vp-c-default-soft); border-radius: .2em; }
.track i { display: block; height: 100%; background: var(--vp-c-brand-1); border-radius: inherit; }
.output { border-top: 1px solid var(--vp-c-divider); padding-top: .55em; margin-top: .55em; }
.ids { margin-top: .35em; font-variant-numeric: tabular-nums; }
.scores strong span, .output .hint span { white-space: nowrap; }
.answer strong { display: block; text-wrap: balance; }
@media (max-width: 420px) {
  .pair { display: grid; justify-content: stretch; line-height: 1.4; }
  .pair b { justify-self: end; }
}
</style>
