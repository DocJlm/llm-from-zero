<script setup>
import {computed,ref,useId} from 'vue'
import {RELEASES,LABELS,BUDGET_CASES,cacheAccount,budgetAccount,gib,integerText as n} from '../utils/chatglm-context.mjs'
const props=defineProps({mode:{type:String,default:'groups'}}),uid=useId()
const selected=ref('glm-4-9b-chat'),length=ref('common'),batch=ref(1)
const budgetModel=ref('glm-4-9b-chat'),prompt=ref('127744'),output=ref('256'),preset=ref('128k-fit')
const account=computed(()=>cacheAccount(selected.value,length.value,Number(batch.value)))
const budget=computed(()=>budgetAccount(budgetModel.value,prompt.value,output.value))
const caseLabels={'128k-fit':'128K · 恰好通过两份声明','128k-tokenizer-over-by-one':'128K · 多1个提示token','1m-tokenizer-fit':'1M · 恰好通过两份声明','1m-config-fit-tokenizer-over':'1M · 只装满模型声明'}
function loadPreset(){const c=BUDGET_CASES.find(x=>x.id===preset.value);if(c){budgetModel.value=c.release;prompt.value=String(c.prompt_tokens);output.value=String(c.reserved_new_tokens)}}
function reset(){selected.value='glm-4-9b-chat';length.value='common';batch.value=1;preset.value='128k-fit';loadPreset()}
function edited(){preset.value='custom'}
</script>

