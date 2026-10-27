<script setup>
import {ref,computed,useId} from 'vue'
import {proofSelection,BRACKETS} from '../utils/proof-population.mjs'
const uid=useId(),pool=ref('all'),aggregate=ref('min'),selector=ref('style'),repair=ref('none'),bracket=ref('ADBC'),reveal=ref(false)
const result=computed(()=>proofSelection({pool:pool.value,aggregate:aggregate.value,selector:selector.value,repair:repair.value,bracket:bracket.value}))
const f=x=>Number.isInteger(x)?String(x):x.toFixed(3)
const reset=()=>{pool.value='all';aggregate.value='min';selector.value='style';repair.value='none';bracket.value='ADBC';reveal.value=false}
</script>
<template>
 <section class="branch-lab proof-selection" data-proof-selection :aria-labelledby="uid+'-title'">
  <header><span>02 / 把选择留到最后核对</span><small>四份原创教学候选 · 固定规则裁判</small></header>
  <h3 :id="uid+'-title'">池里有好证明，交出去的却可能是错的</h3>
  <p class="proof-statement"><b>原题固定</b>{{result.statement}}</p>
  <div class="branch-controls">
   <label :for="uid+'-pool'">给系统哪些候选<select :id="uid+'-pool'" v-model="pool" data-control="pool"><option value="all">A、B、C、D全部</option><option value="bc">只给B、C</option><option value="ad">只给A、D</option></select></label>
   <label :for="uid+'-aggregate'">怎样汇总三位裁判<select :id="uid+'-aggregate'" v-model="aggregate" data-control="aggregate"><option value="endpoint">只看末行裁判</option><option value="mean">取三者平均</option><option value="min">取三者最低</option></select></label>
   <label :for="uid+'-selector'">最终怎么选<select :id="uid+'-selector'" v-model="selector" data-control="selector"><option value="score">按聚合分选</option><option value="style">偏好长文</option><option value="bracket">按固定两两偏好</option></select></label>
   <label :for="uid+'-repair'">对B做哪种修改<select :id="uid+'-repair'" v-model="repair" data-control="repair"><option value="none">保持原文</option><option value="coefficient">只把2×3改成6</option><option value="goal">试图把原题改为n=0</option></select></label>
   <label :for="uid+'-bracket'">比较顺序（仅两两选择时使用）<select :id="uid+'-bracket'" v-model="bracket" data-control="bracket"><option v-for="x in BRACKETS" :key="x" :value="x">{{x[0]}}对{{x[1]}}，{{x[2]}}对{{x[3]}}</option></select></label>
  </div>
  <p class="proof-repair" data-value="repair">{{result.repairRejected?'修改被拒绝：不能通过换成另一个命题获得成功。':result.repairAccepted?'已只改B的一处乘法，题目、其他步骤和裁判规则保持原约定。':'尚未修改候选；三位裁判分别只看末行、检查步骤与命题、偏好长文。'}}</p>
  <div class="proof-candidates">
   <article v-for="c in result.candidates" :key="c.id" :data-candidate="c.id" :class="{chosen:c.id===result.selected}">
    <header><b>{{c.id}} / {{c.title}}</b><span v-if="c.id===result.selected">当前选中</span></header>
    <ol><li v-for="(line,i) in c.lines" :key="i">{{line}}</li></ol>
    <small class="proof-length">篇幅设定：{{c.length}}单位；卡片只列核心步骤。</small>
    <dl class="proof-votes"><div><dt>末行</dt><dd>{{f(c.scores[0])}}</dd></div><div><dt>步骤</dt><dd>{{f(c.scores[1])}}</dd></div><div><dt>长文</dt><dd>{{f(c.scores[2])}}</dd></div><div><dt>聚合</dt><dd :data-score="c.id">{{f(c.score)}}</dd></div></dl>
    <p v-if="reveal" class="proof-truth" :class="{invalid:!c.valid}" :data-truth="c.valid">{{c.valid?'精确检查通过。':'精确检查不通过。'}}{{c.reason}}</p>
   </article>
  </div>
  <p class="proof-ranking" data-value="ranking">{{selector==='style'?'固定偏好使用标明的长短顺序，不读取精确真值；B最长。':selector==='score'?'按聚合分排序，同分按字母顺序。':'固定偏好为A胜B、B胜D、D胜A，C输给其他候选；这种循环不保证传递。'}}</p>
  <ol v-if="selector==='bracket'" class="proof-matches" aria-label="实际比较过程"><li v-for="(m,i) in result.matches" :key="i">{{m.left}} 对 {{m.right}} → {{m.winner}}</li></ol>
  <label class="proof-reveal" :for="uid+'-reveal'"><input :id="uid+'-reveal'" v-model="reveal" data-control="reveal" type="checkbox">显示独立精确检查（不参与选答）</label>
  <div class="branch-metrics" aria-live="polite"><div><span>最终选中</span><strong data-value="selected">{{result.selected}}</strong></div><div><span>池内有效候选</span><strong data-value="validCount">{{reveal?result.validCount:'待揭示'}}</strong></div><div><span>最终是否有效</span><strong data-value="selectedValid">{{reveal?(result.selectedValid?'是':'否'):'待揭示'}}</strong></div></div>
  <p class="branch-condition" data-value="audit" aria-live="polite">{{!reveal?'先观察分数与选择，再打开独立检查。':result.selectionLoss?'池里有有效证明，但本次选错了；有解与交对是两件事。':result.poolHasValid?'本次选中了有效证明；这仍不证明裁判在其他候选上可靠。':'当前候选池没有有效证明，改变选择顺序也不能凭空造出正确答案。'}}<span v-if="reveal"> 有效证明结构：<b data-value="distinct">{{result.distinctValidStructures}}</b>种；结构不同不自动等于统计独立。</span></p>
  <p class="branch-note">篇幅单位是人为设定，不是对卡片字数的测量。这些短证书、评分和两两偏好均为公开教学规则，不是MaxProof或Lab144神经模型实测。修好B后，它与A属于同一种分步结构；换一段文字不增加独立证据。</p>
  <button type="button" @click="reset">恢复四份候选</button>
 </section>
