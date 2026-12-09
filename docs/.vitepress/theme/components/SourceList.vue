<script setup>
import { computed, ref } from 'vue'
import { readerSources, findSources } from '../utils/reader-sources.mjs'

const props = defineProps({ sources: Array, pageId: String })
const entries = computed(() => readerSources(props.sources, props.pageId))
const query = ref('')
const matches = computed(() => findSources(entries.value, query.value))
const input = ref(null)
function clear() {
  query.value = ''
  input.value?.focus()
}
</script>

<template>
  <details class="source-list">
    <summary>本页资料与版本 <span>{{ entries.length }} 条</span></summary>
    <div class="hint">点击标题在新标签页打开原文。</div>
    <template v-if="entries.length > 8">
      <div class="filter">
        <input ref="input" v-model="query" type="search" aria-label="筛选本页资料" placeholder="按标题、网址或版本筛选" @keydown.esc.stop="clear" />
        <button type="button" :disabled="!query" @click="clear">清除</button>
      </div>
      <div v-if="query" class="hint" role="status">
        {{ matches.length ? '找到 ' + matches.length + ' 条' : '没有匹配的资料。试试更短的词。' }}
      </div>
    </template>
    <ol>
      <li v-for="entry in matches" :key="entry.url">
        <a :href="entry.url" target="_blank" rel="noopener noreferrer">{{ entry.title }}</a>
        <span class="host">{{ entry.host }}</span>
        <span class="version">{{ entry.version }}</span>
      </li>
    </ol>
  </details>
</template>

<style scoped>
.source-list { margin-top: 32px; border-top: 1px solid var(--vp-c-divider); color: var(--vp-c-text-1); line-height: 1.65; }
summary { padding: 17px 0; font-size: 17px; font-weight: 600; cursor: pointer; }
summary::marker { color: var(--vp-c-brand-1); }
summary span { padding-left: 6px; color: var(--vp-c-text-2); font-size: 14px; font-weight: 400; }
ol { list-style: decimal; padding-left: 2em; margin: 0; }
li { padding: 12px 0; overflow-wrap: anywhere; font-size: 15px; }
li + li { border-top: 1px solid var(--vp-c-divider); }
li::marker { color: var(--vp-c-text-2); font-size: 14px; font-variant-numeric: tabular-nums; }
a, button { color: var(--vp-c-brand-3); font-weight: 500; }
.dark .source-list :is(a, button:enabled) { color: var(--vp-c-brand-1); }
a:hover, button:enabled:hover { text-decoration: underline; }
.host, .version, .hint { color: var(--vp-c-text-2); font-size: 14px; }
.host { margin-left: 8px; }
.version { display: block; margin-top: 3px; }
.filter { display: flex; align-items: center; gap: 6px; margin: 12px 0; }
input { flex: 1; min-width: 0; padding: 9px; border: 1px solid var(--vp-c-divider); border-radius: 6px; background: var(--vp-c-bg-soft); font-size: 16px; }
button { min-height: 44px; padding: 0 8px; font-size: 15px; }
button:disabled { color: var(--vp-c-text-2); cursor: default; }
:is(summary, a, input, button):focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 2px; }
</style>
