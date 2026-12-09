<!-- Reading preferences adapted from easy-vibe Layout.vue (CC BY-NC-SA 4.0). -->
<script setup>
import DefaultTheme from 'vitepress/theme'
import { useData, withBase } from 'vitepress'
import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
// VitePress is pinned to 2.0.0-alpha.16. Recheck this theme composable on upgrade.
import { useSidebarControl } from 'vitepress/dist/client/theme-default/composables/sidebar.js'
import ReadingProgress from './components/ReadingProgress.vue'
import RelatedReading from './components/RelatedReading.vue'
import SourceList from './components/SourceList.vue'
import { getReadingStorage, readFavorites, writeFavorites } from './utils/readingLibrary.js'

const { frontmatter } = useData()
const { isOpen: sidebarOpen, close: closeSidebar } = useSidebarControl()
function closeCurrentSidebarLink(event) {
  if (!sidebarOpen.value || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
  const link = event.target instanceof Element ? event.target.closest('#VPSidebarNav a[href]') : null
  if (!link || link.hasAttribute('download') || (link.target && link.target !== '_self')) return
  const destination = new URL(link.href)
  if (destination.origin !== location.origin || destination.pathname !== location.pathname || destination.search !== location.search) return
  // The default theme watches route.path, which does not change for this link.
  // Preserve the router's normal anchor/scroll action; only dismiss the drawer.
  closeSidebar()
  if (event.detail === 0) nextTick(() => document.querySelector('button[aria-controls="VPSidebarNav"]')?.focus({ preventScroll: true }))
}
const fontSize = ref(17)
const lineHeight = ref(1.85)
const ready = ref(false)
const expanded = ref(false)
const preferencesButton = ref(null)
const preferencesPanel = ref(null)
const favorites = ref(new Set())
const favoriteMessage = ref('')
const canSave = computed(() => ['course', 'model', 'paper', 'lab', 'resource', 'glossary'].includes(frontmatter.value.kind))
const isSaved = computed(() => favorites.value.has(frontmatter.value.id))
function refreshFavorites() { favorites.value = readFavorites(getReadingStorage()) }
function dismissPreferences(event) {
  if (!expanded.value) return
  if (event.type === 'keydown') {
    if (event.key !== 'Escape') return
    expanded.value = false
    preferencesButton.value?.focus()
  } else if (!preferencesPanel.value?.contains(event.target) &&
             !preferencesButton.value?.contains(event.target)) {
    expanded.value = false
  }
}
function toggleFavorite() {
  const ids = readFavorites(getReadingStorage())
  if (ids.has(frontmatter.value.id)) ids.delete(frontmatter.value.id)
  else ids.add(frontmatter.value.id)
  if (writeFavorites(getReadingStorage(), ids)) { favorites.value = ids; favoriteMessage.value = '' }
  else favoriteMessage.value = '浏览器没有允许保存收藏。'
}
const clamp = (value, low, high, fallback) => Number.isFinite(Number(value)) ? Math.min(high, Math.max(low, Number(value))) : fallback
function apply() {
  document.documentElement.style.setProperty('--ev-doc-font-size', `${fontSize.value}px`)
  document.documentElement.style.setProperty('--ev-doc-line-height', `${lineHeight.value}`)
  try { localStorage.setItem('llm0-reading-prefs', JSON.stringify({ fontSize: fontSize.value, lineHeight: lineHeight.value })) } catch { /* Reading remains available without storage. */ }
}
onMounted(() => {
  refreshFavorites()
  window.addEventListener('storage', refreshFavorites)
  document.addEventListener('pointerdown', dismissPreferences)
  document.addEventListener('keydown', dismissPreferences)
  try {
    const saved = JSON.parse(localStorage.getItem('llm0-reading-prefs') || '{}')
    fontSize.value = clamp(saved.fontSize, 16, 22, 17)
    lineHeight.value = clamp(saved.lineHeight, 1.5, 2.2, 1.85)
  } catch { /* Keep defaults. */ }
  ready.value = true
  apply()
})
onBeforeUnmount(() => {
  window.removeEventListener('storage', refreshFavorites)
  document.removeEventListener('pointerdown', dismissPreferences)
  document.removeEventListener('keydown', dismissPreferences)
})
watch(() => frontmatter.value.id, () => { favoriteMessage.value = ''; expanded.value = false })
watch([fontSize, lineHeight], () => { if (ready.value) apply() })
</script>

<template>
  <DefaultTheme.Layout @click.capture="closeCurrentSidebarLink">
    <template #doc-before>
      <div class="reading-toolbar">
        <span v-if="frontmatter.part" class="part-label">{{ frontmatter.part }}</span>
        <button v-if="canSave" type="button" :aria-pressed="isSaved" @click="toggleFavorite">{{ isSaved ? '已收藏' : '收藏本篇' }}</button>
        <button ref="preferencesButton" type="button" :aria-expanded="expanded" aria-controls="reading-preferences" @click="expanded = !expanded">阅读设置</button>
        <div v-if="expanded" ref="preferencesPanel" id="reading-preferences" class="reading-preferences">
          <label>字号 <input v-model.number="fontSize" type="range" min="16" max="22" step="1" /> {{ fontSize }}</label>
          <label>行距 <input v-model.number="lineHeight" type="range" min="1.5" max="2.2" step="0.05" /> {{ lineHeight.toFixed(2) }}</label>
          <button type="button" @click="fontSize = 17; lineHeight = 1.85">恢复默认</button>
        </div>
      </div>
      <p v-if="favoriteMessage" class="favorite-message" role="status">{{ favoriteMessage }}</p>
      <div v-if="frontmatter.prerequisites?.length" class="prerequisite-line">
        先修：<template v-for="(item, index) in frontmatter.prerequisites" :key="index"><a :href="withBase(item.link)">{{ item.title }}</a><span v-if="index + 1 < frontmatter.prerequisites.length"> · </span></template>
      </div>
    </template>
    <template #layout-bottom><ReadingProgress v-if="canSave" /></template>
    <template #doc-footer-before>
      <SourceList v-if="frontmatter.sources?.length" :key="frontmatter.id" :page-id="frontmatter.id" :sources="frontmatter.sources" />
      <RelatedReading />
    </template>
  </DefaultTheme.Layout>
</template>
