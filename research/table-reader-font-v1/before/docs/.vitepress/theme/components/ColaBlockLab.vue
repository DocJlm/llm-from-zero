<script setup>
import { computed, ref, useId, watch } from 'vue'
import { blockLedger, eventLabel } from '../utils/cola-lab.mjs'
const uid=useId(),prefix=ref(3),budget=ref(5),block=ref(4),patch=ref(1),steps=ref(3),eos=ref(-1),cursor=ref(0)
const plan=computed(()=>{try{return {result:blockLedger({prefix:prefix.value,budget:budget.value,block:block.value,patch:patch.value,steps:steps.value,eos:eos.value}),error:null}}catch(e){return {result:null,error:e.message}}})
const result=computed(()=>plan.value.result),event=computed(()=>result.value?.events[cursor.value-1]??null)
watch([prefix,budget,block,patch,steps,eos],()=>{cursor.value=0},{flush:'sync'})
const labels={encode:'前缀编码',prefill:'历史预填',denoise:'两分支去噪',commit:'干净块提交',decode:'块解码'}
function reset(){prefix.value=3;budget.value=5;block.value=4;patch.value=1;steps.value=3;eos.value=-1;cursor.value=0}
function short(){reset();eos.value=1}
function tokenLabel(t){return t.startsWith('prefix-')?'提示'+t.slice(7):t.startsWith('token-')?'新'+t.slice(6):t}
</script>
<template>
  <section class="cola-lab" data-cola-block :aria-labelledby="uid+'-title'">
    <header>02 / 返回多少，计算多少 <span>固定符号流程 · 不是速度测试</span></header>
    <h3 :id="uid+'-title'">一块算完，可能只返回其中一个词</h3>
    <p class="cola-note">block以latent位置计，patch把每个latent对应到几个token；预算只数新token，EOS也占一个。这里采用本书的严格返回合同。</p>
    <div class="cola-actions"><button type="button" @click="reset">重置为3个提示、5个新词</button><button type="button" @click="short">第二个新词就是EOS</button></div>
    <div class="cola-controls">
      <label :for="uid+'-prefix'">前缀token数：{{prefix}}<input :id="uid+'-prefix'" v-model.number="prefix" type="range" min="0" max="16" step="1" /></label>
      <label :for="uid+'-budget'">新token预算：{{budget}}<input :id="uid+'-budget'" v-model.number="budget" type="range" min="0" max="12" step="1" /></label>
      <label :for="uid+'-block'">每块latent数<select :id="uid+'-block'" v-model.number="block"><option :value="2">2</option><option :value="4">4</option><option :value="8">8</option></select></label>
      <label :for="uid+'-patch'">每latent的token数<select :id="uid+'-patch'" v-model.number="patch"><option :value="1">1</option><option :value="2">2</option></select></label>
      <label :for="uid+'-steps'">每块去噪步数<select :id="uid+'-steps'" v-model.number="steps"><option :value="1">1</option><option :value="3">3</option><option :value="8">8</option></select></label>
      <label :for="uid+'-eos'">EOS出现位置<select :id="uid+'-eos'" v-model.number="eos"><option :value="-1">不出现EOS</option><option :value="0">第1个新token</option><option :value="1">第2个新token</option><option :value="4">第5个新token</option></select></label>
    </div>
    <p v-if="plan.error" class="cola-error" role="alert" data-cola-error>{{plan.error}}这组参数没有生成账本，也不会继续显示旧结果。</p>
    <template v-else>
      <div class="cola-stats" aria-live="polite"><p>完整计划的调用总数<strong data-cola-calls>{{result.events.length}}</strong><span>{{result.blocks.length}}块，每块容量{{result.width}} token</span></p><p>实际返回的新token数<strong data-cola-returned>{{result.returned.length}}</strong><span>按{{result.reason==='eos'?'EOS':'预算'}}结束；不会返回同块多余尾部</span></p></div>
      <ul class="cola-counts" aria-label="分项调用账本"><li v-for="(count,key) in result.counts" :key="key">{{labels[key]}} <strong :data-count-kind="key">{{count}}</strong></li></ul>
      <label :for="uid+'-cursor'">已推进调用：{{cursor}} / {{result.events.length}}<input :id="uid+'-cursor'" v-model.number="cursor" type="range" min="0" :max="result.events.length" step="1" :disabled="!result.events.length" /></label>
      <div class="cola-actions"><button type="button" :disabled="cursor===0" @click="cursor--">上一步</button><button type="button" :disabled="cursor===result.events.length" @click="cursor++">下一步</button></div>
      <p class="cola-verdict" aria-live="polite" data-cola-event>{{eventLabel(event)}}{{!result.events.length?' 预算为零，没有编码、预填或生成调用。':''}}</p>
      <h4>完整参照：每块解码后得到什么</h4>
      <p class="cola-note">下表预先列出固定轨迹的结果，不随步骤假装运行模型。“提示”是已有内容；“新0”从第一个新token开始编号。返回行保留EOS本身，丢弃之后的尾部。</p>
      <ol class="cola-blocks" data-cola-blocks><li v-for="row in result.blocks" :key="row.block_index"><strong>第{{row.block_index+1}}块</strong><div><span>整块解码</span><div class="cola-tokens"><code v-for="(t,i) in row.raw_decoded" :key="i" :class="{known:t.startsWith('prefix-'),end:t==='EOS'}">{{tokenLabel(t)}}</code></div></div><div><span>本块返回</span><div class="cola-tokens"><code v-for="(t,i) in row.accepted" :key="i">{{tokenLabel(t)}}</code></div></div><small>提交后缓存：{{row.cache_after}}个latent位置</small></li></ol>
      <p class="cola-note">先完成去噪、提交和解码，才知道哪些新token应该返回。提前EOS能阻止后续块，却不能撤销本块已经发生的计算；调用数不能直接换算成耗时。</p>
    </template>
  </section>
</template>
<style scoped src="./cola-lab.css"></style>
