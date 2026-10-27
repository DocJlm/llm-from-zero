<script setup>
import {computed,ref,useId,watch} from 'vue'
import data from '../data/capability-project-examples.json'
import {outcomeView,retentionView,retentionText,answerText,outcomeNames,cellNames} from '../utils/capability-project.mjs'
const props=defineProps({mode:{type:String,default:'outcomes'}}),uid=useId()
const retention=computed(()=>props.mode==='retention')
const model=ref(retention.value?'lora-17081':'full-17081'),split=ref(retention.value?'train':'validation')
const task=ref('copy'),cell=ref('kept'),rowId=ref(null)
const result=computed(()=>retention.value?null:outcomeView(data,model.value,split.value))
const paired=computed(()=>retention.value?retentionView(data,model.value,split.value,task.value,cell.value,rowId.value):null)
const labels={base:'固定起点', 'full-17081':'全量 · 17081','full-17082':'全量 · 17082','full-17083':'全量 · 17083',
  'lora-17081':'LoRA · 17081','lora-17082':'LoRA · 17082','lora-17083':'LoRA · 17083'}
const modelOptions=computed(()=>data.model_order.filter(m=>!retention.value||m!=='base'))
const roleNames={train:'旧训练材料',validation:'开发验证',confirmation:'确认材料'}
const number=n=>n.toFixed(6)
const signed=n=>(n>0?'+':'')+n.toFixed(6)
const raw=computed(()=>JSON.stringify({scope:data.scope,record:retention.value?paired.value:result.value,sources:data.sources},null,2))
watch([model,split,task,cell],()=>{rowId.value=null},{flush:'sync'})
function reset(){model.value=retention.value?'lora-17081':'full-17081';split.value=retention.value?'train':'validation';task.value='copy';cell.value='kept';rowId.value=null}
</script>

