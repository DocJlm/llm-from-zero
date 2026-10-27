<script setup>
import {ref,computed,useId,watch} from 'vue'
import {DRAFT_CASES,DRAFT_MASK,TARGET_MASK,draftRound} from '../utils/ocr-faithfulness.mjs'
const uid=useId(),scenario=ref('first'),pause=ref(99),stage=ref(0)
const r=computed(()=>draftRound({scenario:scenario.value,pause:pause.value})),labels=['锚点A','候选1','候选2','候选3']
watch([scenario,pause],()=>{stage.value=0})
const status=computed(()=>pause.value===0?'暂停在0：A已经选中，但还没写入输出或KV。':stage.value===0?'A是目标已经选中的锚点。草稿只读它之前的目标状态。':stage.value===1?'目标检查整块，但只有连续匹配的前缀能提交；猜到EOS本身不会结束。':r.value.finished?'EOS已获目标确认，提交到这里结束。':r.value.paused?('到达'+pause.value+'词元暂停点，后面的验证工作丢弃。'):('本轮确认'+r.value.committed.length+'个词元；下一个pending留给下一轮。'))
function checkedChoice(i){
 if(i===0)return '已由目标选择'
 for(let j=1;j<i;j++)if(r.value.block[j]!==r.value.target[j]||r.value.block[j]==='EOS')return '后续不再采用'
 return r.value.block[i]===r.value.target[i]?'目标也选 '+r.value.target[i]:'目标选 '+r.value.target[i]+'，不接受'
}
function reset(){scenario.value='first';pause.value=99;stage.value=0}
</script>
<template>
 <section class="branch-lab ocr-round" data-ocr-draft :aria-labelledby="uid+'-title'">
  <header><span>02 / 提出，再确认</span><small>一轮四位置的原创示意 · 不运行模型</small></header>
  <h3 :id="uid+'-title'">猜到的词元，什么时候才能写进答案？</h3>
  <p>目标已选中A，但它还没写入KV。草稿一次提出后三个位置。下面只展开这一轮；如果尚未到暂停点，就需要继续下一轮。</p>
  <div class="branch-controls">
   <label :for="uid+'-scenario'">这一轮的候选情况<select :id="uid+'-scenario'" v-model="scenario" data-control="scenario"><option v-for="(item,key) in DRAFT_CASES" :key="key" :value="key">{{item.label}}</option></select></label>
   <label :for="uid+'-pause'">本请求在哪个提交数暂停<select :id="uid+'-pause'" v-model.number="pause" data-control="pause"><option :value="99">不在这一轮暂停</option><option v-for="n in [0,1,2,3,4]" :key="n" :value="n">提交 {{n}} 个词元时</option></select></label>
  </div>
  <div class="ocr-stages" role="group" aria-label="查看一轮的三个阶段"><button v-for="(title,i) in ['准备mask','目标验证','提交与裁剪']" :key="i" type="button" :data-stage="i" :aria-pressed="stage===i" :disabled="pause===0&&i>0" @click="stage=i">{{i+1}} · {{title}}</button></div>
  <ol class="ocr-slots" aria-label="当前四个位置"><li v-for="(label,i) in labels" :key="i" :class="{kept:stage===2&&i<r.committed.length,discarded:stage===2&&i>=r.committed.length}"><small>{{label}}</small><b data-value="slot">{{stage===0?(i===0?'A':'□'):r.block[i]}}</b><span>{{stage===0?(i===0?'已知，未提交':'待填位置'):stage===1?checkedChoice(i):i<r.committed.length?'已提交':'不保留此处KV'}}</span></li></ol>
  <div class="ocr-status" aria-live="polite"><p data-value="status">{{status}}</p><dl><div><dt>已提交正文/标记</dt><dd data-value="committed">{{stage===2&&r.committed.length?r.committed.join(' · '):'尚无'}}</dd></div><div><dt>下一个pending</dt><dd data-value="pending">{{stage===2?(r.pending??'无，已结束'):'A'}}</dd></div></dl></div>
  <div class="branch-metrics">
   <div><span>目标已验证的位置</span><strong data-value="verified">{{stage>0?r.verified:0}}</strong></div>
   <div><span>KV新增的已提交位置</span><strong data-value="kv">{{stage===2?r.kvAdded:0}}</strong></div>
   <div><span>丢弃的验证位置</span><strong data-value="discarded">{{stage===2?r.discarded:0}}</strong></div>
  </div>
  <p class="branch-note">计数含锚点，EOS也是一个词元。pending不属于已提交输出或KV；全部候选通过时，额外目标选择也先成为pending。更多接受不直接等于更快，还要计草稿和目标验证的工作。</p>
  <details><summary>同一块里，谁可以看谁？</summary><p>两边都能读取锚点之前的有效上下文。下表只画当前四位置：草稿块内互见，目标验证仍保持因果顺序；1表示可见，0表示不可见。</p><div class="ocr-masks"><table v-for="(matrix,m) in [DRAFT_MASK,TARGET_MASK]" :key="m"><caption>{{m===0?'草稿的块内mask':'目标的块内mask'}}</caption><thead><tr><th scope="col">查询</th><th v-for="n in 4" :key="n" scope="col">{{n-1}}</th></tr></thead><tbody><tr v-for="(row,i) in matrix" :key="i"><th scope="row">{{i}}</th><td v-for="(value,j) in row" :key="j" :class="{visible:value===1}">{{value}}</td></tr></tbody></table></div><p>训练时，不同锚点块互相隔离；草稿也不能看到本锚点之后的目标隐藏状态。暂停在块内时，只保留指定提交前缀，并按输出位置恢复随机流。</p></details>
  <div class="branch-actions"><button type="button" :disabled="stage===0" @click="stage--">上一步</button><button type="button" :disabled="stage===2||pause===0" @click="stage++">下一步</button><button type="button" @click="reset">重置这一轮</button></div>
 </section>