<template>
  <section class="chatglm-context-lab" :data-context-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="cc-kicker">{{mode==='groups'?'01 / 留下多少历史':'02 / 给回答留多少位置'}}</span><span>固定发布配置 · 原创算式</span></header>
    <h3 :id="uid+'-title'">{{mode==='groups'?'先固定长度，再比较KV组数':'模型上限和输入声明相同吗？'}}</h3>
    <template v-if="mode==='groups'">
      <p>32个查询头不一定存32组K/V。先在共同2048个token处比较两个Chat版本，再切到各自上限。这里只数两字节缓存元素，没有运行模型。</p>
      <div class="cc-controls">
        <div class="cc-wide"><label :for="uid+'-release'">发布配置</label><select :id="uid+'-release'" v-model="selected"><option v-for="r in RELEASES" :key="r.id" :value="r.id">{{LABELS[r.id]}}</option></select></div>
        <div><label :for="uid+'-length'">比较长度</label><select :id="uid+'-length'" v-model="length"><option value="common">共同2048 token</option><option value="half">共同1024 token</option><option value="full">各自配置上限</option></select></div>
        <div><label :for="uid+'-batch'">等长独立请求数</label><select :id="uid+'-batch'" v-model="batch"><option :value="1">1条</option><option :value="2">2条 · 无前缀共享</option></select></div>
      </div>
      <p class="cc-condition" data-value="condition">{{account.layers}}层 × {{n(account.tokens)}}个已处理token × {{account.batch}}条请求；每组头宽{{account.headDim}}，K/V各一份。</p>
      <div class="cc-metrics" aria-live="polite"><div><span>实际配置：{{account.groups}}组KV</span><strong data-value="compact">{{gib(account.compactBytes)}}<small> GiB</small></strong><span data-value="compact-bytes">{{n(account.compactBytes)}} B</span></div><div><span>假设每个查询头各存一组</span><strong data-value="per-query">{{gib(account.perQueryBytes)}}<small> GiB</small></strong><span>元素数是左侧的 <b data-value="factor">{{account.factor}}</b> 倍</span></div></div>
      <div class="cc-mapping"><p>每格是一个查询头：<strong data-value="groups">{{account.groups}}</strong>组KV供32个头读取。Q和组编号均从1开始；颜色只辅助分组。</p><ol aria-label="32个查询头对应的KV组"><li v-for="(group,i) in account.mapping" :key="i" :data-group="group" :class="'cc-shade-'+group%4"><span>Q{{i+1}}</span><strong>组{{group+1}}</strong></li></ol></div>
      <p class="cc-note">右侧是假设的存储方式，用来数元素；它不证明替换结构后模型能力相同。GLM-4V只计语言KV。权重、Q、计算时展开的临时张量、视觉处理、分配器和服务预留都不在这张账里。</p>
    </template>
    <template v-else>
      <p>输入已经数好的完整提示token，再预留输出。角色前缀、系统文本与历史都应计入提示。本面板不执行分词；“两声明门”明确取模型与tokenizer声明的较小值。</p>
      <div class="cc-controls">
        <div class="cc-wide"><label :for="uid+'-preset'">载入预算案例</label><select :id="uid+'-preset'" v-model="preset" @change="loadPreset"><option value="custom" disabled>自定义输入</option><option v-for="c in BUDGET_CASES" :key="c.id" :value="c.id">{{caseLabels[c.id]}}</option></select></div>
        <div class="cc-wide"><label :for="uid+'-model'">预算使用的发布配置</label><select :id="uid+'-model'" v-model="budgetModel" @change="edited"><option value="glm-4-9b-chat">GLM-4-9B-Chat</option><option value="glm-4-9b-chat-1m">GLM-4-9B-Chat-1M</option></select></div>
        <div><label :for="uid+'-prompt'">完整提示token数</label><input :id="uid+'-prompt'" :value="prompt" type="number" min="0" max="16777216" step="1" @input="prompt=$event.target.value;edited()" :aria-invalid="!budget.valid" :aria-describedby="uid+'-help'"></div>
        <div><label :for="uid+'-output'">输出预留token数</label><input :id="uid+'-output'" :value="output" type="number" min="0" max="16777216" step="1" @input="output=$event.target.value;edited()" :aria-invalid="!budget.valid" :aria-describedby="uid+'-help'"></div>
      </div>
      <p :id="uid+'-help'" class="cc-note">填写0至16777216的整数。预算通过仅说明数值没有超过所选声明，仍需检查后端、容量与任务质量。</p>
      <p v-if="!budget.valid" role="alert" class="cc-error">{{budget.error}}</p>
      <div v-else aria-live="polite">
        <p class="cc-total"><span>提示 + 输出预留</span><strong data-value="total">{{n(budget.total)}}<small> token</small></strong></p>
        <div class="cc-scroll" role="region" tabindex="0" aria-label="长度声明与余量对照，可横向滚动"><table><caption>余量为负表示超出；两声明门是本实验的保守规则。</caption><thead><tr><th scope="col">检查口径</th><th scope="col">上限</th><th scope="col">余量</th><th scope="col">结果</th></tr></thead><tbody><tr data-row="model"><th scope="row">模型配置</th><td data-col="limit">{{n(budget.modelLimit)}}</td><td data-col="remaining">{{n(budget.modelRemaining)}}</td><td data-col="fits">{{budget.modelFits?'通过':'超出'}}</td></tr><tr data-row="guard"><th scope="row">两声明门</th><td data-col="limit">{{n(budget.guard)}}</td><td data-col="remaining">{{n(budget.guardRemaining)}}</td><td data-col="fits">{{budget.guardFits?'通过':'超出'}}</td></tr></tbody></table></div>
        <p class="cc-condition" data-value="budget-explanation">tokenizer声明{{n(budget.tokenizerLimit)}}。{{budget.guardFits?'当前预留通过两份声明；这并非实际推理成功或正确作答的保证。':budget.modelFits?'模型声明仍有空间，但已越过tokenizer声明与本实验的保守门。':'当前预留也已超过模型配置上限。'}}不要将超出的请求悄悄截短后仍称为同一次实验。</p>
      </div>
    </template>
    <footer><span>修改条件后即时重算 · 不调用模型或服务</span><button type="button" @click="reset">复位本例</button></footer>
  </section>
</template>

