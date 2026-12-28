<script>
// Remember the selection only while navigating in this tab. Never write during SSR.
const filters = new Map()
</script>

<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { courseSections, findCourses } from '../utils/course-directory.mjs'
import { labEntries, findLabs } from '../utils/lab-directory.mjs'
import { withBase } from 'vitepress'
import { data as catalog } from '../data/reader-catalog.data.js'
const props = defineProps({ kind: { type: String, required: true }, companions: { type: Array, default: () => [] } })
const isCourse = computed(() => props.kind === 'course')
const isLab = computed(() => props.kind === 'lab')
const query = ref(filters.get(props.kind)?.query ?? '')
const selected = ref(filters.get(props.kind)?.part ?? '')
const finder = ref(null)
function resetFilters() {
  selected.value = ''
  query.value = ''
  finder.value?.focus()
}
onBeforeUnmount(() => {
  if (isCourse.value || isLab.value) filters.set(props.kind, { query: query.value, part: selected.value })
})
const entries = computed(() => isLab.value ? labEntries(catalog, props.companions) : catalog.filter(page => page.kind === props.kind))
const sections = computed(() => courseSections(entries.value))
const groups = computed(() => {
  const terms = query.value.trim().toLocaleLowerCase()
    .replace(/\barxiv:\s*(?=\d{4}\.\d{4,5}(?:v\d+)?\b)/g, '').split(/\s+/).filter(Boolean)
  const result = new Map()
  const visible = isCourse.value ? findCourses(entries.value, selected.value, query.value)
    : isLab.value ? findLabs(entries.value, selected.value, query.value) : entries.value
  for (const page of visible) {
    if (!isCourse.value && !isLab.value) {
      const other = (page.otherReadings || []).flatMap(item => [item.label, item.url])
      const text = [page.title, page.description, page.family, page.part, ...(page.versions || []),
        page.originalTitle, page.originalUrl, ...other]
        .filter(Boolean).join(' ').toLocaleLowerCase()
      if (!terms.every(term => text.includes(term))) continue
    }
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
    <div v-if="isCourse || isLab" class="course-filter" role="search" :aria-label="isLab ? '筛选实验' : '筛选系统课程'">
      <template v-if="isCourse">
        <label for="course-section">按编选课</label>
        <select id="course-section" v-model="selected">
          <option value="">全部 {{ sections.length }} 编</option>
          <option v-for="section in sections" :key="section.part" :value="section.part">{{ section.label }}</option>
        </select>
      </template>
      <template v-else>
        <label for="lab-section">实验入口</label>
        <select id="lab-section" v-model="selected">
          <option value="">全部实验</option>
          <option value="standalone">独立实验页</option>
          <option value="course">随课实验</option>
        </select>
      </template>
      <label :for="'filter-' + kind">{{ isLab ? '编号或关键词' : '课号或关键词' }}</label>
      <input :id="'filter-' + kind" ref="finder" v-model="query" type="search" :placeholder="isLab ? '试试 Lab 85 或梯度' : '试试 1511 或注意力'" autocomplete="off" />
      <div class="course-total">
        <span role="status" aria-atomic="true">{{ count ? '共 ' + count + (isLab ? ' 个实验' : ' 课') : (isLab ? '没有匹配的实验' : '没有匹配的课程') }}</span>
        <button type="button" :disabled="!selected && !query" @click="resetFilters">清除筛选</button>
      </div>
    </div>
    <div v-else class="directory-filter">
      <label :for="`filter-${kind}`">筛选本目录</label>
      <input :id="`filter-${kind}`" v-model="query" type="search" :placeholder="kind === 'paper' ? '题名或编号' : '输入主题或关键词'" autocomplete="off" />
      <span role="status">{{ count }} 篇</span>
    </div>
    <div v-if="$slots.default" v-show="!query.trim() && !selected" class="directory-guide">
      <slot />
    </div>
    <section v-for="group in groups" :key="group.title" class="directory-group">
      <h2>{{ group.title }}</h2>
      <ol>
        <li v-for="page in group.pages" :key="page.id">
          <a class="directory-chapter" :href="withBase(page.link)" :data-lab="page.lab">
            <span v-if="isLab" class="lab-number">Lab {{ page.lab }}</span>
            <span v-if="isCourse" class="lesson-number">{{ page.order }}</span>
            <span>{{ page.title }}</span>
            <span aria-hidden="true">→</span>
          </a>
          <p>{{ page.description }}</p>
          <small v-if="page.originalTitle && page.originalUrl">原始资料 · <a :href="page.originalUrl" target="_blank" rel="noopener noreferrer">{{ page.originalTitle }}</a></small>
          <small v-for="item in page.otherReadings" :key="item.url" class="other-reading">
            <a :href="item.url" target="_blank" rel="noopener noreferrer"
               :aria-label="item.label + ' · ' + page.title">{{ item.label }}</a>
          </small>
          <small v-if="page.hardware">实验条件：{{ Array.isArray(page.hardware) ? page.hardware.join(' / ') : page.hardware }}</small>
        </li>
      </ol>
    </section>
    <p v-if="(isCourse || isLab) && !count" class="directory-empty">{{ selected ? '换个范围试试，或选择全部再查。' : '换个关键词，或用顶部搜索查看全文。' }}</p>
    <p v-else-if="!count" class="directory-empty">没有匹配的文章。可以换一个词，或用顶部搜索查看全文。</p>
  </div>
</template>

<style scoped>
.course-filter {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 6px 16px;
  margin-top: 24px;
  padding-top: 18px;
  border-top: 2px solid var(--vp-c-text-1);
  font-size: max(16px, .91em);
}
.course-filter label { font-weight: 600; grid-row: 1; }
.course-filter :is(input, select) {
  min-width: 0;
  width: 100%;
  min-height: 46px;
  border: 1px solid var(--vp-c-text-3);
  background: var(--vp-c-bg);
  border-radius: 6px;
  padding: 7px 10px;
  font: inherit;
  color: var(--vp-c-text-1);
}
.course-filter select { appearance: auto; }
.course-filter input::placeholder { color: var(--vp-c-text-2); }
.course-filter :is(input, select, button):focus-visible {
  outline: 2px solid var(--vp-c-brand-1);
  outline-offset: 2px;
}
.course-total {
  grid-column: 1 / -1;
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: var(--vp-c-text-2);
  font-variant-numeric: tabular-nums;
}
.course-total button { color: var(--vp-c-brand-1); font: inherit; min-height: 44px; }
.course-total button:disabled { visibility: hidden; }
.course-filter ~ .directory-group:first-of-type h2 { margin-top: 0 !important; }
.course-filter ~ .directory-group .directory-chapter {
  display: grid;
  grid-template-columns: 4ch 1fr auto;
  gap: .7em;
  font-size: 1.1em;
  line-height: 1.55;
}
.lesson-number {
  color: var(--vp-c-text-2);
  font-size: .85em;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  padding-top: .12em;
}
.directory-guide { margin: 16px 0 28px; }
.course-filter ~ .directory-group .directory-chapter[data-lab] { grid-template-columns: 1fr auto; row-gap: 2px; }
.lab-number { grid-column: 1 / -1; font-size: .78em; letter-spacing: .03em; color: var(--vp-c-text-2); font-variant-numeric: tabular-nums; }
.course-filter ~ .directory-group li p { font-size: max(16px, .94em); }
@media (max-width: 640px), (min-width: 960px) and (max-width: 1060px) {
  .course-filter { grid-template-columns: minmax(0, 1fr); }
  .course-filter label[for^="filter-"] { grid-row: 3; margin-top: 6px; }
}

.directory-filter { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; padding: 18px 0; border-top: 1px solid var(--vp-c-divider); border-bottom: 1px solid var(--vp-c-divider); margin-top: 32px; }
.directory-filter label { font-size: 14px; font-weight: 600; }
.directory-filter input { flex: 1 1 220px; min-width: 0; min-height: 44px; border: 1px solid var(--vp-c-divider); border-radius: 6px; padding: 7px 10px; background: var(--vp-c-bg); color: var(--vp-c-text-1); font-size: max(16px, .94em); }
.directory-filter span { font-size: 13px; color: var(--vp-c-text-2); font-variant-numeric: tabular-nums; }
.directory-group ol { list-style: none; padding: 0; }
.directory-group li { padding: 22px 0; border-bottom: 1px solid var(--vp-c-divider); margin: 0; }
.directory-chapter { display: flex; align-items: start; justify-content: space-between; gap: 16px; font-size: 19px; font-weight: 600; text-decoration: none; }
.directory-group a:hover { text-decoration: underline; }
.directory-group p { color: var(--vp-c-text-2); font-size: 15px; line-height: 1.8; margin: 10px 0 0; }
.directory-group small { display: block; color: var(--vp-c-text-2); margin-top: 8px; font-size: 13px; overflow-wrap: anywhere; }
.directory-group .other-reading { margin-top: 4px; }
.other-reading a { display: inline-block; max-width: 100%; padding-block: 5px; line-height: 1.6; }
.directory-empty { color: var(--vp-c-text-2); }
</style>
