<script setup>
import { computed, ref } from 'vue'
import record from '../data/project-walk.json'

defineProps({ mode: { type: String, required: true } })
const titles = { steps: '读回两处检查点', groups: '对齐同一事实的两种问法', coverage: '哪些题缺了段落', review: '同一份答卷的五种写法' }
const step = ref(1)
const snapshot = computed(() => record.steps.snapshots[step.value])
const tags = { schema: '结构', identity: '配置身份', model: '模型', optimizer: '优化器', completed_updates: '完成步数',
  target_presentations: '目标呈现数', history: '训练历史', validation: '验证记录', ranks: '各进程状态' }
const rule = ref('each')
const focus = ref('g000')
const totals = computed(() => {
  const cells = [0, 0, 0, 0]
  for (const { a, b } of Object.values(record.groups)) {
    const merge = rule.value === 'any' ? Math.max : Math.min
    const rows = rule.value === 'each' ? [a, b] : [[merge(a[0], b[0]), merge(a[1], b[1])]]
    for (const [before, after] of rows) cells[before * 2 + after]++
  }
  return cells
})
const part = ref('all')
const packets = computed(() => Object.entries(record.coverage.questions).filter(([, r]) =>
  (part.value === 'all' || part.value === r.split) && (!r.atomic.every(Boolean) || !r.adjacent.every(Boolean))))
const policies = ['atomic', 'adjacent']
const metrics = computed(() => record.coverage.totals[part.value])
const choice = ref(0)
const answer = computed(() => record.review.variants[choice.value])
const outcomes = { not_ended: '未正常结束', format_error: '格式错误', unsupported_answer: '无依据作答', correct: '正确报告不足' }
</script>

<template>
  <section class="project-walk" :aria-label="titles[mode]" :data-project="mode">
    <template v-if="mode === 'steps'">
      <div class="switch" role="group" aria-label="选择检查点">
        <button v-for="(state,i) in record.steps.snapshots" :key="state.step" type="button" :aria-pressed="i===step" @click="step=i">第 {{ state.step }} 步</button>
      </div>
      <div aria-live="polite">
        <div class="line"><b>文件 SHA-256 的前十二位</b><strong :class="{ warn: !snapshot.same_file }">{{ snapshot.same_file ? '全长摘要相同' : '全长摘要不同' }}</strong></div>
        <div class="duo">
          <div v-for="(h,i) in [snapshot.left,snapshot.right]" :key="i">
            <span>{{ i ? (step ? '从第 2 步接续' : '只跑前两步') : '连续训练' }}</span>
            <b class="mono">{{ h.slice(0,12) }}</b>
          </div>
        </div>
        <div class="line"><b>读回状态</b><strong>{{ snapshot.equal_fields.length }} 项相同</strong></div>
        <div class="fields"><span v-for="key in snapshot.equal_fields" :key="key">{{ tags[key] }}</span></div>
        <p v-if="step" class="note">对象描述从 {{ snapshot.different['archive/data.pkl'][0] }} 字节变成 {{ snapshot.different['archive/data.pkl'][1] }} 字节，序列化标识也不同。68 份张量存储逐一相同。</p>
        <p v-else class="note">两份文件中 74 个同名成员的内容逐一相同。切到第 4 步再看一次。</p>
      </div>
    </template>

    <template v-else-if="mode === 'groups'">
      <div class="controls">
        <label>查看哪件事实
          <select v-model="focus"><option v-for="(_,key) in record.groups" :key="key" :value="key">{{ key }}</option></select>
        </label>
        <label>整批怎么计分
          <select v-model="rule">
            <option value="each">按题分别计</option><option value="any">至少一种对</option><option value="both">两种都对</option>
          </select>
        </label>
      </div>
      <div aria-live="polite">
        <div class="grid header"><b>{{ focus }}</b><span>原模型</span><span>适配后</span></div>
        <div v-for="(pair,key) in record.groups[focus]" :key="key" class="grid example">
          <b>问法 {{ key }}</b>
          <strong v-for="(value,i) in pair" :key="i" :class="{ muted: !value }">{{ value ? '答对' : '答错' }}</strong>
        </div>
        <div class="line"><b>全部 {{ rule === 'each' ? '24 道题' : '12 件事实' }}</b><strong>{{ totals[3]+totals[2] }} → {{ totals[3]+totals[1] }}</strong></div>
        <div class="counts">
          <div v-for="(word,i) in ['保留','失去','新增','都没对']" :key="word">
            <span>{{ word }}</span><b>{{ totals[3-i] }}</b>
          </div>
        </div>
        <p class="note">原来答对的里面，保留了 {{ totals[3] }} 个。{{ totals[3]+totals[2] ? '保持率为 '+totals[3]+'/'+(totals[3]+totals[2])+'。' : '原来答对的数量为零，保持率无定义。' }}</p>
      </div>
    </template>

    <template v-else-if="mode === 'coverage'">
      <div class="switch" role="group" aria-label="选择题目范围">
        <button v-for="(label,key) in { all:'全部', development:'开发', confirmation:'确认' }" :key="key" type="button" :aria-pressed="key===part" @click="part=key">{{ label }}</button>
      </div>
      <div aria-live="polite">
        <div class="grid header"><b>比较题</b><span>只取命中</span><span>带相邻段</span></div>
        <div v-for="[id,row] in packets" :key="id" class="grid example">
          <b>{{ id.slice(0,3) }}</b>
          <div v-for="policy in policies" :key="policy" class="dots">
            <span v-for="(ok,i) in row[policy]" :key="i" :class="{ absent: !ok }" :title="row.required[i]">{{ ok ? '有' : '缺' }}</span>
          </div>
        </div>
        <div class="grid summary"><b>缺段总次</b><strong v-for="k in policies" :key="k">{{ metrics[k].missing }}</strong></div>
        <div class="grid summary"><b>完整题数</b><strong v-for="k in policies" :key="k">{{ metrics[k].complete }}/{{ metrics[k].n }}</strong></div>
        <p class="note">上面只画至少有一边缺段的比较题。另有 {{ metrics.atomic.n - packets.length }} 题两边都收齐，已计入完整题数。每行从左到右对应同一份必需段落清单。</p>
      </div>
    </template>

    <template v-else>
      <label>替换 g003 的一份回答，其余 15 份不动
        <select v-model.number="choice"><option v-for="(r,i) in record.review.variants" :key="i" :value="i">{{ r.label }}</option></select>
      </label>
      <div aria-live="polite">
        <div class="line"><b>{{ answer.hypothetical ? '手写假设' : '模型存档' }}</b><span>{{ answer.ended ? '正常结束' : '未正常结束' }}</span></div>
        <div class="raw mono">{{ answer.text }}</div>
        <div class="line"><b>这一份的归类</b><strong :class="{ warn: answer.outcome !== 'correct' }">{{ outcomes[answer.outcome] }}</strong></div>
        <div class="counts">
          <div v-for="(label,key) in outcomes" :key="key" :class="{ chosen: key===answer.outcome }">
            <span>{{ label }}</span><b>{{ answer.counts[key] }}</b>
          </div>
        </div>
        <p class="note">这 16 份中，无依据作答 {{ answer.counts.unsupported_answer }}/16，正确报告不足 {{ answer.counts.correct }}/16。{{ answer.hypothetical ? '只核评分规则，恢复原回答可查看实际结果。' : '所有回答都在结束或格式检查时失分。' }}</p>
      </div>
    </template>
  </section>
