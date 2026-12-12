<!-- Adapted from Datawhale easy-vibe (CC BY-NC-SA 4.0). Dock in the local nav on small screens. -->
<template>
  <Teleport :to="navHost || 'body'" :disabled="!navHost">
  <Transition name="progress-fade">
    <div 
      v-if="showProgress" 
      class="reading-progress"
      :class="{ 'is-dragging': isDragging, 'in-nav': !!navHost }"
      :title="progressTitle"
      role="button"
      tabindex="0"
      :aria-label="`${progressTitle}，按回车回到顶部`"
      @keydown.enter.prevent="handleClick"
      @keydown.space.prevent="handleClick"
      @pointerdown="startDrag"
      @pointermove="onDrag"
      @pointerup="endDrag"
      @pointercancel="endDrag"
      @lostpointercapture="endDrag"
      @click="handleClick"
    >
      <svg class="progress-ring" viewBox="0 0 56 56">
        <circle
          class="progress-ring-bg"
          cx="28"
          cy="28"
          r="24"
        />
        <circle
          class="progress-ring-circle"
          cx="28"
          cy="28"
          r="24"
          :style="{ strokeDashoffset: circumference - (progress / 100) * circumference }"
        />
      </svg>
      <Transition name="content-switch">
        <div v-if="showArrow && !isDragging && !navHost" key="arrow" class="progress-arrow">↑</div>
        <div v-else key="percent" class="progress-text">{{ progress }}%</div>
      </Transition>

      <div v-if="!isDragging && bookmarkLabel" class="bookmark-label">
        {{ bookmarkLabel }}
      </div>
      
      <!-- 拖拽时的提示 -->
      <div v-if="isDragging && !navHost" class="drag-hint">拖动调整</div>
    </div>
  </Transition>
  </Teleport>
</template>

<script setup>
import { computed, nextTick, ref, shallowRef, onMounted, onUnmounted, watch } from 'vue'
import { useRoute } from 'vitepress'
import { currentPosition, destination, reopenAnswer } from '../utils/readingPosition.js'
import {
  createReadingBookmarkSnapshot,
  articleBookmarks,
  articlePath,
  writeReadingBookmark
} from '../utils/readingBookmark.js'

const route = useRoute()
const progress = ref(0)
const showProgress = ref(false)
const showArrow = ref(false)
const articleTitle = ref('')
const activeSection = ref('')
// Circle circumference = 2 * PI * r, where r=24
const circumference = 2 * Math.PI * 24
let scrollTimer = null
let saveTimer = null
let restoreTimer = null
let clickSaveTimer = null

// 拖拽相关状态
const isDragging = ref(false)
const navHost = shallowRef(null)
let compact
function placeControl() {
  // VitePress 2.0.0-alpha.16 keeps this bar sticky and hides the sidebar button at 960px.
  navHost.value = compact?.matches ? document.querySelector('.VPLocalNav .container') : null
}

let drag = null
let skipNextClick = false

// VitePress can change the URL while the old article is still on screen.
const currentPath = () => articlePath(route.path)

const getClientStorage = () => {
  try {
    return window.localStorage
  } catch {
    return null
  }
}

const getMaxScrollY = () =>
  Math.max(0, document.documentElement.scrollHeight - window.innerHeight)

const getArticleTitle = () => {
  const heading = document.querySelector('.vp-doc h1')
  return (heading?.textContent || document.title || '').trim()
}

const updateActiveSection = () => {
  const headings = Array.from(
    document.querySelectorAll('.vp-doc h2, .vp-doc h3')
  )
  let current = ''

  for (const heading of headings) {
    if (heading.closest('details:not([open])')) continue
    const { top, height } = heading.getBoundingClientRect()
    if (!height) continue
    if (top <= 96) {
      current = heading.textContent?.trim() || ''
    } else {
      break
    }
  }

  activeSection.value = current
}

const bookmarkLabel = computed(() => {
  const title = articleTitle.value
  const section = activeSection.value
  return section || title
})

const bookmarkTitle = computed(() => {
  const title = articleTitle.value || '当前文章'
  const section = activeSection.value
  return section ? `${title} - ${section}` : title
})

const progressTitle = computed(() =>
  isDragging.value
    ? '拖动调整位置'
    : `${bookmarkTitle.value} · 阅读进度 ${progress.value}%${navHost.value ? '，左右拖动调整，点按回到顶部' : ''}`
)

const clearBookmarkSaveTimer = () => {
  if (saveTimer) {
    window.clearTimeout(saveTimer)
    saveTimer = null
  }
}

const clearClickSaveTimer = () => {
  if (clickSaveTimer) {
    window.clearTimeout(clickSaveTimer)
    clickSaveTimer = null
  }
}

