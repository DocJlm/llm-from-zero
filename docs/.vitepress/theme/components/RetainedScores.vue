<script setup>
import { computed, ref } from 'vue'
import data from '../data/retained-scores.json'
import { mergeDetail, probeDetail } from '../utils/retained-scores.mjs'

defineProps({ merge: Boolean })
const keep=ref(3)
const scale=ref('1/2')
const coord=ref(2)
const combined=computed(()=>mergeDetail(data.cards,keep.value,scale.value,coord.value))
const stop=ref(2)
const split=ref('test')
const doc=ref(-1)
const items=computed(()=>probeDetail(data.probe,split.value,stop.value,doc.value))
const scored=computed(()=>items.value.row)
</script>

<template>
  <section class="study retained-scores" :aria-label="merge ? '查看 TIES 单个坐标' : '逐位置核对旧笔记损失'">
    <template v-if="merge">
      <div class="inputs">
        <label>保留比例
          <select v-model.number="keep">
            <option value="3">1/3</option><option value="6">2/3</option><option value="9">全部</option>
          </select>
        </label>
        <label>缩放系数
          <select v-model="scale">
            <option value="1/2">1/2</option><option value="1">1</option>
          </select>
        </label>
      </div>
      <div>选择坐标</div>
      <div class="coords" role="group" aria-label="参数坐标">
        <button v-for="n in 9" :key="n" type="button" :aria-pressed="coord===n-1" @click="coord=n-1">{{ n-1 }}</button>
      </div>
      <div aria-live="polite" aria-atomic="true">
        <div class="sources">
          <div v-for="r in combined.rows" :key="r.name" :class="{chosen:r.used}">
            <span>来源 {{ r.name }}</span>
            <b>{{ r.value }}</b>
            <span>{{ r.used?'采用':r.value==='0'?'为零':combined.col.mass==='0'?'抵消':'异号' }}</span>
          </div>
        </div>
        <div class="result">
          <div class="kv"><span>三项之和</span><b class="mass">{{ combined.col.mass }}</b></div>
          <div class="kv"><span>参加平均的项数</span><b class="used">{{ combined.col.n }}</b></div>
          <div class="kv"><span>合并增量</span><b class="delta">{{ combined.col.delta }}</b></div>
          <div class="formula">{{ combined.col.base }} + {{ scale }} × ({{ combined.col.delta }}) = <strong>{{ combined.col.weight }}</strong></div>
          <div class="quiet">基座 + 缩放系数 × 合并增量</div>
        </div>
        <div class="validation">目标验证答对 <b>{{ combined.card.target }}/16</b>，保留验证答对 <b>{{ combined.card.retained }}/16</b>。</div>
        <div>目标验证交叉熵 <b class="ce">{{ combined.card.ce.toFixed(6) }}</b></div>
      </div>
      <div class="quiet">验证成绩来自整份权重。切换坐标只改变你看到的算式。</div>
    </template>
    <template v-else>
      <div class="inputs">
        <label>旧笔记分区
          <select v-model="split" @change="doc=-1">
            <option value="train">train</option><option value="validation">validation</option><option value="test">test</option>
          </select>
        </label>
        <label>选择笔记
          <select v-model.number="doc">
            <option :value="-1">整个分区</option>
            <option v-for="(v,i) in items.record.docs" :key="v.id" :value="i">{{ v.id }}</option>
          </select>
        </label>
      </div>
      <label>比较哪两个阶段
        <select v-model.number="stop">
          <option value="1">原底座 → 仅扩表</option><option value="2">仅扩表 → full</option><option value="3">仅扩表 → assistant</option>
        </select>
      </label>
      <div class="result" aria-live="polite" aria-atomic="true">
        <b class="count">{{ scored.count }} 个旧目标</b>
        <div class="bar" aria-hidden="true">
          <i :style="{width:100*scored.better/scored.count+'%'}"></i>
          <i :style="{width:100*scored.worse/scored.count+'%'}"></i>
        </div>
        <div class="kv"><span>损失下降</span><b class="better">{{ scored.better }} 个</b></div>
        <div class="kv"><span>损失上升</span><b class="worse">{{ scored.worse }} 个</b></div>
        <div class="kv"><span>基本不变</span><b class="same">{{ scored.same }} 个</b></div>
        <div class="formula">平均 NLL</div>
        <strong class="change">{{ scored.before.toFixed(6) }} → {{ scored.after.toFixed(6) }}</strong>
      </div>
      <div class="quiet">逐位置比较同一个参考编号。绝对差不超过 10⁻¹² 计入基本不变。旧分区名称沿用原训练记录。</div>
    </template>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.inputs { display:grid; gap:.65em; grid-template-columns:repeat(auto-fit,minmax(min(100%,11em),1fr)); margin-bottom:.7em; }
label { font-weight:600; display:block; }
.retained-scores :is(select,button) { min-height:44px; padding:.35em; }
select { display:block; width:100%; margin-top:.25em; }
.coords { display:grid; gap:.35em; grid-template-columns:repeat(9,minmax(0,1fr)); margin:.3em 0 .8em; }
@container (max-width: 32em) { .coords { grid-template-columns:repeat(3,minmax(0,1fr)); } }
button[aria-pressed=true] { background:var(--vp-c-brand-3); color:white; }
.sources { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.4em; }
.sources div { display:grid; text-align:center; border:1px solid var(--vp-c-divider); border-radius:.45em; padding:.35em 0; }
.sources span { font-size:.88em; }
.sources .chosen { color:var(--mark); border-color:var(--mark); background:var(--vp-c-brand-soft); }
.result { border-radius:.55em; margin-bottom:.7em; }
.formula { border-top:1px solid var(--vp-c-divider); margin-top:.5em; padding-top:.55em; text-wrap:balance; }
.formula strong, .change, .better { color:var(--mark); }
.worse { color:var(--alt); }
.bar { height:.75em; display:flex; border-radius:.4em; overflow:hidden; margin:.55em 0; background:var(--vp-c-default-soft); }
.bar i { background:var(--mark); }
.bar i+i { background:var(--alt); }
</style>
