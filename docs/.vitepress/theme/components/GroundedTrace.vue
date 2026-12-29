<script setup>
import { computed, ref } from 'vue'
import { priors, paths, passages } from '../utils/grounded-trace.mjs'
import data from '../data/grounded-trace.json'

defineProps({ arithmetic:Boolean })
const prior = ref(0.6)
const same = ref(false)
const p = computed(() => paths(prior.value, same.value))
const choices = {
  F03:'引用定义', F04:'引用实测值', F01:'已完成', F02:'下次计划',
  F05:'没写次数', F06:'无关资料', F17:'两份冲突',
  F18:'回答一半', F19:'多写一项', F20:'第二处', F21:'第三处',
  F24:'重叠位置', F28:'上限 360', F29:'上限 359', F42:'提前截断', F51:'跨行引用'
}
const id = ref('F03')
const revealed = ref(false)
const row = computed(() => data[id.value])
const sources = computed(() => passages(row.value))
const support = ok => ok ? '支持' : '不支持'
const result = computed(() => {
  if (row.value.status === 'incomplete') return '完成事件是 length。即使文字像完整答案，也要先保留截断状态。'
  if (id.value === 'F29') return '这个包里没有 E03，不能借用另一个包的编号。'
  if (id.value === 'F21') return '原文只有两处“读数8”，找不到第三处。'
  return row.value.citations.length ? '引文位置核对通过，还要看原话能否证明结论。' : '没有待定位的引文。还要判断资料是否足够。'
})
</script>

<template>
  <section v-if="arithmetic" class="study paths" aria-label="两步概率算例">
    <strong>检索时给 A 多少权重？</strong>
    <div class="tools" role="group" aria-label="选择 A 的初始权重">
      <button type="button" v-for="n in priors" :key="n" :aria-pressed="prior===n" @click="prior=n">{{ n }}</button>
    </div>
    <label class="switch"><input type="checkbox" v-model="same">把 B 的第二步概率从 0.9 改成 0.1</label>
    <div role="status" aria-atomic="true">
      <div class="quiet">A 的权重沿着同一条序列怎样变？</div>
      <div class="prob" v-for="[label,key] in [['检索时','prior'],['已见 u','posterior'],['已见 u、v','responsibility']]" :key="key">
        <span>{{ label }}</span><span class="track"><i :style="{width:(100*p[key])+'%'}"></i></span>
        <b :data-value="key">{{ p[key] }}</b>
      </div>
      <div class="result">
        <div class="kv"><strong>Sequence</strong><b data-value="seq">{{ p.seq }}</b></div>
        <div>{{ p.prior }} × 0.8 × 0.1 + {{ p.other }} × 0.2 × {{ p.bv }}</div>
        <div>= {{ p.left }} + {{ p.right }}</div>
        <div class="quiet">已见 u，再出 v 的概率约为 <span data-value="conditional">{{ p.conditional }}</span>。</div>
      </div>
      <div class="result">
        <div class="kv"><strong>Token</strong><b data-value="token">{{ p.token }}</b></div>
        <div>{{ p.first }} × {{ p.second }}</div>
        <div class="quiet">第二步仍用初始权重，算得 {{ p.prior }} × 0.1 + {{ p.other }} × {{ p.bv }}。</div>
      </div>
      <div class="note">Sequence 负对数损失对 A 分数的导数约为 <b data-value="gradient">{{ p.gradient }}</b>。这里直接把分数当作 softmax 的输入。</div>
    </div>
    <div class="quiet">作者设定的概率，最多显示六位小数。</div>
  </section>
  <section v-else class="study grounded-trace" aria-label="沿着回答查原文">
    <label class="kv">手写回答
      <select v-model="id" @change="revealed=false">
        <option v-for="(label,key) in choices" :key="key" :value="key">{{ key }} · {{ label }}</option>
      </select>
    </label>
    <div role="status" class="note">
      <strong>{{ row.query }}</strong>
      <div class="quiet">{{ row.request }} · 输入 {{ row.tokens }} / {{ row.limit }} token</div>
    </div>
    <div class="result">
      <div v-for="(claim,i) in row.response.claims" :key="i" class="claim">
        <strong>{{ claim.text }}</strong>
        <div class="quiet" v-for="c in claim.citations" :key="c.evidence_id">指向 {{ c.evidence_id }} 的第 {{ c.occurrence }} 处“{{ c.quote }}”</div>
      </div>
      <div v-for="line in row.response.limitations" :key="line">{{ line }}</div>
    </div>
    <div v-for="s in sources" :key="s.id" class="passage">
      <b>{{ s.id }} · {{ s.record_id }}</b>
      <div class="verbatim">{{ s.parts[0] }}<mark v-if="s.citation">{{ s.parts[1] }}</mark>{{ s.parts[2] }}</div>
      <div v-if="s.citation" class="quiet">第 {{ s.citation.occurrence }} / {{ s.citation.matches_found }} 处 · 码点 [{{ s.citation.codepoints.join(', ') }}) · UTF-8 字节 [{{ s.citation.utf8_text_bytes.join(', ') }})</div>
    </div>
    <div class="note gate">Lab91 · {{ row.status }}</div>
    <div>{{ result }}</div>
    <button v-if="row.review" type="button" :aria-expanded="revealed" @click="revealed=!revealed">{{ revealed ? '收起评阅' : '看 Lab92 作者评阅' }}</button>
    <div v-else class="quiet note">此例未做 Lab92 内容评阅。</div>
    <div v-if="row.review && revealed" class="result review" role="status">
      <div v-for="(claim,i) in row.review.claims" :key="i" class="judgment">
        <strong>第 {{ i+1 }} 句</strong>
        <div>包内资料{{ support(claim.provided_context_support) }} · 所引原话{{ support(claim.cited_evidence_support) }}</div>
        <div class="quiet">{{ claim.reason }}</div>
      </div>
      <div v-if="!row.review.claims.length">没有事实断言，跳过逐句评阅。</div>
      <div>问题{{ row.review.task.appropriately_addressed ? '已' : '未' }}妥善处理。{{ row.review.task.reason }}</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
.tools { gap:.35em; margin:.6em 0; }
.study button,.study select { min-height:44px; }
.tools button { flex:auto; padding:.35em .45em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.switch { display:flex; align-items:center; gap:.5em; min-height:44px; cursor:pointer; margin-bottom:.65em; }
input { flex:none; width:1.15em; height:1.15em; accent-color:var(--mark); }
input:focus-visible { outline:2px solid var(--mark); outline-offset:3px; }
.prob { display:grid; grid-template-columns:5.6em 1fr 5.2em; align-items:center; margin:.3em 0; }
.track { height:.55em; border-radius:.3em; overflow:hidden; background:var(--vp-c-divider); }
.track i { display:block; height:100%; background:var(--mark); }
b,.gate { font-weight:600; color:var(--mark); }
.prob b { text-align:right; }
.note,.grounded-trace button { margin-top:.75em; }
.passage,.judgment { padding:.55em 0; border-bottom:1px solid var(--vp-c-divider); }
.judgment { margin-bottom:.5em; }
.verbatim { white-space:pre-wrap; }
mark { background:#ffdf84; color:#342000; }
@container (max-width:16em) {
  .prob { grid-template-columns:auto 1fr; }
  .track { grid-row:2; grid-column:1/-1; }
  .grounded-trace select { padding-inline:.2em; }
}
</style>