<template>
  <section class="cap-lab" :data-capability-mode="retention?'retention':'outcomes'" :aria-labelledby="uid+'-title'">
    <header><span class="cap-kicker">{{retention?'02 / 同一道旧题，前后发生了什么':'01 / 参考概率与完整作答'}}</span><span class="cap-origin">保存结果查看器 · 不运行模型</span></header>
    <h3 :id="uid+'-title'">{{retention?'总分没变，原来的题都保住了吗？':'损失下降了，答对的题多了吗？'}}</h3>
    <p>{{retention?'按同一个题目ID比较原始回答。训练材料的观察不能当作未见题的保持能力。':'七份固定CPU模型的所有最终结果都在这里。正文NLL使用参考前缀；严格正确数使用模型自己生成的完整回答。'}}</p>
    <div class="cap-controls">
      <label :for="uid+'-model'">模型条件<select :id="uid+'-model'" v-model="model"><option v-for="m in modelOptions" :key="m" :value="m">{{labels[m]}}</option></select></label>
      <label :for="uid+'-split'">材料角色<select :id="uid+'-split'" v-model="split"><option v-if="retention" value="train">旧训练材料 · 起点训练见过</option><option value="validation">开发验证</option><option value="confirmation">确认材料</option></select></label>
      <label v-if="retention" :for="uid+'-task'">旧任务<select :id="uid+'-task'" v-model="task"><option value="copy">整数复制</option><option value="lookup">单项查找</option></select></label>
    </div>
    <template v-if="!retention">
      <div class="cap-answer-status" aria-live="polite"><span>新任务严格正确 · {{roleNames[split]}}</span><strong>{{result.newBase.generation.counts.correct}} / {{result.newBase.generation.attempts}} <span aria-hidden="true">→</span><span class="sr-only">变为</span> {{result.newResult.generation.counts.correct}} / {{result.newResult.generation.attempts}}</strong><p>参考答案的概率可以提高，而本批完整回答仍没有一道通过。</p></div>
      <div class="cap-probabilities">
        <div><h4>新任务 · 正文NLL</h4><p class="cap-values">{{number(result.newBase.teacher_forced.content_mean_nll)}} → <strong>{{number(result.newResult.teacher_forced.content_mean_nll)}}</strong></p><p>相对起点：<b>{{signed(result.newResult.teacher_forced.content_mean_nll-result.newBase.teacher_forced.content_mean_nll)}}</b></p></div>
        <div><h4>旧探针 · 正文NLL</h4><p class="cap-values">{{number(result.oldBase.teacher_forced.content_mean_nll)}} → <strong>{{number(result.oldResult.teacher_forced.content_mean_nll)}}</strong></p><p>相对起点：<b>{{signed(result.oldResult.teacher_forced.content_mean_nll-result.oldBase.teacher_forced.content_mean_nll)}}</b></p></div>
      </div>
      <p class="cap-note">两列都不含EOS，按总正文目标数加权。它们来自同一角色的不同任务，不能把两列原始数值当作任务难度排名。</p>
      <h4>新题的全部尝试去了哪里</h4>
      <ul class="cap-outcomes" aria-label="七类互斥结果">
        <li v-for="(title,key) in outcomeNames" :key="key"><span>{{title}}</span><div class="cap-track" aria-hidden="true"><i :style="{width:(100*result.newResult.generation.counts[key]/result.newResult.generation.attempts)+'%'}"></i></div><strong>{{result.newResult.generation.counts[key]}}</strong></li>
      </ul>
      <div class="cap-caution"><strong>两个0，也可能是格式还没答成</strong><p>错误拒答 {{result.newResult.generation.unnecessary_refusal_rate*100}}%（{{result.newResult.generation.answerable_attempts}}条可回答题）；无依据作答 {{result.newResult.generation.unsupported_answer_rate*100}}%（{{result.newResult.generation.insufficient_attempts}}条证据不足题）。要连同上方未结束、格式错误和严格正确数一起读。</p></div>
    </template>
    <template v-else>
      <div class="cap-role" :class="{'cap-training':split==='train'}"><strong>{{split==='train'?'当前是已训练材料，不能外推到未见题':'当前是'+roleNames[split]+'；确认角色不等于对作者盲测'}}</strong></div>
      <dl class="cap-pair-summary" aria-live="polite"><div><dt>基座正确 → 适配后正确</dt><dd>{{paired.pair.base_correct}} → {{paired.pair.kept+paired.pair.gained}} <small>/ {{paired.pair.n}}</small></dd></div><div><dt>原正确题的条件保持率</dt><dd class="cap-retention">{{retentionText(paired.pair.retained_among_base_correct)}}</dd></div></dl>
      <div class="cap-cells" role="group" aria-label="选择前后结果类别"><button v-for="(title,key) in cellNames" :key="key" type="button" :aria-pressed="cell===key" :data-cell="key" @click="cell=key"><span>{{title}}</span><strong>{{paired.pair[key]}}</strong></button></div>
      <label :for="uid+'-row'">选择本类题目<select :id="uid+'-row'" :value="paired.selected??''" :disabled="paired.ids.length===0" @change="rowId=$event.target.value"><option v-if="paired.ids.length===0" value="">这类没有题目</option><option v-for="id in paired.ids" :key="id" :value="id">{{id}}</option></select></label>
      <div v-if="paired.question" class="cap-question"><h4>同一题目 · {{paired.question.id}}</h4><pre>{{paired.question.user}}</pre><p>规则参考答案：<code>{{paired.question.answer}}</code></p></div>
      <div v-if="paired.before" class="cap-originals">
        <article v-for="(answer,index) in [paired.before,paired.after]" :key="index"><h4>{{index===0?'固定起点的原回答':labels[model]+'的原回答'}}</h4><span class="cap-score">{{outcomeNames[answer.score.outcome]}} · {{answer.normal_end?'已正常结束':'未正常结束'}}</span><pre>{{answerText(answer)}}</pre><details><summary>查看完整输出编号与原字节</summary><p>停止原因：{{answer.stop_reason}}</p><pre>{{JSON.stringify({sampled_ids:answer.sampled_ids,raw_hex:answer.raw_hex,illegal_protocol_ids:answer.illegal_protocol_ids},null,2)}}</pre></details></article>
      </div>
      <p v-else class="cap-empty" role="status">这一类有0题。请查看其他类别；不会用另一类样例替代。</p>
      <p class="cap-note">原回答按保存文字显示，不补JSON、不删错误编号。无法恢复完整文字时展示原字节或编号。基座正确数为0时，条件保持率没有分母。</p>
    </template>
    <footer><span>原创CPU证据 · 公开Qwen研究结果仍未知</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="cap-record"><summary>查看当前结果与来源身份</summary><pre tabindex="0">{{raw}}</pre></details>
  </section>
</template>

