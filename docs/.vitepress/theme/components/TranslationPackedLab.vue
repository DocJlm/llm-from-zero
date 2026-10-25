<script setup>
import {computed,ref,useId} from 'vue'
import {packedBudget,showBytes,showNumber} from '../utils/translation-lab.mjs'
const uid=useId(),bits=ref(4),group=ref(64),columns=ref(128),result=computed(()=>packedBudget({bits:bits.value,group:group.value,columns:columns.value}))
const parts=computed(()=>[{key:'packed',label:'权重码（含填充）'},{key:'scales',label:'FP32尺度'},{key:'unquantized',label:'保留FP32参数'},{key:'metadata',label:'元数据与容器预算'}])
</script>
<template>
 <section class="branch-lab translation-packed" data-translation-packed :aria-labelledby="uid+'-title'">
  <header><span>03 / 字节账一项项加</span><small>假想矩阵 · 存储预算</small></header>
  <h3 :id="uid+'-title'">4位权重，整个文件就一定缩小八倍吗</h3>
  <p>设矩阵有1024行，另外2048个参数保留FP32；元数据与容器合计暂预算4096字节。每行单独分组，不够一组时补齐，尺度每组4字节。</p>
  <div class="branch-controls"><label :for="uid+'-bits'">权重位数<select :id="uid+'-bits'" v-model.number="bits" data-control="packed-bits"><option :value="4">4 bit</option><option :value="8">8 bit</option></select></label><label :for="uid+'-group'">每组权重个数<select :id="uid+'-group'" v-model.number="group" data-control="packed-group"><option v-for="n in [16,32,64,128]" :key="n" :value="n">{{n}}个</option></select></label><label :for="uid+'-columns'">每行权重个数<select :id="uid+'-columns'" v-model.number="columns" data-control="packed-columns"><option :value="128">128：恰好分满</option><option :value="130">130：需要补齐</option></select></label></div>
  <dl class="byte-ledger" aria-live="polite"><div v-for="part in parts" :key="part.key"><dt>{{part.label}}</dt><dd :data-value="'packed-'+part.key">{{showBytes(result[part.key])}} B</dd></div><div class="byte-total"><dt>合计</dt><dd data-value="packed-total">{{showBytes(result.total)}} B</dd></div></dl>
  <p class="branch-condition" aria-live="polite" data-value="packed-summary">{{showBytes(result.weights)}}个原始矩阵权重，补{{showBytes(result.padding)}}个位置，共{{showBytes(result.groups)}}个尺度。原FP32张量{{showBytes(result.fp32)}}字节，约为本预算的{{showNumber(result.ratio,2)}}倍。</p>
  <p class="branch-note">小组会增加尺度数量，大组可能增加行末填充，也可能让量化误差更大。这个算例只算存储，不预测误差；4096字节是人为预算，Lab156真实包另有逐项实测。回读成FP32运行时，激活、缓存和加载副本还要另外计，不能套用这个文件比例。</p>
  <button @click="bits=4;group=64;columns=128">恢复4位、每组64个</button>
 </section>
</template>
<style scoped>
.translation-packed{border-top:3px solid #566a9d}.byte-ledger{margin:1rem 0;background:var(--vp-c-bg);padding:.3rem 1rem;border:1px solid var(--vp-c-divider);border-radius:8px}.byte-ledger>div{display:flex;justify-content:space-between;gap:.75rem;padding:.7rem 0;border-bottom:1px solid var(--vp-c-divider);font-size:.88rem}.byte-ledger dt{line-height:1.7}.byte-ledger dd{margin:0;font-variant-numeric:tabular-nums;white-space:nowrap;line-height:1.7}.byte-ledger .byte-total{border:0;font-size:1rem;font-weight:700}.byte-total dd{color:var(--vp-c-brand-1)}@media(max-width:440px){.byte-ledger{padding:.3rem .6rem}.byte-ledger>div{font-size:.8rem;gap:.4rem}}
</style>
