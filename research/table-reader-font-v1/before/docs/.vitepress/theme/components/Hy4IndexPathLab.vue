<script setup>
import {ref,computed,useId} from 'vue'
import {indexPath,CARDS,QUERIES} from '../utils/hy4-paths.mjs'
const uid=useId(),pattern=ref('group'),query=ref('parcel'),k=ref(2),prefix=ref(6),sink=ref(0)
const r=computed(()=>indexPath({pattern:pattern.value,query:query.value,k:k.value,prefix:prefix.value,sink:sink.value})),f=n=>n.toFixed(4)
function reset(){pattern.value='group';query.value='parcel';k.value=2;prefix.value=6;sink.value=0}
</script>
<template>
 <section class="branch-lab hy4-index" data-hy4-index :aria-labelledby="uid+'-title'">
  <header><span>01 / 选过的位置</span><small>原创记录卡示意 · 不运行模型</small></header>
  <h3 :id="uid+'-title'">同一张位置清单，下一层读出什么？</h3>
  <p>把六条记录暂当六个位置。索引评分与各层读值预先指定；真实Lab按字节词元选址。改变问题会重新计算本次F层清单。</p>
  <div class="branch-controls">
   <label :for="uid+'-query'">当前问题<select :id="uid+'-query'" v-model="query" data-control="query"><option v-for="(label,key) in QUERIES" :key="key" :value="key">{{label}}</option></select></label>
   <label :for="uid+'-pattern'">哪层重新选址<select :id="uid+'-pattern'" v-model="pattern" data-control="pattern"><option value="full">每层都选：FFFFFF</option><option value="group">分两组：FSSFSS</option><option value="once">只在开头选：FSSSSS</option></select></label>
   <label :for="uid+'-k'">最多选几个位置<select :id="uid+'-k'" v-model.number="k" data-control="k"><option v-for="n in [1,2,3,6]" :key="n" :value="n">{{n}} 个</option></select></label>
   <label :for="uid+'-prefix'">有效前缀<select :id="uid+'-prefix'" v-model.number="prefix" data-control="prefix"><option :value="3">只有位置0–2</option><option :value="6">位置0–5都有效</option></select></label>
   <label :for="uid+'-sink'">不读值的sink分数<select :id="uid+'-sink'" v-model.number="sink" data-control="sink"><option :value="0">0</option><option :value="2">2，吸收更多权重</option></select></label>
  </div>
  <ol class="hy4-cards" aria-label="六个记录位置"><li v-for="(card,j) in CARDS" :key="j" :class="{needed:r.needed.includes(j),masked:j>=prefix}"><b>{{j}}</b><span>{{card}}<small>{{j>=prefix?'不在有效前缀':r.needed.includes(j)?'回答所需记录':'另一册记录'}}</small></span></li></ol>
  <div class="hy4-tally" aria-live="polite"><strong data-value="work">{{r.full}} 次选址 · {{r.shared}} 层复用</strong><span>主KV仍分属 {{r.mainKVLayers}} 层；每次主读取至多 {{Math.min(k,prefix)}} 个有效位置。</span></div>
  <ol class="hy4-layers" aria-label="六层选址与读值"><li v-for="row in r.rows" :key="row.layer" :data-layer="row.layer"><div><b>{{row.layer+1}} · {{row.kind}}</b><span>{{row.kind==='F'?'本层选址':`沿用第${row.anchor+1}层`}}</span><code data-value="selected">{{row.selected.join(', ')}}</code></div><div class="hy4-read"><span>读值 <b data-value="output">{{f(row.output)}}</b></span><span>sink权重 {{f(row.sinkWeight)}}</span><span>命中所需记录 {{row.evidenceHit}} / {{r.needed.length}}</span></div></li></ol>
  <p class="branch-note">相同位置编号仍会读出不同值：各层的分数和值独立。选址次数变少，也不能按比例推断总耗时。卡片命中只核覆盖，不证明模型利用了证据。</p>
  <details><summary>核对一层的分母与复用边界</summary><p>第6层位置按分数降序列出，并列取较小编号。权重 = exp(本层分数) ÷ [exp(sink分数) + 所选位置的exp之和]，读值是权重乘本层值的和。这里止于读值，不包含后面的元素门与输出投影。</p><p>第6层：分数 {{r.rows[5].logits.map(f).join(' / ')}}；值 {{r.rows[5].values.map(f).join(' / ')}}。</p><p>如果第6层重新选址，会选 {{r.rows[5].local.join(', ')}}。S沿用最近F为当前问题选的位置，不沿用上一个问题的清单。</p></details>
  <div class="branch-actions"><button type="button" @click="reset">回到两组复用的例子</button></div>
 </section>
</template>
<style scoped>
.hy4-index{--ink:#25665c;border-top:3px solid var(--ink)}.dark .hy4-index{--ink:#a1d9c9}.hy4-cards,.hy4-layers{list-style:none!important;padding:0!important;margin:1rem 0!important}.hy4-cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.4rem}.hy4-cards li{display:flex;gap:.6rem;margin:0!important;padding:.6rem;border:1px solid var(--vp-c-divider);min-width:0;font-size:.8rem;overflow-wrap:anywhere}.hy4-cards li.needed{border-left:3px solid var(--ink)}.hy4-cards li.masked{border-style:dashed}.hy4-cards li>b{font-size:1.2rem;color:var(--ink)}.hy4-cards small{display:block;color:var(--vp-c-text-2);font-size:.72rem}.hy4-tally{display:grid;gap:.25rem;border-block:1px solid var(--ink);padding:.8rem 0}.hy4-tally strong{color:var(--ink);font-size:1.15rem}.hy4-tally span{font-size:.8rem}.hy4-layers li{margin:.5rem 0!important;padding:.6rem;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);overflow-wrap:anywhere}.hy4-layers li>div:first-child{display:flex;flex-wrap:wrap;gap:.4rem 1rem;align-items:baseline}.hy4-layers li>div:first-child>b{color:var(--ink)}.hy4-layers span{font-size:.8rem}.hy4-layers code{white-space:normal;font-variant-numeric:tabular-nums}.hy4-read{display:flex;flex-wrap:wrap;gap:.2rem .9rem;font-variant-numeric:tabular-nums}.hy4-index details{font-size:.8rem;overflow-wrap:anywhere}@media(max-width:480px){.hy4-cards{grid-template-columns:1fr}}
</style>
