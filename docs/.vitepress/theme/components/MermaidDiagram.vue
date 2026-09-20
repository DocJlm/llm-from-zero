<script setup>
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { useData } from 'vitepress'
import { renderDiagram } from '../utils/mermaidRenderer.js'

const props = defineProps({ source: { type: String, required: true } })
const { isDark } = useData()
const svg = ref('')
const failed = ref(false)
let mounted = false, generation = 0

async function draw() {
  const current = ++generation
  failed.value = false
  try {
    const result = await renderDiagram(props.source, isDark.value)
    if (mounted && generation === current) svg.value = result.svg
  } catch (error) {
    if (mounted && generation === current) {
      svg.value = ''
      failed.value = true
      console.error('教学结构图渲染失败', error)
    }
  }
}
onMounted(() => { mounted = true; draw() })
watch([() => props.source, isDark], () => { if (mounted) draw() })
onBeforeUnmount(() => { mounted = false; generation++ })
</script>

<template>
  <figure class="teaching-diagram">
    <div v-if="svg" class="diagram-scroll" tabindex="0" role="group"
      aria-label="结构图，较宽时可左右滚动" v-html="svg" />
    <figcaption v-if="svg">图较宽时可左右滑动；键盘聚焦后可用方向键移动。</figcaption>
    <p v-if="failed" role="status">图暂时无法显示，可以展开下方文字定义阅读。</p>
    <details class="diagram-source" :open="failed">
      <summary>查看图的文字定义</summary>
      <pre tabindex="0"><code>{{ source }}</code></pre>
    </details>
  </figure>
</template>

<style scoped>
.teaching-diagram { margin: 24px 0; }
.diagram-scroll { overflow-x: auto; padding: 16px 8px; border: 1px solid var(--vp-c-divider); border-radius: 12px; background: var(--vp-c-bg); }
.diagram-scroll:focus-visible { outline: 2px solid var(--vp-c-brand-1); outline-offset: 3px; }
.diagram-scroll :deep(svg) { display: block; max-width: none; margin: auto; }
/* Keep the line height Mermaid measured before insertion into the article. */
.diagram-scroll :deep(foreignObject p) { line-height: inherit !important; }
.diagram-source { margin-top: 8px; font-size: 14px; }
figcaption { margin-top: 6px; font-size: 13px; line-height: 1.7; color: var(--vp-c-text-2); }
.diagram-source summary { cursor: pointer; color: var(--vp-c-text-2); }
.diagram-source pre { white-space: pre; overflow-x: auto; padding: 12px; background: var(--vp-c-bg-soft); }
</style>
