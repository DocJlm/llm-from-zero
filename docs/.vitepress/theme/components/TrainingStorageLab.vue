<script setup>
import { computed, ref } from 'vue'
import stages from '../data/training-storage.json'

import { storagePair } from '../utils/storage-pair.mjs'

const selected = ref(1)
const stage = computed(() => stages[selected.value])
const labels = {initialized:'初始状态', forward_and_loss:'前向与损失结束', backward:'反向结束', optimizer_step:'优化器更新结束', zero_grad:'清除梯度后', drop_outputs:'删除输出引用后'}
const categories = [
  ['parameters','权重'], ['gradients','梯度'], ['optimizer_moments','两个 Adam 矩'],
  ['optimizer_step','步数标量'], ['retained_outputs','保留的输出'], ['buffers','缓冲'],
  ['inputs','输入'], ['targets','目标']
]
const pair = computed(() => storagePair(stages, selected.value))
const shared = computed(() => stage.value.owned + stage.value.packed - stage.value.union)
</script>

<template>
  <section class="storage-lab" aria-label="两步训练的存储记录">
    <h3>这一刻，哪些数组还在？</h3>
    <label>观察时点
      <select v-model.number="selected">
        <option v-for="(s,i) in stages" :key="i" :value="i">{{ s.update ? '第 '+s.update+' 步 · ' : '' }}{{ labels[s.phase] }}</option>
      </select>
    </label>
    <dl class="storage-grid">
      <div v-for="[key,name] in categories" :key="key"><dt>{{ name }}</dt><dd>{{ stage.categories[key] ?? 0 }} B</dd></div>
    </dl>
    <p>优化器已为 <strong>{{ stage.entries }}</strong> 个参数对象建立状态。上表是各类对象的逻辑字节数。</p>
    <p class="union" role="status">已知对象 {{ stage.owned }} B + 为反向保留的存储 {{ stage.packed }} B − 两组共用 {{ shared }} B = 去重后 {{ stage.union }} B。</p>
    <div v-if="pair" class="compare">
      <button type="button" @click="selected = pair.index">看第 {{ pair.other }} 步同一阶段</button>
      <p class="delta">{{ pair.delta ? '第 2 步的并集比第 1 步多 ' + pair.delta + ' B。' : '两步在这个阶段的存储并集一样大。' }}</p>
    </div>
    <p v-else class="delta">初始化只有一次。选一个训练阶段，就能对照两步的记录。</p>
    <p>这里只数观察器列出的存储。两个时点的并集一样大，也可能存放了不同的数值。</p>
  </section>
</template>

<style scoped>
.storage-lab { container-type: inline-size; margin: 1.4rem 0; padding: 1rem; background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: .65rem; }
.storage-lab h3 { margin: 0 0 .7rem; }
.storage-lab label { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; font-weight: 600; }
.storage-lab select, .compare button { font: inherit; min-height: 44px; }
.compare button { cursor: pointer; color: var(--vp-c-brand-1); border: 1px solid currentColor; border-radius: .4rem; padding: .3rem .6rem; }
.storage-lab :is(button,select):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 3px; }
.storage-lab select { width: min(100%, 16em); box-sizing: border-box; appearance: auto; padding: .3rem .5rem; border: 1px solid var(--vp-c-divider); background: var(--vp-c-bg); color: var(--vp-c-text-1); border-radius: .3rem; max-width: 100%; }
.storage-grid { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,7.5rem),1fr)); gap: .4rem; margin: 1rem 0 .6rem; }
.storage-grid div { padding: .4rem .6rem; background: var(--vp-c-bg); }
.storage-grid dt { font-size: .85rem; }
.storage-grid dd { margin: 0; font-weight: 650; font-variant-numeric: tabular-nums; }
.storage-lab p { margin: .55rem 0; }
.union { padding: .4rem .6rem; border-left: 3px solid var(--vp-c-brand-1); }
@container (max-width: 21rem) {
  .storage-lab select { width: 100%; font-size: min(1em, 6.9cqi); padding-inline: .3em; }
  .storage-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .storage-grid div { padding: .4rem; }
}
</style>
