<script setup>
import { computed, ref, useId, watch } from 'vue'
import { structures, shapeLedger } from '../utils/seed-oss-lab.mjs'
const uid = useId(), model = ref('official'), context = ref(524288), batch = ref(1)
watch(model, key => { context.value = structures[key].contexts.at(-1) }, { flush: 'sync' })
const row = computed(() => shapeLedger(model.value, context.value, batch.value))
const number = n => n.toLocaleString('en-US')
</script>
<template>
 <section class="branch-lab oss-lab" data-oss-shape :aria-labelledby="uid+'-title'">
  <header>01 / 投影账本 <small>固定结构的容量算式</small></header>
  <h3 :id="uid+'-title'">先扩宽，再分头，最后回到残差宽度</h3>
  <label :for="uid+'-model'">比较哪套结构</label><select :id="uid+'-model'" v-model="model" data-control="oss-model"><option v-for="(s,key) in structures" :key="key" :value="key">{{s.label}}</option></select>
  <ol class="projection" aria-label="查询投影路径"><li><span>输入状态</span><strong>{{row.hidden}}</strong></li><li><span>查询投影</span><strong>{{row.q}}</strong></li><li><span>分成查询头</span><strong>{{row.qHeads}} × {{row.headDim}}</strong></li><li><span>输出投影</span><strong>{{row.hidden}}</strong></li></ol>
  <p data-value="oss-shape" aria-live="polite">K、V各为{{row.kv}}维；每{{row.sharedQueries}}个查询头共享一组K/V。Q权重{{row.q}}×{{row.hidden}}，O权重{{row.hidden}}×{{row.q}}（输出×输入）。</p>
  <p class="branch-condition">如果套用“隐藏宽度÷头数”，会得到{{row.wrongHeadDim}}；这里配置指定的是{{row.headDim}}。分头发生在查询投影之后。</p>
  <div class="oss-controls"><div><label :for="uid+'-context'">完整保留的上下文token数</label><select :id="uid+'-context'" v-model.number="context" data-control="oss-context"><option v-for="n in structures[model].contexts" :key="n" :value="n">{{number(n)}}</option></select></div><div><label :for="uid+'-batch'">同时处理的序列数</label><select :id="uid+'-batch'" v-model.number="batch" data-control="oss-batch"><option v-for="n in [1,2,4]" :key="n" :value="n">{{n}}</option></select></div></div>
  <p class="oss-big" aria-live="polite" data-value="oss-cache">{{number(row.cacheBytes)}} 字节 <span>≈ {{(row.cacheBytes/2**30).toLocaleString('en-US',{maximumFractionDigits:6})}} GiB</span></p>
  <p>2（K/V）×{{row.layers}}层×{{row.kvHeads}}组×{{row.headDim}}维×{{number(context)}}位置×{{row.bytes}}字节×{{batch}}序列。</p>
  <p class="branch-note">这是完整稠密KV的容量估算，不是内存实测，也不包含权重与临时工作区。大模型按BF16每元素2字节，小模型按FP32每元素4字节；当前控件不改变精度或模型能力。</p>
 </section>
</template>
<style scoped src="./seed-oss-lab.css"></style>