<style scoped>
.chatglm-context-lab{--cc-ink:#285b67;--cc-warm:#94612c;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:4px solid var(--cc-ink);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);min-width:0}.chatglm-context-lab header,.chatglm-context-lab footer{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;font-size:12px;color:var(--vp-c-text-2)}.cc-kicker{font:600 12px/1.8 var(--vp-font-family-mono);color:var(--cc-ink)}.chatglm-context-lab h3{font-size:23px;line-height:1.5;margin:14px 0 18px}.chatglm-context-lab p{font-size:14px;line-height:1.9;overflow-wrap:anywhere}.cc-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px;margin:22px 0}.cc-controls>div{min-width:0}.cc-wide{grid-column:1/-1}.chatglm-context-lab label{display:block;font-size:13px;font-weight:600}.chatglm-context-lab :is(select,input){box-sizing:border-box;width:100%;min-height:44px;margin-top:8px;padding:10px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit;font-size:13px}.cc-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1px;background:var(--vp-c-divider);border:1px solid var(--vp-c-divider);margin:24px 0}.cc-metrics>div{background:var(--vp-c-bg);padding:16px 12px;min-width:0}.cc-metrics span{display:block;font-size:12px;line-height:1.8;overflow-wrap:anywhere}.cc-metrics strong,.cc-total strong{display:block;font:600 28px/1.8 var(--vp-font-family-mono);color:var(--cc-ink);overflow-wrap:anywhere}.chatglm-context-lab small{font-size:12px;font-weight:400}.cc-mapping ol{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:5px;list-style:none;margin:14px 0 22px;padding:0}.cc-mapping li{margin:0;padding:7px 2px;border:1px solid var(--vp-c-divider);text-align:center;font:11px/1.8 var(--vp-font-family-mono);min-width:0}.cc-mapping li span,.cc-mapping li strong{display:block}.cc-shade-0{background:color-mix(in srgb,var(--cc-ink) 10%,var(--vp-c-bg))}.cc-shade-1{background:var(--vp-c-bg)}.cc-shade-2{background:color-mix(in srgb,var(--cc-warm) 13%,var(--vp-c-bg))}.cc-shade-3{background:var(--vp-c-bg-alt)}.cc-condition{border-left:3px solid var(--cc-warm);padding-left:12px}.chatglm-context-lab .cc-note{font-size:12px;color:var(--vp-c-text-2)}.cc-total{padding:10px 0}.cc-total>span{font-size:12px}.cc-error{padding:12px;border:1px solid var(--cc-warm)}.cc-scroll{max-width:100%;overflow:auto;margin:22px 0}.chatglm-context-lab table{display:table;width:100%;margin:0;border-collapse:collapse;white-space:nowrap;font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-mono)}.chatglm-context-lab caption{text-align:left;white-space:normal;padding:0 0 12px;color:var(--vp-c-text-2);font:calc(var(--ev-table-unit) * 12)/1.8 var(--vp-font-family-base)}.chatglm-context-lab :is(td,th){min-width:0;padding:10px 8px;border:1px solid var(--vp-c-divider);text-align:right}.chatglm-context-lab th:first-child{text-align:left;font-family:var(--vp-font-family-base)}.chatglm-context-lab tr,.chatglm-context-lab tr:nth-child(2n){background:var(--vp-c-bg)}.chatglm-context-lab footer{margin-top:22px;padding-top:18px;border-top:1px solid var(--vp-c-divider)}.chatglm-context-lab button{min-height:44px;padding:10px 14px;border:1px solid var(--cc-ink);border-radius:3px;background:var(--vp-c-bg);color:var(--cc-ink);font:600 13px var(--vp-font-family-base);cursor:pointer}.chatglm-context-lab :is(select,input,button,.cc-scroll):focus-visible{outline:3px solid var(--cc-ink);outline-offset:3px}
:global(.dark .chatglm-context-lab){--cc-ink:#91cbd5;--cc-warm:#e7b779}
@media(max-width:640px){.chatglm-context-lab{padding:18px 14px}.chatglm-context-lab h3{font-size:20px}.cc-controls,.cc-metrics{grid-template-columns:1fr}.cc-mapping ol{grid-template-columns:repeat(4,minmax(0,1fr))}.chatglm-context-lab :is(td,th){padding:8px 6px}}
</style>
