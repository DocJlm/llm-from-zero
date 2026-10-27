<script setup>
import {ref,computed,useId,watch} from 'vue'
import {draftStage,SCENARIOS,TOKENS} from '../utils/rule-drafts.mjs'
const uid=useId(),scenario=ref('first'),depth=ref(2),budget=ref(4),u=ref(.8),stage=ref(0)
watch([scenario,depth,budget,u],()=>{stage.value=0})
const r=computed(()=>draftStage({scenario:scenario.value,depth:depth.value,budget:budget.value,u:u.value},stage.value)),percent=n=>(100*n).toFixed(1)+'%'
const reasons={rejected:'遇到首个拒绝，用残差分布补一个词元。',bonus:'全部候选接受，预算还够，再抽一个目标词元。',budget:'全部候选接受，预算已经用完。',accepted_eos:'接受EOS，立即结束，不再追加词元。'}
function reset(){scenario.value='first';depth.value=2;budget.value=4;u.value=.8;stage.value=0}
</script>
<template>
 <section class="branch-lab draft-verification" data-draft-verification :aria-labelledby="uid+'-title'">
  <header><span>02 / 草稿提出，目标决定</span><small>受控概率例子 · 不运行模型</small></header>
  <h3 :id="uid+'-title'">缓存里算过的词元，哪些能正式发出去？</h3>
  <p>目标模型已选出锚词元X，辅助层再提出A、B或EOS。X也占本轮预算。这里固定概率与抽签值，逐步显示一次核验。</p>
  <div class="branch-controls">
   <label :for="uid+'-scenario'">候选情形<select :id="uid+'-scenario'" v-model="scenario" data-control="scenario"><option v-for="(label,k) in SCENARIOS" :key="k" :value="k">{{label}}</option></select></label>
   <label :for="uid+'-depth'">最多提出几个<select :id="uid+'-depth'" v-model.number="depth" data-control="depth"><option :value="1">1 个</option><option :value="2">2 个，同一层递推</option></select></label>
   <label :for="uid+'-budget'">本轮剩余预算<select :id="uid+'-budget'" v-model.number="budget" data-control="budget"><option v-for="n in [2,3,4]" :key="n" :value="n">{{n}} 个，包含X</option></select></label>
   <label :for="uid+'-u'">接受检查的抽签值 u<select :id="uid+'-u'" v-model.number="u" data-control="u"><option :value=".1">0.1</option><option :value=".8">0.8</option></select></label>
  </div>
  <ol class="draft-steps" aria-label="一次推测生成的三个阶段"><li :class="{current:stage===0}">1 · 提出候选</li><li :class="{current:stage===1}">2 · 目标核验</li><li :class="{current:stage===2}">3 · 回退并提交</li></ol>
  <div class="draft-cache"><span>草稿候选</span><b data-value="proposed">{{r.proposed.join(' → ')}}</b><span>{{stage===1?'目标核验临时缓存':'目标已提交缓存'}}</span><b data-value="cache">{{r.targetCache.join(' → ')}}</b><span>本轮正式提交</span><b data-value="committed">{{r.visibleCommitted.length?r.visibleCommitted.join(' → '):'暂未提交'}}</b></div>
  <div v-if="stage>=1" class="draft-checks">
   <article v-for="check in r.checks" :key="check.index"><h4>候选 {{check.index}}：{{check.token}}</h4><table><thead><tr><th>词元</th><th>目标p</th><th>草稿q</th></tr></thead><tbody><tr v-for="(token,i) in TOKENS" :key="token"><th>{{token}}</th><td>{{percent(check.p[i])}}</td><td>{{percent(check.q[i])}}</td></tr></tbody></table><p>接受概率 {{percent(check.acceptProbability)}}；u={{u}}，本次<b>{{check.accepted?'接受':'拒绝'}}</b>。</p><p v-if="!check.accepted" class="draft-residual">残差分布 A/B/EOS：{{check.residual.map(percent).join(' / ')}}。</p></article>
  </div>
  <div v-if="stage===2" class="draft-verdict" aria-live="polite"><strong data-value="reason">{{reasons[r.reason]}}</strong><p>先保留 {{r.retainedCache.join(' → ')}}；{{r.discarded.length?'移去待核后缀 '+r.discarded.join(' → ')+'。':'没有待丢弃后缀。'}}{{r.extra?'再追加 '+r.extra+'。':''}}</p><p>正式提交 {{r.emitted.length}} 个；已接受候选 {{r.accepted}} 个。MTP用已提交的非EOS词元 {{r.mtpRefresh.join(' → ')}} 及真实主表示刷新。</p></div>
  <p v-else class="branch-note" aria-live="polite">{{stage===0?'待核快照还要保存草稿分支、概率和随机状态；只有历史属于已提交前缀。':'目标已算过整批，但首次拒绝之后的后缀仍不能发布。现在查看哪些缓存会被保留。'}}</p>
  <div class="branch-actions"><button type="button" data-action="advance" :disabled="stage===2" @click="stage++">{{stage===0?'让目标核验':stage===1?'回退并提交':'这一轮已结束'}}</button><button type="button" @click="reset">重看第一份拒绝</button></div>
  <p class="branch-note">后续候选的p、q均以已接受前缀为条件。替代与额外抽样固定用累计概率区间中的0.25；选择u只是展示某条可达轨迹，不是正确率测量。精确分布证明见Lab148与Lab78；当前参考实现刷新MTP有额外开销，候选多不保证更快。</p>
 </section>
</template>
<style scoped>
.draft-verification{--draft-ink:#845329;border-top:3px solid var(--draft-ink)}.dark .draft-verification{--draft-ink:#efc08d}.draft-steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));list-style:none!important;padding:0!important;gap:.4rem}.draft-steps li{margin:0!important;border:1px solid var(--vp-c-divider);padding:.5rem;font-size:.78rem;overflow-wrap:anywhere}.draft-steps .current{border-bottom:3px solid var(--draft-ink);font-weight:700}.draft-cache{display:grid;grid-template-columns:1fr 2fr;gap:.5rem;padding:.8rem 0;border-bottom:1px solid var(--vp-c-divider);font-size:.82rem}.draft-cache b{font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.draft-cache span{color:var(--vp-c-text-2)}.draft-checks{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem;margin:.8rem 0}.draft-checks article{min-width:0;border:1px solid var(--vp-c-divider);padding:.65rem;background:var(--vp-c-bg)}.draft-checks h4{margin:0!important;font-size:.9rem!important}.draft-checks table{width:100%;display:table;margin:.5rem 0!important;font-size:calc(var(--ev-table-unit) * 12.16)}.draft-checks th,.draft-checks td{padding:.3rem!important;white-space:normal!important}.draft-checks p,.draft-verdict p{font-size:.82rem;line-height:1.8;margin:.5rem 0!important;overflow-wrap:anywhere}.draft-verdict{margin:1rem 0;padding:.8rem;border-left:3px solid var(--draft-ink);background:var(--vp-c-bg)}.draft-verdict strong{font-size:.9rem}.branch-actions button:disabled{opacity:.6;cursor:default}@media(max-width:540px){.draft-checks,.draft-steps{grid-template-columns:1fr}.draft-cache{grid-template-columns:1fr}.draft-steps .current{border-bottom-width:1px;border-left:3px solid var(--draft-ink)}}
.draft-checks table{table-layout:fixed;max-width:100%}.draft-checks th,.draft-checks td{min-width:0!important}
</style>
