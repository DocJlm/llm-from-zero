<script setup>
import { computed, ref, useId } from 'vue'
import { resourceModels,resourceState } from '../utils/mistral-general.mjs'
const uid=useId(),model=ref('small4'),tokens=ref(262144),batch=ref(1),bytes=ref(2),draft=ref(false)
const state=computed(()=>resourceState(model.value,tokens.value,batch.value,bytes.value,draft.value))
const gib=x=>x.toLocaleString('en-US',{maximumFractionDigits:5}),number=x=>x.toLocaleString('en-US')
function reset(){model.value='small4';tokens.value=262144;batch.value=1;bytes.value=2;draft.value=false}
</script>
<template>
  <section class="mg-lab" data-mistral-resource :aria-labelledby="uid+'-title'">
    <header>02 / 保存历史的账本<span>固定配置的逻辑 KV 元素；不是峰值显存或速度实测</span></header>
    <h3 :id="uid+'-title'">多留一段历史，要多存多少数</h3>
    <div class="mg-controls">
      <label :for="uid+'-model'">采用配置<select :id="uid+'-model'" v-model="model" data-resource-model><option v-for="(m,key) in resourceModels" :key="key" :value="key">{{m.name}}</option></select></label>
      <label :for="uid+'-tokens'">已缓存 token 数<select :id="uid+'-tokens'" v-model.number="tokens" data-resource-tokens><option v-for="n in [8192,32768,131072,262144]" :key="n" :value="n">{{number(n)}}</option></select></label>
      <label :for="uid+'-batch'">同长度序列数<select :id="uid+'-batch'" v-model.number="batch" data-resource-batch><option v-for="n in [1,2,4]" :key="n" :value="n">{{n}}</option></select></label>
      <label :for="uid+'-bytes'">每个缓存元素字节<select :id="uid+'-bytes'" v-model.number="bytes" data-resource-bytes><option :value="2">2 字节，例如 BF16</option><option :value="4">4 字节，例如 FP32</option></select></label>
    </div>
    <label class="mg-check"><input v-model="draft" data-resource-draft type="checkbox" />加上同长度辅助 draft 的逻辑 KV</label>
    <p class="mg-note">{{state.model.description}}，再乘长度、序列数和字节数。假设所有所列层都保存这么长的历史；实际缓存布局与支持精度由后端决定。</p>
    <div class="mg-totals" role="status" aria-live="polite"><div><span>目标模型 KV</span><b data-resource-main>{{gib(state.mainGiB)}} GiB</b></div><div><span>额外 draft KV</span><b data-resource-extra>{{gib(state.draftGiB)}} GiB</b></div><div><span>两者 KV 合计</span><b data-resource-total>{{gib(state.totalGiB)}} GiB</b></div></div>
    <p v-if="draft" data-resource-parameters>另有 {{number(state.draftParameters)}} 个 draft 参数（按所读结构计算，排除共享输入/输出表）。这份权重账没有计入上面的 KV 合计。</p>
    <p class="mg-note">主模型权重、视觉模块、展开 K/V、注意力临时量、量化 scale 和运行时缓冲都不在这份 KV 数字中。三个模型结构与能力不同，这不是公平性能对比；draft 有额外开销，是否提速还取决于验证和接受情况。</p>
    <button type="button" data-resource-reset @click="reset">恢复 Small4 单序列 BF16</button>
  </section>
</template>
<style scoped src="./mistral-general-lab.css"></style>