</template>
<style scoped>
.ocr-round{--ink:#285f72;border-top:3px solid var(--ink)}.dark .ocr-round{--ink:#9fcede}.ocr-stages{display:flex;flex-wrap:wrap;gap:.4rem;margin:1rem 0}.ocr-round button:disabled{opacity:.55;cursor:default}.ocr-round button:disabled:hover{background:var(--vp-c-bg);border-color:var(--vp-c-divider)}.ocr-slots{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.45rem;list-style:none!important;padding:0!important;margin:1rem 0!important}.ocr-slots li{margin:0!important;border:1px dashed var(--vp-c-divider);background:var(--vp-c-bg);padding:.7rem .3rem;text-align:center;min-width:0}.ocr-slots small,.ocr-slots b,.ocr-slots span{display:block}.ocr-slots small{font-size:.72rem}.ocr-slots b{font-family:var(--vp-font-family-mono);font-size:1.4rem;line-height:1.8;color:var(--ink)}.ocr-slots span{font-size:.7rem;line-height:1.6;overflow-wrap:anywhere}.ocr-slots .kept{border:2px solid var(--ink)}.ocr-slots .discarded{background:transparent}.ocr-status{background:var(--vp-c-bg);border-left:3px solid var(--ink);padding:.75rem}.ocr-status p{margin:0 0 .6rem!important;font-size:.88rem}.ocr-status dl{display:grid;gap:.5rem;margin:0}.ocr-status dl>div{display:flex;justify-content:space-between;gap:.8rem;align-items:baseline}.ocr-status dt{font-size:.78rem;color:var(--vp-c-text-2)}.ocr-status dd{margin:0;font-family:var(--vp-font-family-mono);font-size:.9rem;overflow-wrap:anywhere;text-align:right}.ocr-round details{font-size:.82rem}.ocr-masks{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.8rem}.ocr-masks table{display:table;width:100%;margin:.5rem 0;font-size:calc(var(--ev-table-unit) * 12.8)}.ocr-masks :is(th,td){text-align:center;padding:.3rem}.ocr-masks caption{font-weight:600;text-align:left;padding:.5rem 0}.ocr-masks .visible{background:var(--vp-c-brand-soft);color:var(--vp-c-text-1)}@media(max-width:600px){.ocr-masks{grid-template-columns:1fr}.ocr-slots{gap:.25rem}.ocr-slots small{font-size:.75rem}.ocr-slots b{font-size:1.1rem}.ocr-slots span{font-size:.75rem}.ocr-status dl>div{display:block}.ocr-status dd{text-align:left;margin-top:.2rem}}
.ocr-masks table{table-layout:fixed}.ocr-masks :is(th,td){min-width:0}
</style>
