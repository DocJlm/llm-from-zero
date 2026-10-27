<script setup>
import { computed, ref, useId, watch } from 'vue'
import examples from '../data/seed-oss-budget-examples.json'
import observed from '../data/seed-oss-observation.json'
import { selectBudgetCase } from '../utils/seed-oss-lab.mjs'
const uid = useId(), mode = ref('F'), budget = ref(3), reflection = ref(false), cursor = ref(9), actual = ref('F-16')
const row = computed(() => selectBudgetCase(examples.cases, mode.value, budget.value, reflection.value))
watch(row, r => { cursor.value = r.events.length }, { immediate: true, flush: 'sync' })
const prefix = computed(() => row.value.prefixes[cursor.value]), counts = computed(() => prefix.value.counts)
const real = computed(() => observed.conditions.find(x => x.condition === actual.value))
const kindName = { generated:'新生成', prefill:'预填', forced:'外部强制' }
</script>
<template>
 <section class="branch-lab oss-lab" data-oss-budget :aria-labelledby="uid+'-title'">
  <header>02 / 谁在数token <small>已知答案的脚本演示</small></header>
  <h3 :id="uid+'-title'">同一道题，三种“到点”</h3>
  <p>初值(2,4)，依次加3、交换、求和，终态(9,5)，校验值4。脚本知道正确答案，也会服从强制ANSWER；这是计数演示，不是神经模型推理。每个方块是一枚固定词表token。</p>
  <div class="oss-controls"><div><label :for="uid+'-mode'">控制方式</label><select :id="uid+'-mode'" v-model="mode" data-control="oss-mode"><option value="U">U · 不提示思考预算</option><option value="S">S · 只提示思考预算</option><option value="F">F · 到预算强制转入答案</option><option value="H">H · 到总上限直接截断</option></select></div><div><label :for="uid+'-budget'">{{mode==='H'?'总生成上限':'思考预算'}}</label><select :id="uid+'-budget'" v-model.number="budget" :disabled="mode==='U'" data-control="oss-budget"><option v-for="n in [0,3,7,16,32,64]" :key="n" :value="n">{{n}}</option></select></div></div>
  <label class="oss-check"><input v-model="reflection" type="checkbox" data-control="oss-reflection">在第一条状态后插入错误自报：已用2（实际5）</label>
  <p>{{mode==='U'?'U不使用思考预算，仍保留总生成上限128。':mode==='H'?'H只看总生成数，可能连答案一起截断。':'S/F另有总生成上限128；预填与外部强制另记。'}} 3和7是为观察半条状态而增加的演示档位，真实诊断档位为0/16/32/64。</p>
  <div class="oss-actions"><button type="button" @click="cursor=0">从头看</button><button type="button" :disabled="cursor===row.events.length" @click="cursor++">下一枚事件</button><button type="button" @click="cursor=row.events.length">看完整结果</button></div>
  <label :for="uid+'-cursor'">已查看{{cursor}} / {{row.events.length}}枚事件</label><input :id="uid+'-cursor'" v-model.number="cursor" type="range" :min="0" :max="row.events.length" step="1" data-control="oss-cursor">
  <ol class="token-tape" aria-label="输出事件及来源"><li v-for="(event,index) in row.events.slice(0,cursor)" :key="index" :class="event.kind"><code>{{event.token}}</code><small>{{kindName[event.kind]}}</small></li></ol>
  <div class="oss-ledger" aria-live="polite" data-value="oss-counts"><p>新生成<strong>{{counts.generated_tokens}}</strong></p><p>思考（含反思）<strong>{{counts.thinking_tokens}}</strong></p><p>其中反思<strong>{{counts.reflection_tokens}}</strong></p><p>预填<strong>{{counts.prefill_tokens}}</strong></p><p>外部强制<strong>{{counts.forced_tokens}}</strong></p></div>
  <p data-value="oss-script-result">{{cursor===row.events.length?(row.success?'脚本完整答案通过。':'脚本没有提交完整答案。'):'仍在查看前缀，尚不判定完整答案。'}} {{prefix.trace_fragment?'存在未写完的STATE片段。':''}} {{prefix.reflection_fragments?'存在未写完的REFLECT片段。':''}} 自报绝对误差：{{prefix.self_report_max_abs_error===null?'暂无完整声明':prefix.self_report_max_abs_error}}。</p>
  <h4>另看真实的12步诊断模型</h4><p>下面208份响应来自已保存的CPU运行，13条件各16题。上面的脚本控件不会改变这些记录。</p>
  <label :for="uid+'-real'">真实运行条件</label><select :id="uid+'-real'" v-model="actual" data-control="oss-actual"><option v-for="r in observed.conditions" :key="r.condition" :value="r.condition">{{r.condition}}</option></select>
  <p class="branch-condition" data-value="oss-real" aria-live="polite">{{real.condition}}：完整正确{{real.successes}}/{{real.denominator}}，格式通过{{real.format_successes}}/{{real.denominator}}；新生成{{real.generated_tokens}}，强制{{real.forced_tokens}}，预填{{real.prefill_tokens}}。控制器切换成功，仍不能替模型写正确答案。</p>
 </section>
</template>
<style scoped src="./seed-oss-lab.css"></style>
