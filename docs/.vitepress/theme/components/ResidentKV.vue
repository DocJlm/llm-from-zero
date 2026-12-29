<script setup>
import { computed, ref } from 'vue'
import { gib, residentKV } from '../utils/resident-kv.mjs'
const count = ref(8)
const capacity = ref(2048)
const cost = computed(() => residentKV(count.value, capacity.value))
const scale = bytes => (100 * bytes / (25 * 2 ** 30)) + '%'
</script>

<template>
  <section class="study resident-kv" aria-label="1B 全量训练与独立参考和生成权重的已知载荷">
    <div class="tools">
      <label>并发
        <select v-model.number="count">
          <option v-for="n in [8,16,32]" :key="n" :value="n">{{ n }} 条</option>
        </select>
      </label>
      <label>每条总容量
        <select v-model.number="capacity">
          <option v-for="n in [2048,3072,4096]" :key="n" :value="n">{{ n }}</option>
        </select>
      </label>
    </div>
    <div role="status" aria-atomic="true">
      <p class="quiet">假设可用 24 GiB，竖线标出容量上限。</p>
      <div class="meter" aria-hidden="true">
        <i :style="{width:scale(cost.weights)}" />
        <i :style="{width:scale(cost.cache)}" />
      </div>
      <div class="kv"><span>训练状态、参考与生成权重</span><b>{{ gib(cost.weights) }} GiB</b></div>
      <div class="kv cached"><span>生成 KV 缓存</span><b>{{ gib(cost.cache) }} GiB</b></div>
      <div class="kv"><span>已列项合计</span><b>{{ gib(cost.total) }} GiB</b></div>
      <div class="kv remaining"><span>{{ cost.remaining < 0 ? '已超出' : '尚余' }}</span>
        <b>{{ gib(Math.abs(cost.remaining)) }} GiB</b>
      </div>
      <p v-if="cost.remaining < 0">已列项就装不下。可减少并发，再看缓存一行。</p>
      <p v-else>还要放激活、工作区和运行时等。需要测量各阶段峰值，才能判断能否运行。</p>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools select { min-height:44px; }
.meter { display:flex; position:relative; height:1.1em; background:var(--tint); margin:1em 0; }
.meter::after { content:''; position:absolute; left:96%; inset-block:-.3em; border-left:2px solid var(--vp-c-text-1); }
.meter i { background:var(--mark); }
.meter i + i { background:var(--alt); }
.kv { margin:.45em 0; }
.kv b { white-space:nowrap; }
.meter + .kv b { color:var(--mark); }
.cached b { color:var(--alt); }
.remaining { padding-top:.6em; border-top:1px solid var(--vp-c-divider); }
</style>
