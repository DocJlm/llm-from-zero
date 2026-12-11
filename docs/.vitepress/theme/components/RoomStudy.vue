<script setup>
import { computed, ref } from 'vue'
import study from '../data/room-study.json'

defineProps({ mode: { type: String, required: true } })
const titles = { answer: '逐题核对原始回答', bounds: '试算未交付位置', time: '分解一次采集用时' }
const labels = { '00': '两段', '10': '四段', '01': '两段加依据', '11': '四段加依据', X0: '换校区', X1: '换校区加依据' }
const codes = ['00', '10', '01', '11', 'X0', 'X1']
const index = ref(0)
const code = ref('11')
const row = computed(() => study.rows[index.value])
const cell = computed(() => row.value.cells[code.value])
const minus = ref(0)
const plus = ref(0)
const missing = key => study.rows.filter(r => !r.cells[key].delivered).map(r => r.id)
const m01 = missing('01')
const m11 = missing('11')
const observed = study.rows.reduce((n, { cells: c }) =>
  n + c['11'].first - c['01'].first - c['10'].first + c['00'].first, 0)
const net = computed(() => observed + plus.value - minus.value)
const phase = ref('confirmation')
const time = computed(() => study.times[phase.value])
const sections = [['ready', '启动至就绪'], ['attempts', '逐条请求合计'], ['other', '其余时间']]
</script>

<template>
  <section class="room-study" :aria-label="titles[mode]" :data-study="mode">
    <template v-if="mode === 'answer'">
      <div class="top">
        <label>确认题
          <select v-model.number="index">
            <option v-for="(r,i) in study.rows" :key="r.id" :value="i">{{ r.id }} · 表 {{ r.table }}</option>
          </select>
        </label>
        <strong>{{ row.question }}</strong>
      </div>
      <div class="choices" role="group" aria-label="查看哪次回答">
        <button v-for="k in codes" :key="k" type="button" :aria-pressed="k === code" @click="code=k">
          <b>{{ k }}</b> {{ labels[k] }}
          <span>{{ row.cells[k].delivered ? '首行 ' + row.cells[k].first + ' 分' : '触顶 · 0 分' }}</span>
        </button>
      </div>
      <div aria-live="polite">
        <div class="source">
          <div v-for="(text,i) in cell.passages" :key="i" :class="{ correct: i + 1 === row.cite }">{{ text }}</div>
        </div>
        <p>第一行只写所问的三位数字，不写单位或说明。{{ cell.task }}</p>
        <div class="line"><b>原回答</b><span>{{ cell.count }} 个输出词元 · {{ cell.delivered ? '正常结束' : '达到上限' }}</span></div>
        <div class="raw">{{ cell.text }}</div>
        <div class="line score"><b>第 {{ row.cite }} 段 · 答案 {{ row.key }}</b><strong>首行 {{ cell.first }} 分 · 整份 {{ cell.full }} 分</strong></div>
      </div>
    </template>
    <template v-else-if="mode === 'bounds'">
      <div class="pair">
        <label>01 格假设答对几题
          <select v-model.number="minus"><option v-for="i in m01.length+1" :key="i" :value="i-1">{{ i-1 }} / {{ m01.length }}</option></select>
          <span>{{ m01.join('、') }}</span>
        </label>
        <label>11 格假设答对几题
          <select v-model.number="plus"><option v-for="i in m11.length+1" :key="i" :value="i-1">{{ i-1 }} / {{ m11.length }}</option></select>
          <span>{{ m11.join('、') }}</span>
        </label>
      </div>
      <div aria-live="polite" class="formula">
        <div>按题等权，原记录为 {{ observed }}/12</div>
        <strong>假设值 ({{ observed }} − {{ minus }} + {{ plus }}) / 12 = {{ net }}/12</strong>
        <div class="ticks" aria-hidden="true"><i v-for="n in observed+m11.length" :key="n" :class="{ on: n <= net, extra: n > 12 }"></i></div>
        <div class="line"><span>0</span><span>每小格代表 1/12</span><span>14/12</span></div>
      </div>
      <button type="button" @click="minus=0; plus=0">恢复全部记零</button>
    </template>
    <template v-else>
      <label>查看哪个时间窗
        <select v-model="phase">
          <option value="development">开发轮 · 12 次</option>
          <option value="confirmation">确认轮 · 72 次</option>
        </select>
      </label>
      <div aria-live="polite">
        <div class="line score"><strong>整个窗口</strong><strong>{{ time.window.toFixed(3) }} 秒</strong></div>
        <div class="bar" aria-hidden="true">
          <i v-for="[key] in sections" :key="key" :style="{ width: 100*time[key]/time.window + '%' }"></i>
        </div>
        <div v-for="[key,label] in sections" :key="key" class="line part">
          <span>{{ label }}</span><b>{{ time[key].toFixed(3) }} 秒</b>
        </div>
        <p>“其余时间”用整窗减去前两项，包括存盘、请求之间的间隔和关停等。各项独立四舍五入。</p>
      </div>
    </template>
  </section>
