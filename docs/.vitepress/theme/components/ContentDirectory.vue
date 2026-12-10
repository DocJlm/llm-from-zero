<script setup>
import { computed, ref } from 'vue'
import { withBase } from 'vitepress'
import { data as catalog } from '../data/reader-catalog.data.js'
const props = defineProps({ kind: { type: String, required: true } })
const query = ref('')
const entries = computed(() => catalog.filter(page => page.kind === props.kind))
const groups = computed(() => {
  const terms = query.value.trim().toLocaleLowerCase()
    .replace(/\barxiv:\s*(?=\d{4}\.\d{4,5}(?:v\d+)?\b)/g, '').split(/\s+/).filter(Boolean)
  const result = new Map()
  for (const page of entries.value) {
    const text = [page.title, page.description, page.family, page.part, page.originalTitle, page.originalUrl]
      .filter(Boolean).join(' ').toLocaleLowerCase()
    if (!terms.every(term => text.includes(term))) continue
    const part = page.part || '文章'
    if (!result.has(part)) result.set(part, [])
    result.get(part).push(page)
  }
  return [...result].map(([title, pages]) => ({ title, pages }))
})
const count = computed(() => groups.value.reduce((sum, group) => sum + group.pages.length, 0))
</script>

<template>
  <div class="content-directory">
    <div class="directory-filter">
      <label :for="`filter-${kind}`">筛选本目录</label>
      <input :id="`filter-${kind}`" v-model="query" type="search" :placeholder="kind === 'paper' ? '带读主题、原文题名或编号' : '输入主题或关键词'" autocomplete="off" />
      <span role="status">{{ count }} 篇</span>
    </div>
    <section v-for="group in groups" :key="group.title" class="directory-group">
      <h2>{{ group.title }}</h2>
      <ol>
        <li v-for="page in group.pages" :key="page.id">
          <a class="directory-chapter" :href="withBase(page.link)">{{ page.title }} <span aria-hidden="true">→</span></a>
          <p>{{ page.description }}</p>
          <small v-if="page.originalTitle && page.originalUrl">原始资料 · <a :href="page.originalUrl" target="_blank" rel="noopener noreferrer">{{ page.originalTitle }}</a></small>
          <small v-if="page.hardware">实验条件：{{ Array.isArray(page.hardware) ? page.hardware.join(' / ') : page.hardware }}</small>
        </li>
      </ol>
    </section>
    <p v-if="!count" class="directory-empty">没有匹配的文章。可以换一个词，或用顶部搜索查看全文。</p>
  </div>
</template>

<style scoped>
.directory-filter { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; padding: 18px 0; border-top: 1px solid var(--vp-c-divider); border-bottom: 1px solid var(--vp-c-divider); margin-top: 32px; }
.directory-filter label { font-size: 14px; font-weight: 600; }
.directory-filter input { flex: 1; min-width: 160px; border: 1px solid var(--vp-c-divider); border-radius: 6px; padding: 7px 10px; background: var(--vp-c-bg); color: var(--vp-c-text-1); font-size: 15px; }
.directory-filter span { font-size: 13px; color: var(--vp-c-text-2); font-variant-numeric: tabular-nums; }
.directory-group ol { list-style: none; padding: 0; }
.directory-group li { padding: 22px 0; border-bottom: 1px solid var(--vp-c-divider); margin: 0; }
.directory-chapter { display: flex; align-items: start; justify-content: space-between; gap: 16px; font-size: 19px; font-weight: 600; text-decoration: none; }
.directory-group a:hover { text-decoration: underline; }
.directory-group p { color: var(--vp-c-text-2); font-size: 15px; line-height: 1.8; margin: 10px 0 0; }
.directory-group small { display: block; color: var(--vp-c-text-2); margin-top: 8px; font-size: 13px; overflow-wrap: anywhere; }
.directory-empty { color: var(--vp-c-text-2); }
</style>
