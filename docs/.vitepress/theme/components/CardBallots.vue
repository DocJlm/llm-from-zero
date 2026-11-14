<script setup>
import { computed, ref, watch } from 'vue'
import cards from '../../../../labs/180-card-ballots/cards.json'

const k = ref(3)
const rule = ref('vote')
const cardIndex = ref(0)
const groupIndex = ref(0)
const positions = computed(() => {
  const result = []
  function choose(start, selected) {
    if (selected.length === k.value) {
      result.push(selected)
      return
    }
    for (let i = start; i <= cards[0].ordered_labels.length - k.value + selected.length; i++) {
      choose(i + 1, [...selected, i])
    }
  }
  choose(0, [])
  return result
})
watch(k, () => { groupIndex.value = 0 })

function submit(labels) {
  const responses = labels.filter(v => v !== null)
  if (!responses.length) return null
  if (rule.value === 'first') return responses[0]
  const counts = new Map()
  for (const v of responses) counts.set(v, (counts.get(v) ?? 0) + 1)
  return responses.reduce((a,b) => counts.get(b) > counts.get(a) ? b : a)
}

function fraction(n,d) {
  let a = n, b = d
  while (b) [a,b] = [b,a % b]
  return d === a ? String(n/a) : (n/a) + '/' + (d/a)
}

const summaries = computed(() => cards.map(card => {
  const groups = positions.value.map(slots => {
    const labels = slots.map(i => card.ordered_labels[i])
    const chosen = submit(labels)
    return {labels, chosen, hit:labels.includes(card.printed_label), success:chosen === card.printed_label}
  })
  return {groups, single:card.ordered_labels.filter(x => x === card.printed_label).length,
    covered:groups.filter(g => g.hit).length, correct:groups.filter(g => g.success).length,
    blank:groups.filter(g => g.chosen === null).length}
}))
const current = computed(() => summaries.value[cardIndex.value])
const group = computed(() => current.value.groups[groupIndex.value])
const card = computed(() => cards[cardIndex.value])
const fields = [{key:'single',name:'均匀抽一张签答对'}, {key:'covered',name:'抽到的签至少有一张对'}, {key:'correct',name:'按规则交出的答案对'}]
function denominator(key) {
  return key === 'single' ? card.value.ordered_labels.length : positions.value.length
}
function macro(key) {
  const total = summaries.value.reduce((n,r) => n+r[key],0)
  return fraction(total,cards.length*denominator(key))
}
const label = value => value ?? '空'
const showSlots = indexes => indexes.map(i => i+1).join('、')
</script>

<template>
  <section class="ballot-lab" aria-label="展牌答签实验">
    <div class="ballot-options">
      <label>每次抽几张签<select v-model.number="k"><option v-for="n in 5" :key="n" :value="n">{{ n }}</option></select></label>
      <label>怎样交卷<select v-model="rule"><option value="vote">票数最多，平票取最早</option><option value="first">最早的非空答案</option></select></label>
      <label>查看哪张展牌<select v-model.number="cardIndex"><option v-for="(item,i) in cards" :value="i" :key="item.card">{{ item.card }}</option></select></label>
    </div>
    <p class="ballot-record">牌面是{{ card.printed_label }}。五个登记槽依次为{{ card.ordered_labels.map(label).join('、') }}。</p>
    <label class="ballot-pick">检查哪组登记槽<select v-model.number="groupIndex"><option v-for="(slots,i) in positions" :key="slots.join('-')" :value="i">{{ showSlots(slots) }}</option></select></label>
    <p class="ballot-draw" aria-live="polite">抽到{{ group.labels.map(label).join('、') }}，{{ group.hit ? '含有正确签' : '没有正确签' }}。交卷为{{ label(group.chosen) }}，{{ group.success ? '得 1 分' : '得 0 分' }}。</p>
    <table class="ballot-rates"><caption>枚举所有等可能抽法的得分</caption>
      <thead><tr><th scope="col">计分方法</th><th scope="col">这张展牌</th><th scope="col">六张牌等权</th></tr></thead>
      <tbody><tr v-for="field in fields" :key="field.key"><th scope="row">{{ field.name }}</th>
        <td>{{ fraction(current[field.key],denominator(field.key)) }}</td><td>{{ macro(field.key) }}</td></tr></tbody>
    </table>
    <details><summary>展开这张牌的原始计数</summary>
      <p class="ballot-totals">共 {{ positions.length }} 种抽法，{{ current.covered }} 种含正确签，{{ current.correct }} 种交对，{{ current.blank }} 种全空。</p>
    </details>
  </section>
</template>

<style scoped>
.ballot-lab { padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .55rem; }
.ballot-options { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,11rem),1fr)); gap: .65rem; }
.ballot-lab label { display: grid; gap: .22rem; }
.ballot-lab select { font: inherit; color: inherit; background: var(--vp-c-bg); border: 1px solid var(--vp-c-divider); border-radius: .3rem; padding: .22em; width: 100%; }
.ballot-draw { font-weight: 600; }
.ballot-lab .ballot-rates { display: table; width: 100%; }
.ballot-rates :is(td,th) { padding: .3em; }
.ballot-rates caption,.ballot-rates th { text-align: start; }
.ballot-rates td { font-variant-numeric: tabular-nums; white-space: nowrap; }
@media (max-width: 540px) {
  .ballot-lab .ballot-rates,.ballot-rates caption,.ballot-rates tbody,.ballot-rates tbody tr,.ballot-rates tbody th { display: block; }
  .ballot-rates thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .ballot-rates td { display: flex; justify-content: space-between; gap: .3em; }
  .ballot-rates td:nth-child(2)::before { content: '这张展牌'; }
  .ballot-rates td:nth-child(3)::before { content: '六张牌等权'; }
}
</style>