<style scoped>
.cap-lab{--cap-blue:#225e94;--cap-amber:#8b4f21;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--cap-blue);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);min-width:0}
.cap-lab header,.cap-lab footer{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}.cap-kicker{font:600 12px/1.8 var(--vp-font-family-mono);color:var(--cap-blue)}.cap-origin,.cap-lab footer>span{font-size:12px;color:var(--vp-c-text-2)}
.cap-lab h3{font-size:23px;line-height:1.55;margin:12px 0 20px}.cap-lab h4{font-size:15px;margin:12px 0}.cap-lab p{font-size:14px;line-height:1.9;overflow-wrap:anywhere}.cap-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:22px 0}.cap-lab label{display:block;min-width:0;font-size:13px;font-weight:600}.cap-lab select{display:block;width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit}
.cap-lab button{min-height:44px;padding:10px 14px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:var(--cap-blue);font:600 13px/1.5 var(--vp-font-family-base);cursor:pointer}.cap-lab :is(select,button,summary,pre):focus-visible{outline:3px solid var(--cap-blue);outline-offset:3px}.cap-lab select:disabled{opacity:.65}
.cap-answer-status{border-left:3px solid var(--cap-amber);padding:18px;background:var(--vp-c-bg);margin:24px 0}.cap-answer-status>span{font-size:12px;color:var(--vp-c-text-2)}.cap-answer-status>strong{display:block;font:600 30px/1.6 var(--vp-font-family-mono);color:var(--cap-amber)}.cap-answer-status p{margin-bottom:0}
.cap-probabilities,.cap-pair-summary{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}.cap-probabilities>div{min-width:0;border-bottom:1px solid var(--vp-c-divider)}.cap-probabilities h4{color:var(--cap-blue)}.cap-lab .cap-values{font:14px/1.8 var(--vp-font-family-mono)}.cap-values strong{display:block;font-size:24px;color:var(--cap-blue)}.cap-probabilities b{font-family:var(--vp-font-family-mono)}.cap-lab .cap-note{font-size:12px;color:var(--vp-c-text-2)}
.cap-lab .cap-outcomes{list-style:none;margin:18px 0;padding:0;display:grid;gap:10px}.cap-outcomes li{display:grid;grid-template-columns:90px minmax(0,1fr) 30px;gap:12px;align-items:center;font-size:12px;margin:0}.cap-outcomes strong{text-align:right;font-family:var(--vp-font-family-mono)}.cap-track{height:8px;background:var(--vp-c-divider)}.cap-track i{display:block;height:100%;background:var(--cap-blue)}.cap-caution{padding:16px 0;border-block:1px solid var(--vp-c-divider)}.cap-caution>strong{font-size:14px;color:var(--cap-amber)}.cap-caution p{font-size:13px;margin-bottom:0}
.cap-role{margin:20px 0;padding:14px;background:var(--vp-c-bg);border-left:3px solid var(--cap-blue);font-size:13px;line-height:1.8}.cap-training{border-left-color:var(--cap-amber);color:var(--cap-amber)}.cap-pair-summary{margin:24px 0}.cap-pair-summary>div{min-width:0}.cap-pair-summary dt{font-size:12px;color:var(--vp-c-text-2)}.cap-pair-summary dd{margin:10px 0;font:600 28px/1.6 var(--vp-font-family-mono);color:var(--cap-blue)}.cap-pair-summary small{font-size:14px;color:var(--vp-c-text-2)}.cap-pair-summary dd.cap-retention{font-size:18px;line-height:1.7;overflow-wrap:anywhere}
.cap-cells{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:20px 0}.cap-cells button{padding:12px 6px;color:var(--vp-c-text-2)}.cap-cells button[aria-pressed=true]{border:2px solid var(--cap-blue);padding:11px 5px;color:var(--cap-blue)}.cap-cells span{display:block;font-size:12px}.cap-cells strong{display:block;font:600 26px/1.7 var(--vp-font-family-mono)}
.cap-question{margin:24px 0;padding:16px;background:var(--vp-c-bg);border-left:2px solid var(--cap-blue)}.cap-originals{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.cap-originals article{min-width:0;border-top:2px solid var(--vp-c-divider)}.cap-score{display:block;font-size:12px;color:var(--cap-amber);margin-bottom:10px}.cap-lab pre{padding:14px;background:var(--vp-c-bg);font:12px/1.8 var(--vp-font-family-mono);white-space:pre-wrap;overflow-wrap:anywhere;max-height:280px;overflow:auto}.cap-lab code{font:12px/1.8 var(--vp-font-family-mono);white-space:normal;overflow-wrap:anywhere}.cap-empty{padding:20px;background:var(--vp-c-bg);border-left:2px solid var(--cap-amber)}.cap-lab summary{min-height:44px;padding:10px 0;font-size:13px;line-height:1.8;cursor:pointer}.cap-lab footer{margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider)}.cap-record{margin-top:12px}.cap-record pre{white-space:pre;max-height:320px}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
.dark .cap-lab{--cap-blue:#9cc9ed;--cap-amber:#f1bf88}
@media(max-width:620px){.cap-lab{padding:18px 14px}.cap-lab h3{font-size:21px}.cap-origin{width:100%}.cap-controls,.cap-probabilities,.cap-pair-summary,.cap-originals{grid-template-columns:1fr}.cap-cells{grid-template-columns:repeat(2,minmax(0,1fr))}.cap-answer-status>strong{font-size:clamp(21px,6.9vw,27px)}.cap-lab footer button{width:100%}}
</style>
