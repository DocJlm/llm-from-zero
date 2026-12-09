<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { withBase } from 'vitepress'
import { data as catalog } from '../data/reader-catalog.data.js'
import { articleBookmarks } from '../utils/readingBookmark.js'
import { getReadingStorage, readFavorites, writeFavorites } from '../utils/readingLibrary.js'

const pages = catalog.filter(page => ['course', 'model', 'paper', 'lab', 'resource', 'glossary'].includes(page.kind))
const ready = ref(false)
const saved = ref([])
const recent = ref([])
const message = ref('')
function refresh() {
  const storage = getReadingStorage()
  const ids = readFavorites(storage)
  saved.value = pages.filter(page => ids.has(page.id))
  const bookmarks = articleBookmarks(storage, pages.map(page => withBase(page.link)))
  recent.value = pages.map(page => ({ ...page, bookmark: bookmarks.get(withBase(page.link)) }))
    .filter(page => page.bookmark?.scrollY > 0)
    .sort((a, b) => b.bookmark.updatedAt - a.bookmark.updatedAt).slice(0, 10)
}
function remove(id) {
  const storage = getReadingStorage()
  const ids = readFavorites(storage)
  ids.delete(id)
  if (writeFavorites(storage, ids)) { message.value = '已移除收藏。'; refresh() }
  else message.value = '浏览器没有允许保存更改。'
}
onMounted(() => { refresh(); ready.value = true; window.addEventListener('storage', refresh) })
onBeforeUnmount(() => { window.removeEventListener('storage', refresh) })
</script>

<template>
  <div class="reading-library">
    <p v-if="!ready">阅读记录保存在当前浏览器中，启用 JavaScript 后可以查看。</p>
    <template v-else>
      <section aria-labelledby="recent-reading">
        <h2 id="recent-reading">接着上次的位置读</h2>
        <p v-if="!recent.length">开始阅读并向下滚动后，这里会出现最近读过的文章。</p>
        <ol v-else>
          <li v-for="page in recent" :key="page.id">
            <a :href="withBase(page.link)">{{ page.title }}</a>
            <small>{{ page.bookmark.section || '文章正文' }} · 页面位置 {{ page.bookmark.progress }}%</small>
          </li>
        </ol>
      </section>
      <section aria-labelledby="saved-reading">
        <h2 id="saved-reading">收藏的文章</h2>
        <p v-if="!saved.length">文章顶部有“收藏本篇”按钮。遇到想反复读的内容，可以先收在这里。</p>
        <ul v-else>
          <li v-for="page in saved" :key="page.id" class="saved-item">
            <a :href="withBase(page.link)">{{ page.title }}</a>
            <button type="button" :aria-label="`移除收藏：${page.title}`" @click="remove(page.id)">移除</button>
          </li>
        </ul>
      </section>
      <p role="status" class="library-status">{{ message }}</p>
    </template>
  </div>
</template>

<style scoped>
ol, ul { padding: 0; list-style: none; }
li { border-bottom: 1px solid var(--vp-c-divider); padding: 18px 0; margin: 0 !important; }
li a { font-weight: 600; }
small { display: block; color: var(--vp-c-text-2); font-size: 13px; margin-top: 6px; }
.saved-item { display: flex; gap: 20px; align-items: start; justify-content: space-between; }
button { flex-shrink: 0; font-size: 13px; color: var(--vp-c-text-2); border: 1px solid var(--vp-c-divider); border-radius: 5px; padding: 0 8px; }
.library-status { min-height: 1.5em; color: var(--vp-c-text-2); font-size: 14px; }
</style>
