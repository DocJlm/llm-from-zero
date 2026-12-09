// The pinned VitePress 2.0.0-alpha.16 theme leaves the list blank until its
// dynamic import resolves. Add status inside the existing focus trap, outside
// the result list so a status can never be selected as a match.
export function searchStatus(source) {
  const open = 'const searchIndex = computedAsync(async () =>'
  const next = 'const disableQueryPersistence = computed('
  const start = source.indexOf(open)
  const end = source.indexOf(next)
  const template = /<ul\s+ref="resultsEl"/
  if (start < 0 || end <= start || !template.test(source) || !source.includes('<style scoped>')) {
    throw Error('Review the VitePress local search dialog before upgrading')
  }
  const body = source.slice(start + open.length, end).trim()
  if (!body.startsWith('markRaw(') || !body.includes('MiniSearch.loadJSON') || !body.endsWith(')')) {
    throw Error('Review VitePress index loading')
  }
  const script = `const bookSearchError = ref(false)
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
  const notice = `<div v-if="!searchIndex" class="book-index-state" role="status" aria-live="polite">
          <b>{{ bookSearchError ? '未能加载全文索引' : '正在加载全文索引…' }}</b>
          <span>{{ bookSearchError ? '请检查网络连接，刷新页面后再试。' : '可以先输入关键词，加载后会自动搜索。' }}</span>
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
    .replace(template, match => notice + match)
    .replace('<style scoped>', match => match + style)
}
