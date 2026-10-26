<script setup>
import { computed, ref, useId, watch } from 'vue'
import { atoms, codeLabels, proofCases, proofTrace, proofView, statusLabels } from '../utils/proof-lab.mjs'
const uid=useId(),selected=ref('direct'),cursor=ref(0)
const full=computed(()=>proofTrace(selected.value)),view=computed(()=>proofView(selected.value,cursor.value))
watch(selected,()=>{cursor.value=0},{flush:'sync'})
function reset(){selected.value='direct';cursor.value=0}
function atomLabel(atom){
  if(full.value.case.kind==='countermodel')return cursor.value>0?(view.value.known.includes(atom)?'真':'假'):(atom==='A'?'原始事实':'待核')
  return view.value.known.includes(atom)?'有依据':'待核'
}
</script>
<template>
  <section class="proof-lab" data-proof-dependency :aria-labelledby="uid+'-title'">
    <header>01 / 从事实走到目标 <span>原创有限规则 · 逐项检查</span></header>
    <h3 :id="uid+'-title'">末尾写了D，证据就真的支持D吗？</h3>
    <label :for="uid+'-case'">选择一份待检查的证据
      <select :id="uid+'-case'" v-model="selected"><option v-for="c in proofCases" :key="c.id" :value="c.id">{{c.label}}</option></select>
    </label>
    <p class="proof-note">{{full.case.description}}这是预先写好的教学候选，灰色步骤尚未检查。</p>
    <div class="proof-contract"><p>原始事实 <strong>A</strong></p><p>当前目标 <strong data-proof-target>{{full.case.target}}</strong></p><p>允许规则 <span>A → B；B → C；C → D；C → B</span></p></div>
    <p class="proof-note">{{full.case.kind==='countermodel'?(cursor?'已经核对的赋值（真/假）':'尚未检查赋值；A是原始事实'):'当前已有依据的卡片'}}：</p>
    <ul class="proof-atoms" :aria-label="full.case.kind==='countermodel'?'赋值中的真假':'已有依据的命题'"><li v-for="atom in atoms" :key="atom" :class="{established:view.known.includes(atom),target:atom===full.case.target,falseValue:full.case.kind==='countermodel'&&cursor>0&&!view.known.includes(atom)}" :data-proof-atom="atom" :data-established="view.known.includes(atom)" :data-proof-atom-state="atomLabel(atom)"><b>{{atom}}</b><span>{{atomLabel(atom)}}{{atom===full.case.target?' · 目标':''}}</span></li></ul>
    <label :for="uid+'-cursor'">已检查：{{cursor}} / {{full.trace.length}}
      <input :id="uid+'-cursor'" v-model.number="cursor" type="range" min="0" :max="full.trace.length" step="1" />
    </label>
    <div class="proof-actions"><button type="button" :disabled="cursor===0" @click="cursor--">上一步</button><button type="button" :disabled="cursor===full.trace.length" @click="cursor++">下一步</button><button type="button" @click="cursor=full.trace.length">完成这份检查</button><button type="button" @click="reset">重置为完整三步链</button></div>
    <ol class="proof-timeline" aria-label="证据检查记录"><li v-for="(row,index) in full.trace" :key="row.stage" :class="index<cursor?row.status:'pending'" :data-proof-stage="row.stage" :data-stage-status="index<cursor?row.status:'pending'"><span class="proof-step-number">{{index+1}}</span><div><strong>{{row.label}}</strong><span class="proof-step-state">{{index>=cursor?'尚未检查':row.status==='passed'?'通过':'拒绝'}}</span><p>{{index<cursor?row.detail:'还没有为这一项给出核验结果。'}}</p></div></li></ol>
    <div class="proof-verdict" :class="{rejected:view.status==='invalid'}" role="status" aria-live="polite"><strong data-proof-status>{{statusLabels[view.status]}}</strong><p data-proof-message>{{view.message}}</p></div>
    <p class="proof-note">这项交互演示依赖与目标检查。下载包还核完整任务、上下文和计划身份，并用256种赋值独立核结论。缓存里的真实证明必须保留，不能只留下“已证”标签。</p>
  </section>
</template>
<style scoped src="./proof-lab.css"></style>
