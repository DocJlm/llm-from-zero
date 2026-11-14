<script setup>
import { computed, ref } from 'vue'
import stages from '../data/training-storage.json'

const selected = ref(1)
const stage = computed(() => stages[selected.value])
const labels = {initialized:'初始状态', forward_and_loss:'前向与损失结束', backward:'反向结束', optimizer_step:'优化器更新结束', zero_grad:'清除梯度后', drop_outputs:'删除输出引用后'}
const categories = [
  ['parameters','权重'], ['gradients','梯度'], ['optimizer_moments','两个 Adam 矩'],
  ['optimizer_step','步数标量'], ['retained_outputs','保留的输出'], ['buffers','缓冲'],
  ['inputs','输入'], ['targets','目标']
]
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
    <p>这里按实验在该时点能追踪到的底层存储计数。试着比较两次前向结束时，哪些数字变化了。</p>
  </section>
</template>

<style scoped>
.storage-lab { margin: 1.4rem 0; padding: 1rem; background: var(--vp-c-bg-soft); border: 1px solid var(--vp-c-divider); border-radius: .65rem; }
.storage-lab h3 { margin: 0 0 .7rem; }
.storage-lab label { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem; font-weight: 600; }
.storage-lab select { padding: .3rem .5rem; border: 1px solid var(--vp-c-divider); background: var(--vp-c-bg); color: var(--vp-c-text-1); border-radius: .3rem; max-width: 100%; }
.storage-grid { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%,7.5rem),1fr)); gap: .4rem; margin: 1rem 0 .6rem; }
.storage-grid div { padding: .4rem .6rem; background: var(--vp-c-bg); }
.storage-grid dt { font-size: .85rem; }
.storage-grid dd { margin: 0; font-weight: 650; font-variant-numeric: tabular-nums; }
.storage-lab p { margin: .55rem 0; }
.union { padding: .4rem .6rem; border-left: 3px solid var(--vp-c-brand-1); }
</style>
