<script setup>
import { computed, ref } from 'vue'
import { greedyDecision } from '../utils/greedy-rounding.mjs'

const higher = ref(6)
const temperature = ref(4)
const bits = ref(16)
const result = computed(() => greedyDecision(higher.value, temperature.value, bits.value))
const decision = id => id === 6 ? '选 6，遇到 EOS，停止' : '选 1，接上“学”，继续'
const explanation = computed(() => {
  if (higher.value === null) return '两个分数一开始就相等。按编号先后，选 1。'
  if (result.value.kept.length === 1) return '两项概率仍能分开，较高的分数对应较大的概率。'
  if (higher.value === 6) return '保存后出现并列。编号 1 在前，于是原本该停的地方又写了一个字。'
  return '保存后出现并列。这次编号 1 原本就领先，只看选出的字会漏掉这次变化。'
})
</script>

<template>
  <section class="greedy-demo" aria-label="比较分数和保存后的概率">
    <div class="buttons">
      <div role="group" aria-label="原始分数">
        <span>谁的分数高</span>
        <button v-for="item in [{n:6,label:'EOS'},{n:1,label:'学'},{n:null,label:'同分'}]"
          :key="item.label" type="button" :aria-pressed="higher === item.n" @click="higher = item.n">{{ item.label }}</button>
      </div>
      <div role="group" aria-label="温度">
        <span>温度</span>
        <button v-for="n in [1,4]" :key="n" type="button"
          :aria-pressed="temperature === n" @click="temperature = n">{{ n }}</button>
      </div>
      <div role="group" aria-label="保存概率">
        <span>保存概率</span>
        <button v-for="n in [16,32]" :key="n" type="button"
          :aria-pressed="bits === n" @click="bits = n">FP{{ n }}</button>
      </div>
    </div>
    <div class="values">
      <div v-for="(item,i) in ['1 · 学','6 · EOS']" :key="item" class="candidate">
        <strong>{{ item }}</strong>
        <dl>
          <dt>除以温度后</dt>
          <dd>{{ result.scores[i] ? '1 / ' + 1024 * temperature : '0' }}</dd>
          <dt>舍入前约为</dt>
          <dd>{{ result.reference[i].toFixed(8) }}</dd>
          <dt>保存后</dt>
          <dd class="saved">{{ result.saved[i] }}</dd>
        </dl>
      </div>
    </div>
    <div class="outcome" role="status" aria-atomic="true">
      <div><b>比较分数</b><span>{{ decision(result.scoreID) }}</span></div>
      <div><b>比较保存值</b><span>{{ decision(result.savedID) }}</span></div>
      <div class="reason">{{ explanation }}</div>
    </div>
  </section>
</template>

<style scoped>
.greedy-demo {
  --accent: #12604f;
  --wash: #e7f3ed;
  margin: 1.25em 0;
  font-size: .94em;
  font-variant-numeric: tabular-nums;
  color: var(--vp-c-text-1);
  border: 1px solid var(--vp-c-divider);
  border-radius: .65em;
  overflow-wrap: anywhere;
  container-type: inline-size;
  line-height: 1.55;
}
.dark .greedy-demo { --accent: #89e5cb; --wash: #173831; }
.buttons, .outcome { padding: .9em 1em; }
.buttons, .buttons [role=group] { display: flex; flex-wrap: wrap; gap: .4em; align-items: center; }
.buttons { flex-direction: column; align-items: stretch; gap: .55em; }
.buttons span { min-width: 6.5em; }
button { font: inherit; cursor: pointer; min-width: 2.8em; min-height: 2.55em; padding: .2em .7em; border: 1px solid var(--vp-c-divider); border-radius: .4em; }
button:hover { border-color: var(--accent); }
button[aria-pressed=true] { color: var(--vp-c-bg); background: var(--accent); font-weight: 650; }
button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.values { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); border-top: 1px solid var(--vp-c-divider); }
.candidate { padding: .85em 1em; }
.candidate + .candidate { border-left: 1px solid var(--vp-c-divider); }
.greedy-demo dl { margin: .25em 0 0; }
.greedy-demo dt { color: var(--vp-c-text-2); font-size: .9em; font-weight: normal; margin: .5em 0 0; }
.greedy-demo dd { margin: 0; padding: 0; }
.saved, b { font-weight: 650; color: var(--accent); }
.outcome { background: var(--wash); border-radius: 0 0 .65em .65em; }
.outcome div + div { margin-top: .35em; }
.outcome b { display: inline-block; min-width: 6.5em; }
.reason { padding-top: .6em; border-top: 1px solid var(--vp-c-divider); }
@container (max-width: 25em) {
  .values { grid-template-columns: minmax(0,1fr); }
  .candidate + .candidate { border-left: 0; border-top: 1px solid var(--vp-c-divider); }
  .buttons, .outcome, .candidate { padding: .75em; }
  .buttons span, .outcome b { flex-basis: 100%; display: block; }
  .buttons button { padding-inline: .43em; min-width: 2.45em; }
}
</style>