</template>

<style scoped>
.project-walk {
  --ink: #00695e;
  --rust: #91440c;
  --paper: var(--vp-c-bg-soft);
  container-type:inline-size;
  font-variant-numeric:tabular-nums;
  line-height:1.6;
  border-block:2px solid var(--vp-c-divider);
  margin:1.5em 0;
  padding:1.15em 0;
  overflow-wrap:anywhere;
}
.dark .project-walk { --ink:#7de0cb; --rust:#ffc084; }
.project-walk .mono { font-family:var(--vp-font-family-mono); font-size:.95em; }
.switch,.counts,.controls,.duo,.fields,.grid,.dots { display:grid; gap:.55em; align-items:stretch; }
.switch { grid-auto-flow:column; grid-auto-columns:minmax(0,1fr); margin-bottom:.9em; }
button,select {
  border:1px solid var(--vp-c-divider); color:inherit; background:var(--vp-c-bg);
  min-width:0; border-radius:4px; font:inherit; cursor:pointer; padding:.4em; min-height:44px;
}
button:hover,button[aria-pressed="true"] { border-color:var(--ink); color:var(--ink); }
button[aria-pressed="true"] { box-shadow:inset 0 -3px currentColor; font-weight:650; background:color-mix(in srgb,currentColor 7%,var(--vp-c-bg)); }
button:focus-visible,select:focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px; }
label { font-weight:600; display:grid; gap:.3em; min-width:0; }
select { appearance:auto; width:100%; font-weight:500; }
.controls,.duo { grid-template-columns:repeat(2,minmax(0,1fr)); margin-bottom:1em; }
.line { display:flex; gap:.2em 1em; flex-wrap:wrap; align-items:baseline; justify-content:space-between; margin:1em 0 .5em; }
.duo div,.counts div { display:grid; padding:.5em .65em; background:var(--paper); }
strong { color:var(--ink); }
.warn { color:var(--rust); }
.fields,.grid,.dots { grid-template-columns:repeat(3,minmax(0,1fr)); }
.fields span { color:var(--ink); background:color-mix(in srgb,currentColor 8%,var(--vp-c-bg)); text-align:center; padding:.35em; }
.grid { align-items:center; padding:.56em 0; border-bottom:1px solid var(--vp-c-divider); grid-template-columns:.85fr 1fr 1fr; }
.grid > :not(:first-child) { text-align:center; }
.grid.header { border-bottom:2px solid var(--vp-c-text-2); }
.grid.summary { background:var(--paper); }
.summary b { padding-left:.32em; }
.muted,.header span { color:var(--vp-c-text-2); font-weight:500; }
.counts { grid-template-columns:repeat(4,minmax(0,1fr)); }
.counts div { text-align:center; padding:.55em .25em; border-top:2px solid var(--vp-c-divider); }
.counts span { color:var(--vp-c-text-2); font-size:.9em; }
.counts b { font-size:1.42em; }
.counts .chosen { border-color:var(--ink); color:var(--ink); }
.dots { gap:.18em; }
.dots span { background:color-mix(in srgb,var(--ink) 10%,var(--vp-c-bg)); color:var(--ink); padding:.22em 0; }
.dots .absent { background:color-mix(in srgb,var(--rust) 12%,var(--vp-c-bg)); color:var(--rust); font-weight:650; }
.project-walk .note { border-left:3px solid var(--ink); padding-left:.8em; margin:1em 0 0; font-size:.95em; }
.raw { background:var(--paper); white-space:pre-wrap; padding:.7em; }
@container (max-width: 32em) {
  .counts,.fields { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .controls,.duo { grid-template-columns:minmax(0,1fr); }
  .grid { gap:.25em; font-size:.9em; }
}
</style>