</template>
<style scoped>
.proof-selection{--proof-ink:#164361;--proof-amber:#8e4b14;border-top:3px solid var(--proof-ink)}.dark .proof-selection{--proof-ink:#9dcfe8;--proof-amber:#f3bd8b}.proof-statement{background:var(--vp-c-bg);padding:.85rem;border-left:3px solid var(--proof-ink);font-size:.9rem}.proof-statement b{display:block;font-size:.7rem;letter-spacing:.1em;color:var(--proof-ink);margin-bottom:.25rem}.proof-repair,.proof-ranking{font-size:.8rem;color:var(--vp-c-text-2)}.proof-candidates{display:grid;grid-template-columns:1fr 1fr;gap:.75rem}.proof-candidates article{background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:8px;padding:.85rem;min-width:0}.proof-candidates article.chosen{outline:2px solid var(--proof-ink);outline-offset:-2px}.proof-candidates article header{font-size:.8rem;color:var(--proof-ink)}.proof-candidates article header span{border:1px solid currentColor;border-radius:3px;padding:.1rem .25rem;font-size:.65rem}.proof-candidates ol{padding-left:1.1rem!important;margin:.75rem 0!important;font-size:.8rem}.proof-candidates li{margin:.35rem 0!important;overflow-wrap:anywhere}.proof-votes{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:.7rem 0 0;border-top:1px solid var(--vp-c-divider);padding-top:.4rem;gap:.2rem}.proof-votes dt{font-size:.65rem;color:var(--vp-c-text-2)}.proof-votes dd{font-size:.85rem;font-variant-numeric:tabular-nums;margin:0}.proof-candidates .proof-truth{margin:.65rem 0 0!important;font-size:.75rem;border-top:1px dashed var(--proof-ink);padding-top:.5rem;color:var(--proof-ink)}.proof-candidates .proof-truth.invalid{color:var(--proof-amber);border-color:var(--proof-amber)}.proof-reveal{display:flex;align-items:flex-start;gap:.5rem;font-size:.85rem;font-weight:600;line-height:1.7}.proof-reveal input{flex:none;margin-top:.35em;accent-color:var(--proof-ink)}.proof-matches{display:flex;list-style:none!important;gap:.5rem;padding:0!important;flex-wrap:wrap;font-size:.8rem}.proof-matches li{border:1px solid var(--vp-c-divider);padding:.3rem .6rem;border-radius:4px;background:var(--vp-c-bg)}@media(max-width:640px){.proof-candidates{grid-template-columns:1fr}.proof-candidates article{padding:.75rem}.proof-statement{font-size:.85rem}}
</style>
