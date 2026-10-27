<script setup>
import {computed,ref,useId} from 'vue'
import {noticeExample} from '../utils/translation-lab.mjs'
const uid=useId(),negation=ref(false),unit=ref(false),variable=ref(false),quantityType=ref(false),missing=ref(false)
const result=computed(()=>noticeExample({negation:negation.value,unit:unit.value,variable:variable.value,quantityType:quantityType.value,missing:missing.value}))
function reset(){negation.value=false;unit.value=false;variable.value=false;quantityType.value=false;missing.value=false}
</script>
<template>
 <section class="branch-lab translation-contract" data-translation-contract :aria-labelledby="uid+'-title'">
  <header><span>01 / 同一条输出，逐门检查</span><small>原创手写对照 · 不调用模型</small></header>
  <h3 :id="uid+'-title'">格式正确，意思就一定正确吗</h3>
  <p class="source-notice">Members must not renew pass {pass_id} within 8 hours.</p>
  <p>要求只翻译JSON里的notice；保留变量，以及id、qty、allowed的值和类型。勾选一种修改，观察它会影响哪些检查。</p>
  <fieldset><legend>故意改变一处</legend>
   <label><input v-model="negation" data-control="notice-negation" type="checkbox">把“不得”改成“可以”</label>
   <label><input v-model="unit" data-control="notice-unit" type="checkbox">把“小时”改成“天”</label>
   <label><input v-model="variable" data-control="notice-variable" type="checkbox">把notice中的变量改成{ticket_id}</label>
   <label><input v-model="quantityType" data-control="notice-type" type="checkbox">把qty的数字8改成字符串“8”</label>
   <label><input v-model="missing" data-control="notice-missing" type="checkbox">没有收到输出</label>
  </fieldset>
  <pre class="notice-output" data-value="notice-output" :aria-label="missing?'缺失输出':'当前手写JSON译文'"><code>{{missing?'（无输出，仍保留这条输入）':result.output}}</code></pre>
  <ul class="notice-gates" aria-live="polite">
   <li v-for="(label,key) in {semantic:'事实与编号',placeholder:'占位符',structure:'JSON结构与不译字段'}" :key="key" :class="{passed:result.gates[key]}"><span>{{label}}</span><strong :data-value="'notice-'+key">{{result.gates[key]?'通过':'未通过'}}</strong></li>
  </ul>
  <p class="branch-condition" aria-live="polite" data-value="notice-joint">联合通过：{{result.joint?'1/1':'0/1'}}。同一条输出必须通过全部检查；缺失不会缩小分母。</p>
  <p class="branch-note">这里检查的是预先定义的手写修改：变量改名同时改变编号含义，因此可能触发两个门。它不是能评价任意句子的翻译器或裁判。Lab156另用独立受限语法解析器；自由改写解析不了时单列未知。</p>
  <button @click="reset">恢复正确对照</button>
 </section>
</template>
<style scoped>
.translation-contract{border-top:3px solid #267b80}.source-notice{font-family:Georgia,serif;font-size:1.14rem;padding:.8rem 1rem;border-left:3px solid #267b80;background:var(--vp-c-bg);overflow-wrap:anywhere}.translation-contract fieldset{border:0;padding:0;margin:1rem 0}.translation-contract legend{font-weight:650;margin-bottom:.6rem}.translation-contract label{display:flex;align-items:flex-start;gap:.6rem;line-height:1.7;padding:.4rem 0;font-size:.9rem}.translation-contract input{flex:none;margin-top:.35rem;width:17px;height:17px;accent-color:#267b80}.notice-output{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:8px;padding:1rem;font-size:.84rem;line-height:1.7}.notice-output code{background:none;padding:0}.notice-gates{list-style:none!important;padding:0!important;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.6rem}.notice-gates li{margin:0!important;padding:.7rem;border-top:3px solid #ae5d35;background:var(--vp-c-bg)}.notice-gates li.passed{border-color:#267b80}.notice-gates span,.notice-gates strong{display:block;font-size:.82rem}.notice-gates strong{margin-top:.5rem;font-size:.97rem}@media(max-width:550px){.notice-gates{grid-template-columns:1fr}.notice-gates li{display:flex;justify-content:space-between;gap:.7rem}.notice-gates strong{margin-top:0}}
</style>