const clearBookmarkRestoreTimer = () => {
  if (restoreTimer) {
    window.clearTimeout(restoreTimer)
    restoreTimer = null
  }
}

const saveBookmark = (path = currentPath()) => {
  writeReadingBookmark(
    getClientStorage(),
    createReadingBookmarkSnapshot({
      path,
      getTitle: () => articleTitle.value,
      getSection: () => activeSection.value,
      getScrollY: () => window.scrollY,
      getProgress: () => progress.value,
      getPosition: () => currentPosition(articleRoot())
    })
  )
}

const scheduleBookmarkSave = () => {
  const path = currentPath()
  clearBookmarkSaveTimer()
  saveTimer = window.setTimeout(() => {
    saveTimer = null
    saveBookmark(path)
  }, 180)
}

const updateProgress = () => {
  // 拖拽时不更新进度，避免冲突
  if (isDragging.value) return

  articleTitle.value = getArticleTitle()
  updateActiveSection()
  
  const scrollTop = window.scrollY
  const docHeight = getMaxScrollY()
  const scrollPercent = docHeight > 0 ? (scrollTop / docHeight) * 100 : 0
  
  progress.value = Math.min(Math.round(scrollPercent), 100)
  showProgress.value = scrollTop > 0 // 开始滚动就显示
  // 滚动时显示百分比
  showArrow.value = false
  
  // 清除之前的定时器
  if (scrollTimer) {
    clearTimeout(scrollTimer)
  }
  
  // 停止滚动1.5秒后显示箭头
  scrollTimer = window.setTimeout(() => {
    if (window.scrollY > 0) {
      showArrow.value = true
    }
  }, 1500)

  scheduleBookmarkSave()
}

const articleRoot = () => document.querySelector('.vp-doc h1')?.parentElement

function flushPending(path) {
  if (!saveTimer && !clickSaveTimer) return
  clearBookmarkSaveTimer()
  clearClickSaveTimer()
  saveBookmark(path)
}
const onPageHide = () => flushPending(currentPath())

function onAnswerToggle(event) {
  if (event.target.tagName === 'DETAILS' && event.target.parentElement === articleRoot()) {
    updateProgress()
  }
}

// A closed details element can report coordinates for an invisible heading.
// Expose only the explicitly linked section, before the router measures it.
function revealLinkedSection() {
  if (!route.hash) return
  const heading = document.getElementById(route.hash.slice(1))
  const box = heading?.parentElement
  if (box?.tagName !== 'DETAILS' || box.open || box.parentElement !== articleRoot() ||
      !heading.matches('h2, h3, h4')) return
  box.open = true
  heading.focus({ preventScroll: true })
}

// Late-loading examples may change the height above the passage after the first
// scroll. Keep the original landmark only for this visit and only until user input.
let resizeObserver = null
let expiry = null
let restoreEpoch = 0
const intentEvents = ['wheel', 'pointerdown', 'touchstart', 'keydown', 'hashchange']

function stopRestoring() {
  restoreEpoch++
  clearBookmarkRestoreTimer()
  resizeObserver?.disconnect()
  resizeObserver = null
  window.clearTimeout(expiry)
  expiry = null
  for (const event of intentEvents) window.removeEventListener(event, stopRestoring, true)
}

// A route can focus its heading before an async example above it has mounted.
// Preserve the router's inset, without overriding history restores or reader input.
function keepHeadingVisible(path, epoch) {
  const article = articleRoot()
  const heading = document.activeElement
  const hash = window.location.hash
  if (!article || !article.contains(heading) || !heading.matches('h1[id], h2[id], h3[id], h4[id]') ||
      '#' + heading.id !== route.hash || typeof ResizeObserver === 'undefined') {
    stopRestoring()
    return
  }
  const initial = heading.getBoundingClientRect().top
  const inset = initial >= 96 && initial <= 160 ? initial : Math.min(128, window.innerHeight / 2)
  const realign = () => {
    if (epoch !== restoreEpoch) return
    if (currentPath() !== path || window.location.hash !== hash ||
        !heading.isConnected || document.activeElement !== heading) {
      stopRestoring()
      return
    }
    const delta = heading.getBoundingClientRect().top - inset
    if (Math.abs(delta) > 1) window.scrollBy({ top: delta, behavior: 'instant' })
  }
  resizeObserver = new ResizeObserver(realign)
  resizeObserver.observe(article)
  expiry = window.setTimeout(stopRestoring, 3000)
  realign()
}

