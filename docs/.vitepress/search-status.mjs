// Titles are HTML-escaped for the displayed result. The accessible name is a
// plain attribute, so decode one layer there only. Keep this function self-contained.
export function searchLabel(titles, title) {
  const chars = { '&quot;': '"', '&#39;': "'", '&amp;': '&', '&lt;': '<', '&gt;': '>' }
  return [...titles, title].join(' > ').replace(/&(?:quot|#39|amp|lt|gt);/g, key => chars[key])
}

// The pinned VitePress 2.0.0-alpha.16 theme leaves the list blank until its
// dynamic import resolves. Add status inside the existing focus trap, outside
// the result list so a status can never be selected as a match.
export function searchStatus(source) {
  const open = 'const searchIndex = computedAsync(async () =>'
  const next = 'const disableQueryPersistence = computed('
  const start = source.indexOf(open)
  const end = source.indexOf(next)
  const template = /<ul\s+ref="resultsEl"/
  const label = `:aria-label="[...p.titles, p.title].join(' > ')"`
  if (source.split(label).length !== 2) throw Error('Review the VitePress search result label')
  if (start < 0 || end <= start || !template.test(source) || !source.includes('<style scoped>')) {
    throw Error('Review the VitePress local search dialog before upgrading')
  }
  const body = source.slice(start + open.length, end).trim()
  if (!body.startsWith('markRaw(') || !body.includes('MiniSearch.loadJSON') || !body.endsWith(')')) {
    throw Error('Review VitePress index loading')
  }
  // Recheck the source contract before adapting VitePress's synchronous query.
  const query = /results\.value = index\s+\.search\(filterTextValue\)\s+\.slice\(0, 16\) as \(SearchResult & Result\)\[\]/
  const clear = 'watch(filterText, () => {'
  if (!source.includes(clear) || !query.test(source)) throw Error('Review VitePress query handling')
  const runQuery = `const version = ++bookQuery
    bookPartError.value = false
    bookWaiting.value = true
    const current = () => !canceled && version === bookQuery && filterText.value === filterTextValue
    try {
      const matches = await index.search(filterTextValue)
      if (!current()) return
      results.value = matches.slice(0, 16) as (SearchResult & Result)[]
    } catch (error) {
      if (!current()) return
      results.value = []
      enableNoResults.value = false
      bookPartError.value = true
      console.error('全文搜索分组加载失败', error)
      return
    } finally {
      if (current()) bookWaiting.value = false
    }`
  const script = `const bookResultLabel = ${searchLabel.toString()}
let bookQuery = 0
const bookWaiting = ref(false)
const bookPartError = ref(false)
const bookSearchError = ref(false)
const searchIndex = computedAsync(async () => {
  bookSearchError.value = false
  try {
    return ${body.slice(0, -1).trim()}
  } catch (error) {
    bookSearchError.value = true
    console.error('全文搜索索引加载失败', error)
    return undefined
  }
})

`
  const notice = `<div v-if="!searchIndex || bookWaiting || bookPartError" class="book-index-state" role="status" aria-live="polite">
          <template v-if="bookPartError">
            <b>部分索引未能加载</b>
            <span>请检查网络连接，重新输入关键词再试。</span>
          </template>
          <template v-else>
            <b>{{ bookSearchError ? '未能加载全文索引' : '正在加载全文索引…' }}</b>
            <span>{{ bookSearchError ? '请检查网络连接，刷新页面后再试。' : '可以先输入关键词，加载后会自动搜索。' }}</span>
          </template>
        </div>

        `
  const style = `
.book-index-state {
  display: grid;
  gap: 4px;
  margin: 4px 8px 0;
  padding-inline-start: 12px;
  border-inline-start: 3px solid var(--vp-c-brand-1);
  font-size: 14px;
  line-height: 1.65;
  color: var(--vp-c-text-2);
}
.book-index-state b {
  color: var(--vp-c-text-1);
  font-size: 15px;
  font-weight: 600;
}
`
  return (source.slice(0,start) + script + source.slice(end))
    .replace(clear, clear + `
  // Invalidate earlier requests immediately, including the debounce interval.
  bookQuery++
  results.value = []
  bookPartError.value = false
  bookWaiting.value = false`)
    .replace(query, runQuery)
    .replace(label, ':aria-label="bookResultLabel(p.titles, p.title)"')
    .replace(template, match => notice + match)
    .replace('<style scoped>', match => match + style)
}