</template>

<style scoped>
.room-study {
  --ink:#00695e; --amber:#9c4709;
  container-type:inline-size; margin:1.5em 0; padding:1.1em 0;
  border-block:2px solid var(--vp-c-divider); font-variant-numeric:tabular-nums;
  line-height:1.55; overflow-wrap:anywhere;
}
.dark .room-study { --ink:#70e0c8; --amber:#ffbd79; }
.top,.line { display:flex; align-items:center; flex-wrap:wrap; gap:.5em 1em; justify-content:space-between; }
.top { justify-content:flex-start; }
label { display:grid; gap:.35em; font-weight:600; min-width:0; }
button,select {
  border:1px solid var(--vp-c-divider); background:var(--vp-c-bg); color:inherit;
  font:inherit; padding:.45em .65em; min-width:0; min-height:44px; border-radius:5px;
}
select { appearance:auto; width:100%; max-width:100%; }
button { cursor:pointer; }
button:hover,button[aria-pressed="true"] { border-color:var(--ink); color:var(--ink); }
button[aria-pressed="true"] { box-shadow:inset 0 -3px var(--ink); background:color-mix(in srgb,var(--ink) 7%,var(--vp-c-bg)); }
button:focus-visible,select:focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px; }
.choices,.pair { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.55em; margin:1em 0; }
.choices button { font-size:.93em; padding-inline:.3em; }
.pair { grid-template-columns:repeat(2,minmax(0,1fr)); margin-top:0; gap:1em; }
label span,button span { font-size:.9em; display:block; font-weight:400; color:var(--vp-c-text-2); }
.source,.raw,.formula { background:var(--vp-c-bg-soft); padding:.7em; border-radius:4px; }
.source div { padding:.18em 0; font-size:.94em; }
.correct,.score strong,.formula strong { color:var(--ink); font-weight:650; }
.raw { white-space:pre-wrap; font-family:var(--vp-font-family-mono); margin:.35em 0; border-left:3px solid var(--amber); }
.score { margin-top:1em; }
.formula { margin-bottom:.9em; }
.formula strong { display:block; margin-top:.45em; }
.ticks,.bar { display:flex; height:1em; margin:.8em 0; }
.ticks { gap:2px; }
.ticks i { flex:1; background:var(--vp-c-divider); }
.ticks .on,.bar i { background:var(--ink); }
.ticks .on.extra,.bar i:first-child { background:var(--amber); }
.bar i:last-child { background:var(--vp-c-text-2); }
.part { border-bottom:1px solid var(--vp-c-divider); padding-block:.35em; }
.room-study p { line-height:1.6; margin:.85em 0; }
@container (max-width: 32em) {
  .choices { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .pair { grid-template-columns:minmax(0,1fr); }
  .top label { width:100%; }
}
</style>