const restoreBookmark = async () => {
  stopRestoring()
  const epoch = restoreEpoch
  const path = currentPath()
  for (const event of intentEvents) window.addEventListener(event, stopRestoring, { capture: true, passive: true })
  await nextTick()
  if (epoch !== restoreEpoch) return
  revealLinkedSection()
  restoreTimer = window.setTimeout(() => {
    restoreTimer = null
    if (path !== currentPath()) {
      stopRestoring()
      updateProgress()
      return
    }
    if (window.location.hash) {
      keepHeadingVisible(path, epoch)
      updateProgress()
      return
    }
    const saved = articleBookmarks(getClientStorage(), [path]).get(path)
    if (!saved || saved.scrollY <= 0) {
      stopRestoring()
      updateProgress()
      return
    }
    const article = articleRoot()
    const answer = reopenAnswer(article, saved)
    const align = () => {
      if (epoch !== restoreEpoch) return
      if (currentPath() !== path || window.location.hash || (article && !article.isConnected)) {
        stopRestoring()
        return
      }
      const top = destination(article, saved, window.innerHeight, window.scrollY, getMaxScrollY(), answer)
      if (Math.abs(window.scrollY - top) > 0.5) window.scrollTo({ top, behavior: 'instant' })
      updateProgress()
    }
    if (article && saved.position && typeof ResizeObserver !== 'undefined') {
      resizeObserver = new ResizeObserver(align)
      resizeObserver.observe(article)
      expiry = window.setTimeout(stopRestoring, 3000)
    }
    align()
    if (!resizeObserver) stopRestoring()
  }, 80)
}

const resetRouteState = () => {
  progress.value = 0
  showProgress.value = false
  showArrow.value = false
  articleTitle.value = ''
  activeSection.value = ''
}

// The upper toolbar has no room for an upward gesture. Drag right to read further.
const startDrag = (e) => {
  if (drag || !e.isPrimary || e.button !== 0) return
  stopRestoring()
  skipNextClick = false
  e.currentTarget.setPointerCapture(e.pointerId)
  drag = { id: e.pointerId, x: e.clientX, y: e.clientY, progress: progress.value, horizontal: !!navHost.value }
}

const onDrag = (e) => {
  if (drag?.id !== e.pointerId) return
  const distance = drag.horizontal ? e.clientX - drag.x : drag.y - e.clientY
  if (!isDragging.value && Math.abs(distance) <= 4) return
  isDragging.value = true
  const step = drag.horizontal ? Math.min(3, (window.innerWidth / 2 - 24) / 100) : 3
  progress.value = Math.round(Math.max(0, Math.min(100, drag.progress + distance / Math.max(step, 1))))
  window.scrollTo({ top: progress.value / 100 * getMaxScrollY(), behavior: 'instant' })
}

const endDrag = (e) => {
  if (drag?.id !== e.pointerId) return
  drag = null
  skipNextClick = isDragging.value || e.type !== 'pointerup'
  isDragging.value = false
  if (skipNextClick) updateProgress()
}

// 点击回到顶部
const handleClick = (event) => {
  // 如果是拖拽结束后的点击，不触发回到顶部
  if (isDragging.value || (skipNextClick && event?.type === 'click' && event.detail > 0)) {
    skipNextClick = false
    return
  }

  stopRestoring()

  window.scrollTo({
    top: 0,
    behavior: 'smooth'
  })

  const path = currentPath()
  clearClickSaveTimer()
  clickSaveTimer = window.setTimeout(() => {
    clickSaveTimer = null
    updateProgress()
    saveBookmark(path)
  }, 400)
}

onMounted(() => {
  compact = window.matchMedia('(max-width: 959px)')
  placeControl()
  compact.addEventListener('change', placeControl)
  window.addEventListener('scroll', updateProgress, { passive: true })
  window.addEventListener('toggle', onAnswerToggle, true)
  window.addEventListener('pagehide', onPageHide)
  window.addEventListener('hashchange', revealLinkedSection)
  restoreBookmark()
})

onUnmounted(() => {
  window.removeEventListener('scroll', updateProgress)
  window.removeEventListener('toggle', onAnswerToggle, true)
  window.removeEventListener('pagehide', onPageHide)
  window.removeEventListener('hashchange', revealLinkedSection)
  if (scrollTimer) {
    clearTimeout(scrollTimer)
  }
  clearBookmarkSaveTimer()
  stopRestoring()
  clearClickSaveTimer()
  compact?.removeEventListener('change', placeControl)
})

// Snapshot the old DOM before Vue replaces it or removes this control on a navigation page.
watch(() => route.path, (_, previous) => flushPending(articlePath(previous)), { flush: 'sync' })

watch(
  () => route.path,
  () => {
    clearBookmarkSaveTimer()
    clearClickSaveTimer()
    resetRouteState()
    nextTick(placeControl)
    restoreBookmark()
  }
)
</script>

