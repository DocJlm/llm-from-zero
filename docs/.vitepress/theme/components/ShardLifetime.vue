<script setup>
import { computed, ref } from 'vue'
import { shardLifetime } from '../utils/shard-lifetime.mjs'
const rank = ref(0)
const point = ref(9)
const rows = computed(()=>shardLifetime(rank.value))
const current = computed(()=>rows.value[point.value])
const labels = ['本地参数片','一阶统计 m','二阶统计 v','临时完整参数','child 梯度片','归约输入','root 梯度片']
</script>

<template>
  <section class="study shard-lifetime" aria-label="Lab73 各阶段的活跃载荷">
    <div class="tools" role="group" aria-label="查看哪个进程">
      <button v-for="n in [0,1]" :key="n" :aria-pressed="rank===n" type="button" @click="rank=n">rank {{ n }}</button>
    </div>
    <p class="quiet">选一根柱子查明细。柱高按字节画，两边都从 0 到 352。每列代表一个时点，宽度不表示时长。</p>
    <div class="plot" role="group" aria-label="十二个观察点">
      <button type="button" v-for="(r,i) of rows" :key="i" :aria-pressed="point===i"
              :aria-label="(i+1)+' · '+r.name+' · '+r.total+' 字节'" @click="point=i">
        <span aria-hidden="true"><i :style="{height:100*r.total/352+'%'}"></i></span>
        {{ i+1 }}
      </button>
    </div>
    <div class="tools arrows">
      <button type="button" :disabled="point===0" @click="point--">上一个</button>
      <button type="button" :disabled="point===11" @click="point++">下一个</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="result kv"><strong>{{ point+1 }} · {{ current.name }}</strong><b>{{ current.total }} 字节</b></div>
      <div class="kv row" v-for="(label,i) of labels" :key="label" :class="{empty:!current.slots[i]}">
        <span>{{ label }}</span><span>{{ current.slots[i] }} 槽 · {{ current.bytes[i] }} 字节</span>
      </div>
    </div>
    <p class="quiet">每槽按 8 字节计算。第 4 项只列临时聚齐的参数，分片仍在第 1 项。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.plot { display:grid; grid-template-columns:repeat(12,minmax(0,1fr)); }
.study .plot button { min-width:0; padding:0; border:0; border-radius:0; font-size:.86em; }
.plot span { height:7.5em; display:flex; align-items:flex-end; margin:0 .15em .22em; background:var(--tint); }
.plot i { display:block; width:100%; background:var(--mark); }
.plot [aria-pressed=true] i { background:var(--alt); }
.plot [aria-pressed=true] { color:var(--alt); text-decoration:underline; }
.tools button { min-height:44px; }
.tools button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.arrows { margin-top:.65em; justify-content:space-between; }
.arrows button:disabled { color:var(--vp-c-text-3); cursor:default; }
.row { padding:.38em 0; border-bottom:1px solid var(--vp-c-divider); }
.row span:last-child { margin-left:auto; font-weight:600; }
.empty { color:var(--vp-c-text-2); }
@container (max-width:18em) { .study .plot button { font-size:.74em; } }
</style>
