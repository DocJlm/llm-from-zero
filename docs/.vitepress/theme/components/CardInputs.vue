<script setup>
import { computed, ref } from 'vue'
import { rows } from '../data/card-inputs.json'
import { compareRequests } from '../utils/card-inputs.mjs'

const card = ref('C01')
const version = ref('card-v1')
const results = computed(() => compareRequests(rows, card.value, version.value))
const lesson = computed(() => {
  if (card.value === 'C01' && version.value === 'card-v1')
    return '四行送出的值都一样。把卡号换成 C02，先看第一行有没有跟着变。'
  if (version.value === 'card-v1')
    return '第一行和第三行读到了 C01。查卡成功了，可你刚填的是 C02。第二行和第四行把新卡号交给了应用，应用拒绝读取。'
  if (card.value === 'C01')
    return '第一行和第二行还在查旧版。另两行送出了新版本，应用在查卡前就拒绝了。没有查过，不能由此断定新版存不存在。'
  return '第二行和第四行都先报卡号越界。看它们送出的版本，只有第四行传入了新版。把卡号改回 C01，单独看版本的影响。'
})
</script>

<template>
  <section class="branch-lab card-inputs" aria-label="改动查卡请求" data-card-inputs>
    <header><span>Lab86 · 查卡对照</span>任务只准查 C01 的 card-v1</header>
    <div class="switches">
      <div role="group" aria-label="想查的卡号">
        <span>卡号</span>
        <button v-for="id in ['C01', 'C02']" :key="id" type="button"
          :aria-pressed="card === id" @click="card = id">{{ id }}</button>
      </div>
      <div role="group" aria-label="想查的版本">
        <span>版本</span>
        <button v-for="v in ['card-v1', 'card-v2']" :key="v" type="button"
          :aria-pressed="version === v" @click="version = v">{{ v }}</button>
      </div>
    </div>
    <div class="slip">
      <div class="line caption"><span>参数来源</span><span>送出的提议</span><span>应用处理</span></div>
      <div v-for="r in results" :key="r.label" class="line record">
        <strong>{{ r.label }}</strong>
        <div class="pair">
          <span :class="{ stale: r.card_id !== card }">{{ r.card_id }}</span>
          <span :class="{ stale: r.version !== version }">{{ r.version }}</span>
          <small>{{ r.ignored.length ? r.ignored.join('、') + '未变' : '与填写值相同' }}</small>
        </div>
        <div class="outcome">{{ r.reason }}<small>查卡 {{ r.calls }} 次</small></div>
      </div>
    </div>
    <p class="explain" role="status" aria-atomic="true">{{ lesson }}</p>
    <details>
      <summary>核对原始返回码</summary>
      <div v-for="r in results" :key="r.label" class="inspect">
        <strong>{{ r.label }}</strong>
        <div><code>{{ r.code }}</code> · <code>{{ r.status }}</code><br>{{ r.source || '无来源记录' }}</div>
      </div>
    </details>
  </section>
</template>

<style scoped>
.card-inputs { container-type: inline-size; font-variant-numeric: tabular-nums; }
.switches, .switches > div { display: flex; align-items: center; flex-wrap: wrap; gap: .35rem; }
.switches { justify-content: space-between; margin: 1rem 0; gap: .65rem; }
.switches span { margin-right: .35rem; font-size: .9rem; }
.switches button { min-height: 44px; padding: .4rem .65rem; font-family: var(--vp-font-family-mono); }
.switches button[aria-pressed=true] { color: var(--vp-c-brand-1); font-weight: 700; box-shadow: inset 0 -3px var(--vp-c-brand-1); }
.slip { background: var(--vp-c-bg); border-block: 2px solid var(--vp-c-text-2); }
.line { display: grid; grid-template-columns: 1fr 1.45fr 1fr; align-items: center; gap: .45rem; padding: .75rem .85rem; font-size: .92rem; line-height: 1.55; }
.line + .line, .inspect + .inspect { border-top: 1px dashed var(--vp-c-divider); }
.caption { font-size: .8rem; color: var(--vp-c-text-2); padding-block: .55rem; }
.pair > span { font: .88rem var(--vp-font-family-mono); white-space: nowrap; }
.pair > span + span { margin-left: .45em; }
.stale { color: var(--vp-c-warning-1); font-weight: bold !important; border-bottom: 2px solid currentColor; }
.line small { display: block; color: var(--vp-c-text-2); margin-top: .25rem; font-size: .8rem; }
.explain { padding-left: .9rem; border-left: 3px solid var(--vp-c-brand-1); }
.card-inputs details { font-size: .88rem; }
.card-inputs summary { cursor: pointer; padding-block: .65rem; width: fit-content; }
.inspect { display: flex; flex-wrap: wrap; gap: .3rem 1rem; padding: .6rem 0; }
.inspect div, .inspect code { min-width: 0; white-space: normal; overflow-wrap: anywhere; }
@container (max-width: 29rem) {
  .switches > div { width: 100%; }
  .switches button { flex: 1; padding-inline: .2rem; }
  .line { padding: .65rem .25rem; font-size: .81rem; gap: .25rem; grid-template-columns: 1fr 1.5fr 1fr; }
  .line small, .pair > span { font-size: .75rem; }
  .pair > span + span { margin-left: .22em; }
}
</style>
