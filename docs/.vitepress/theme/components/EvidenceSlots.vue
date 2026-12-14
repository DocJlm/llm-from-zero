<script setup>
import { computed, ref } from 'vue'
import { evidenceSlots } from '../utils/evidence-slots.mjs'

const third = ref('D')
const rows = computed(() => evidenceSlots(third.value))
const names = { A: 'A', A_copy: 'A 的副本', B: 'B', D: 'D' }
</script>

<template>
  <section class="study slots" aria-label="先截取还是先去重">
    <strong>只换第三名，能多找到一份依据吗？</strong>
    <div class="choices" role="group" aria-label="选择检索第三名">
      <button type="button" :aria-pressed="third==='D'" @click="third='D'">D · 无关记录</button>
      <button type="button" :aria-pressed="third==='B'" @click="third='B'">B · 另一份依据</button>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <div class="row" v-for="row in rows" :key="row.label">
        <span>{{ row.label }}</span>
        <div class="cards">
          <span v-for="id in row.ids" :key="id" :class="{miss:id==='D'}">{{ names[id] }}</span>
          <span v-if="row.ids.length < 2" class="empty">空位</span>
        </div>
        <b>找回 {{ row.fraction }}</b>
      </div>
      <div class="result" v-if="third==='D'">
        H08 原榜里没有 B。补进 D 能填满两个位置，仍然只找回了 A 这一组依据。
      </div>
      <div class="result" v-else>
        换成 B 后，先取两条会把 B 挡在门外。先去重就能留下 A 和 B，两组依据都在。
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.slots { --mark:#156655; --hit:#e3f4ed; }
.dark .slots { --mark:#9ce6cc; --hit:#173e34; }
.slots > strong { display:block; text-wrap:balance; }
.choices,.cards { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.45em; }
.choices { margin:.8em 0 1em; }
.choices button { min-height:2.8em; }
.choices button[aria-pressed=true] { background:var(--mark); color:var(--vp-c-bg); border-color:var(--mark); }
.row { display:grid; grid-template-columns:11em 1fr 6em; gap:.5em; align-items:center; padding:.55em 0; border-top:1px solid var(--vp-c-divider); }
.row b { text-align:right; white-space:nowrap; }
.cards span { padding:.2em; border:1px solid transparent; border-radius:.35em; text-align:center; background:var(--hit); color:var(--mark); font-weight:600; }
.cards .empty { border:1px dashed currentColor; background:transparent; color:var(--vp-c-text-2); font-weight:400; }
.cards .miss { color:var(--alt); border-color:currentColor; background:transparent; }
@container (max-width:36em) {
  .row { grid-template-columns:1fr auto; }
  .cards { grid-column:1/-1; grid-row:2; }
}
@container (max-width:21em) {
  .choices { grid-template-columns:1fr; }
}
</style>
