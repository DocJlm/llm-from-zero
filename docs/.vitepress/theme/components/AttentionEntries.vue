<script setup>
import { ref, computed } from 'vue'
import { groupedEntries, jointEntries } from '../utils/attention-entries.mjs'

defineProps({ grouped: Boolean })
const factor = ref(1)
const count = ref(2049)
const joint = computed(() => jointEntries(factor.value))
const groups = computed(() => groupedEntries(count.value))
</script>

<template>
  <section v-if="grouped" class="entry-lab" aria-label="逐词查看选址预算">
    <label>读到第 <strong>{{ count }}</strong> 个词元
      <input v-model.number="count" type="range" min="2045" max="2053" step="1" aria-label="已读词元数">
    </label>
    <div class="entry-options">
      <button type="button" :disabled="count <= 2045" @click="count--">退一个</button>
      <button type="button" :disabled="count >= 2053" @click="count++">读一个</button>
    </div>
    <div aria-live="polite" aria-atomic="true">
      <p>前面有 {{ groups.complete }} 个整组，选 {{ groups.keep }} 组。
        <span v-if="groups.skipped">本例跳过第 1 到第 {{ groups.skipped }} 个词元。</span>
        <span v-else>所有旧组都能保留。</span>
      </p>
      <div class="entry-slots">
        <span v-for="i in 4" :key="i" :class="{ filled: i <= groups.current }">
          {{ i <= groups.current ? count - groups.current + i : '空' }}
        </span>
      </div>
      <p>当前组用了 {{ groups.current }} 格。共选中 <strong>{{ groups.keep }} × 4 + {{ groups.current }} = {{ groups.used }}</strong> 个位置，空 {{ groups.empty }} 格。</p>
    </div>
    <small>这里假设越靠后的旧组得分越高。实际跳过哪组由索引器打分决定。</small>
  </section>
  <section v-else class="entry-lab" aria-label="合并两遍注意力">
    <strong>改变第二遍位置 4 的相对权重</strong>
    <div class="entry-options">
      <button v-for="k in [1, 2, 4, 8]" :key="k" type="button" :aria-pressed="factor === k"
              @click="factor = k">{{ k }} 倍</button>
    </div>
    <div v-for="row in joint.rows" :key="row.pass + row.position" class="entry-row">
      <div>{{ row.pass }} · 位置 {{ row.position }} · 值 {{ row.value }}</div>
      <strong>{{ (row.share * 100).toFixed(1) }}%</strong>
      <div class="entry-track" aria-hidden="true">
        <div :style="{width: (row.share * 100) + '%'}"></div>
      </div>
    </div>
    <p aria-live="polite" aria-atomic="true">五项共用一个分母。加权结果为
      <strong>{{ joint.sum }} ÷ {{ joint.total }} ≈ {{ joint.output.toFixed(3) }}</strong>。</p>
    <small>倍数调的是取指数后的分数。位置 4 的两项始终各占一行。</small>
  </section>
</template>

<style scoped>
.entry-lab {
  margin: 1.4rem 0;
  padding: 1rem;
  border: 1px solid var(--vp-c-divider);
  border-radius: .75rem;
  background: var(--vp-c-bg-soft);
  font-variant-numeric: tabular-nums;
  line-height: 1.65;
}
.entry-lab input { display: block; width: 100%; min-height: 44px; accent-color: var(--vp-c-brand-1); }
.entry-options, .entry-slots { display: flex; gap: .4rem; margin: .6rem 0; flex-wrap: wrap; }
.entry-lab button, .entry-slots span {
  flex: 1 0 3rem;
  padding: .5rem .1rem;
  text-align: center;
  border: 1px solid var(--vp-c-divider);
  border-radius: .45rem;
  background: var(--vp-c-bg);
}
.entry-lab button { min-height: 44px; font-weight: 600; }
.entry-lab button:focus-visible, .entry-lab input:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
.entry-lab button:disabled { opacity: .5; cursor: default; }
.entry-lab button[aria-pressed="true"], .entry-slots .filled {
  background: var(--vp-c-brand-soft);
  color: var(--vp-c-brand-1);
  border-color: currentColor;
}
.entry-row { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .25rem; margin-top: .55rem; font-size: .9rem; }
.entry-track { flex-basis: 100%; background: var(--vp-c-divider); }
.entry-track div { height: .4rem; background: var(--vp-c-brand-1); }
.entry-lab small { display: block; color: var(--vp-c-text-2); font-size: .875rem; }
</style>
