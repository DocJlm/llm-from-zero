<script setup>
import { computed, ref } from 'vue'
import { pilotBudget, proportion } from '../utils/pilot-budget.mjs'
const total = ref(8)
const swapped = ref(false)
const routes = computed(() => [
  { name: '直接平分', ...pilotBudget(total.value, 'even') },
  { name: '先试探再分', ...pilotBudget(total.value, swapped.value ? 'swapped' : 'hint') }
])
</script>

<template>
  <section class="study pilot-budget" aria-label="两道题平分和先试探的预算比较">
    <div class="tools">
      <label>总预算
        <select v-model.number="total">
          <option v-for="n in [8,6]" :key="n" :value="n">{{ n }} 槽</option>
        </select>
      </label>
      <button type="button" :aria-pressed="swapped" @click="swapped = !swapped">
        {{ swapped ? '还原提示' : '对调提示' }}
      </button>
    </div>
    <div role="status" aria-atomic="true">
      <p class="quiet">提示较高的一题只分一槽。卡片题 {{ swapped ? '0.2' : '0.9' }}，桌数题 {{ swapped ? '0.9' : '0.2' }}。</p>
      <div class="pair">
        <div v-for="r in routes" :key="r.name" class="route">
          <strong>{{ r.name }}</strong>
          <div class="slots" :style="{gridTemplateColumns: 'repeat(' + total + ', 1fr)'}" aria-hidden="true">
            <i v-for="i in r.pilots" :key="'p'+i">探</i>
            <i v-for="i in r.cards" :key="'c'+i" class="cards">卡</i>
            <i v-for="i in r.tables" :key="'t'+i" class="tables">桌</i>
          </div>
          <div class="kv">试探用掉<b>{{ r.pilots }} 槽</b></div>
          <div class="kv">卡片题<b>{{ r.cards }} 槽</b></div>
          <div class="kv">桌数题<b>{{ r.tables }} 槽</b></div>
          <div class="kv">卡片选对<b>{{ proportion(r.cardWins,6) }}</b></div>
          <div class="kv">桌数选对<b>{{ proportion(r.tableWins,6) }}</b></div>
          <div class="kv average">两题平均<b>{{ proportion(r.wins,12) }}</b></div>
        </div>
      </div>
      <p class="quiet">每格是一份生成。试探另做两次提示评分，试探的回答不参与选答。</p>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools select,.tools button { min-height:44px; }
.pair { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.85em; }
.route { padding:.7em; background:var(--tint); border-radius:.5em; }
.slots { display:grid; gap:2px; margin:.45em 0; }
.slots i { font-size:.88em; font-style:normal; text-align:center; background:var(--vp-c-bg); border-bottom:3px dotted currentColor; }
.slots .cards { color:var(--mark); border-bottom-style:solid; }
.slots .tables { color:var(--alt); border-bottom-style:double; }
.average { margin-top:.4em; padding-top:.4em; border-top:1px solid var(--vp-c-divider); color:var(--mark); }
@container (max-width:32em) {
  .pair { grid-template-columns:minmax(0,1fr); }
}
@container (max-width:13em) {
  .route { padding:.45em; }
  .slots { font-size:.9em; }
}
</style>
