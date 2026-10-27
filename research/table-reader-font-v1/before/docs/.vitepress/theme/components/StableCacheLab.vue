<script setup>
import {computed,ref,useId,watch} from 'vue'
import {cacheCase} from '../utils/stable-block-lab.mjs'
const uid=useId(),prompt=ref(5),steps=ref(8),cursor=ref(0)
const result=computed(()=>cacheCase(prompt.value,steps.value))
watch([prompt,steps],()=>{cursor.value=0},{flush:'sync'})
const event=computed(()=>result.value.events[cursor.value-1]??null)
const tokens=computed(()=>event.value?.tokens??Array.from({length:prompt.value+8},(_,i)=>i<prompt.value?'p'+i:null))
const phases={prefill:'提示预填',denoise:'去噪并裁掉临时缓存',commit:'干净块回填'}
function reset(){prompt.value=5;steps.value=8;cursor.value=0}
</script>
<template>
 <section class="stable-lab" data-stable-cache :aria-labelledby="uid+'-title'">
  <header>02 / 跟着一块走 <span>原创符号流程 · 调用数不是耗时</span></header>
  <h3 :id="uid+'-title'">先填完，再把干净内容留在缓存里</h3>
  <p class="stable-note">固定输出8个符号、每块4个位置；优先填最右的未知位置。p表示提示，g表示生成标签，空框表示待填。这里没有模型、置信度、EOS或阈值筛选。</p>
  <div class="stable-controls">
   <label :for="uid+'-prompt'">提示长度：{{prompt}}<input :id="uid+'-prompt'" v-model.number="prompt" type="range" min="0" max="8" step="1" /></label>
   <label :for="uid+'-steps'">steps预算<select :id="uid+'-steps'" v-model.number="steps"><option :value="4">4</option><option :value="8">8</option><option :value="16">16</option></select></label>
  </div>
  <div class="stable-stats"><p>完整调用数<strong data-cache-total>{{result.total_calls}}</strong><span>预填{{result.prefill_calls}}＋去噪{{result.denoise_calls}}＋回填{{result.commit_calls}}</span></p><p>不含预填的nfe式计数<strong data-cache-nfe>{{result.nfe_style_count}}</strong><span>每基础块预算{{result.rounds_per_base_block}}轮，空轮跳过</span></p></div>
  <label :for="uid+'-cursor'">已完成调用：{{cursor}} / {{result.total_calls}}<input :id="uid+'-cursor'" v-model.number="cursor" type="range" min="0" :max="result.total_calls" step="1" /></label>
  <div class="stable-actions"><button type="button" :disabled="cursor===0" @click="cursor--">上一步</button><button type="button" :disabled="cursor===result.total_calls" @click="cursor++">下一步</button><button type="button" @click="reset">重置为5个提示、8步</button></div>
  <p class="stable-verdict" aria-live="polite" data-cache-event>{{event?phases[event.phase]+'：处理位置'+event.start+'–'+(event.end-1)+'。':'尚未调用。'}}{{event?'临时处理至长度'+event.temporary_cache_length+'，保留缓存长度'+event.cache_after+'。':'生成位置仍待填。'}}</p>
  <div class="stable-tokens" aria-label="逐位置状态">
   <div v-for="(token,i) in tokens" :key="i" :class="{cached:i<(event?.cache_after??0),active:event&&i>=event.start&&i<event.end,boundary:i%4===0}"><small>{{i}}</small><code>{{token??'□'}}</code><span>{{i<(event?.cache_after??0)?'已缓存':i<prompt?'提示':token===null?'待填':'已填'}}</span></div>
  </div>
  <p class="stable-note">粗左线标出绝对位置的块边界。边框标出本次处理范围，深底与文字标记已保留缓存。每次去噪后临时缓存被裁掉；只在整块干净后回填，后续块才复用它。</p>
 </section>
</template>
<style scoped src="./stable-block-lab.css"></style>
