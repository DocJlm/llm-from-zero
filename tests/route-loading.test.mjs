import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import config from '../docs/.vitepress/config.mjs'

// A table of contents or an example moving in and out of view must not
// implicitly fetch another chapter. Explicit clicks still use the router.
test('viewport changes leave chapter navigation to the reader', () => {
  assert.equal(config.router?.prefetchLinks, false)
  const article = readFileSync(new URL('../docs/zh-cn/resources/index.md', import.meta.url), 'utf8')
  assert.match(article, /\[取件卡实验\]\(\/zh-cn\/labs\/answer-windows\)/)
  assert.match(article, /\[逐次对照\]\(\/zh-cn\/labs\/index-pool#same-recall\)/)
})
