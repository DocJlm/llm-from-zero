<script setup>
import { computed } from 'vue'
import { useData, withBase } from 'vitepress'
import { data as catalog } from '../data/reader-catalog.data.js'
const { frontmatter } = useData()
const byId = new Map(catalog.map(page => [page.id, page]))
const pages = computed(() => (frontmatter.value.related || []).map(id => byId.get(id)).filter(Boolean))
const codeLink = computed(() => byId.get(frontmatter.value.id)?.codeLink)
const labels = { course: '课程', model: '模型', paper: '带读', lab: '实验', resource: '资源', glossary: '术语' }
</script>

<template>
  <nav v-if="pages.length || codeLink" class="related-reading" aria-label="相关讲解与实验">
    <h2>相关讲解与实验</h2>
    <ul>
      <li v-for="page in pages" :key="page.id"><span>{{ labels[page.kind] || '阅读' }}</span><a :href="withBase(page.link)">{{ page.title }}</a></li>
      <li v-if="codeLink"><span>源码</span><a :href="codeLink">打开配套实验源码</a></li>
    </ul>
  </nav>
</template>

<style scoped>
.related-reading { margin: 36px 0 28px; padding: 22px 0 10px; border-top: 1px solid var(--vp-c-divider); }
.related-reading h2 { margin: 0 0 14px; font-size: 17px; line-height: 1.6; font-weight: 600; }
.related-reading ul { padding: 0; margin: 0; list-style: none; }
.related-reading li { display: flex; align-items: baseline; gap: 12px; padding: 8px 0; font-size: 14px; line-height: 1.8; }
.related-reading li span { color: var(--vp-c-text-2); flex: 0 0 2em; font-size: 12px; }
.related-reading a { color: var(--vp-c-brand-1); overflow-wrap: anywhere; }
.related-reading a:hover { text-decoration: underline; }
</style>