<style scoped>
.reading-progress {
  position: fixed;
  bottom: 32px;
  right: 32px;
  width: 56px;
  height: 56px;
  cursor: grab;
  z-index: 100;
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  filter: drop-shadow(0 2px 8px rgba(0, 0, 0, 0.1));
  -webkit-tap-highlight-color: transparent;
  user-select: none;
  touch-action: none;
}

.reading-progress:focus {
  outline: none;
}

.reading-progress:focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 2px;
  border-radius: 50%;
}

.dark .reading-progress {
  filter: drop-shadow(0 2px 8px rgba(0, 0, 0, 0.3));
}

.reading-progress:hover {
  transform: scale(1.1);
}

.reading-progress:active {
  transform: scale(0.95);
}

.reading-progress.is-dragging {
  cursor: grabbing;
  transform: scale(1.15);
  filter: drop-shadow(0 4px 16px rgba(0, 0, 0, 0.2));
}

.progress-ring {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  transform: rotate(-90deg);
}

.progress-ring-bg {
  fill: var(--vp-c-bg);
  stroke: var(--vp-c-divider);
  stroke-width: 3;
}

.progress-ring-circle {
  fill: none;
  stroke: var(--vp-c-brand-1);
  stroke-width: 3;
  stroke-linecap: round;
  stroke-dasharray: 150.796; /* 2πr = 2 * 3.14159 * 24 */
  transition: stroke-dashoffset 0.1s ease;
}

.reading-progress.is-dragging .progress-ring-circle {
  transition: none; /* 拖拽时移除过渡动画，更跟手 */
}

.progress-text {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  font-size: 12px;
  font-weight: 600;
  color: var(--vp-c-text-1);
  pointer-events: none;
  user-select: none;
}

.progress-arrow {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  font-size: 26px;
  font-weight: bold;
  color: var(--vp-c-brand-1);
  pointer-events: none;
  user-select: none;
  animation: bounce 1s ease-in-out infinite;
}

.bookmark-label {
  position: absolute;
  right: 0;
  bottom: 100%;
  width: max-content;
  max-width: min(260px, calc(100vw - 48px));
  margin-bottom: 8px;
  padding: 5px 9px;
  overflow: hidden;
  border: 1px solid var(--vp-c-divider);
  border-radius: 6px;
  background: var(--vp-c-bg);
  color: var(--vp-c-text-2);
  font-size: 12px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
  pointer-events: none;
  opacity: 0;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.08);
  transition: opacity 0.18s ease, transform 0.18s ease;
  transform: translateY(4px);
}

.reading-progress:hover .bookmark-label {
  opacity: 1;
  transform: translateY(0);
}

@keyframes bounce {
  0%, 100% {
    transform: translate(-50%, -50%);
  }
  50% {
    transform: translate(-50%, -60%);
  }
}

/* 拖拽提示 */
.drag-hint {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%);
  margin-bottom: 8px;
  padding: 4px 8px;
  background: var(--vp-c-bg);
  border: 1px solid var(--vp-c-divider);
  border-radius: 4px;
  font-size: 11px;
  color: var(--vp-c-text-2);
  white-space: nowrap;
  pointer-events: none;
  opacity: 0;
  animation: fadeIn 0.2s ease forwards;
}

@keyframes fadeIn {
  to {
    opacity: 1;
  }
}

/* 内容切换动画 */
.content-switch-enter-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.content-switch-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}

.content-switch-enter-from {
  opacity: 0;
  transform: translate(-50%, -40%) scale(0.8);
}

.content-switch-leave-to {
  opacity: 0;
  transform: translate(-50%, -60%) scale(0.8);
}

/* 渐入渐出动画 */
.progress-fade-enter-active,
.progress-fade-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}

.progress-fade-enter-from,
.progress-fade-leave-to {
  opacity: 0;
  transform: scale(0.8) translateY(10px);
}

/* 移动端适配 */
@media (max-width: 768px) {
  .reading-progress {
    bottom: 20px;
    right: 20px;
    width: 48px;
    height: 48px;
  }

  .progress-text {
    font-size: 11px;
  }
  
  .progress-arrow {
    font-size: 22px;
  }
}

/* The native menu and outline remain at the two edges of the 47px bar. */
.reading-progress.in-nav {
  position: absolute;
  inset: 1px auto auto 50%;
  width: 44px;
  height: 44px;
  margin-left: -22px;
  z-index: 1;
  filter: none;
  transform: none;
  cursor: ew-resize;
}

.in-nav .progress-ring-bg {
  fill: var(--vp-local-nav-bg-color);
}

.in-nav .progress-text {
  font-variant-numeric: tabular-nums;
  font-size: 11px !important;
}

.in-nav .bookmark-label {
  display: none;
}

.in-nav:focus-visible {
  outline-offset: -2px;
}
</style>
