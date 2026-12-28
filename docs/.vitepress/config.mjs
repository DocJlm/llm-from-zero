// VitePress/KaTeX reading stack adapted from Datawhale easy-vibe; see THIRD_PARTY_NOTICES.md.
import { defineConfig } from 'vitepress'
import { katex } from '@mdit/plugin-katex'
import { buildSidebar, sections } from './content.mjs'
import { checkMathOutput, useStaticMath } from './math-output.mjs'
import { cacheMathSpans } from './math-lean.mjs'
import { mermaidFences } from './mermaid-fence.mjs'
import { markFinalBlankLines, restoreFinalBlankLines } from './final-blank-lines.mjs'
import { tokenizeSearch } from './search-tokenizer.mjs'
import { headingLabel, renderForSearch, searchHeadingMath } from './search-markdown.mjs'
import { deferInterFontPreload } from './font-preload.mjs'
import { bookBuildMemory } from './book-build-memory.mjs'
import { zipSizes } from './zip-sizes.mjs'

export default defineConfig({
  lang: 'zh-CN',
  title: '零基础入门大模型',
  description: '从第一行 Python 到现代大模型的原理、训练与应用。系统课程、模型专题、论文带读和分档实验。',
  base: '/llm-from-zero/',
  // Vite copies public assets separately. Markdown attachments are not site routes.
  srcExclude: ['public/**'],
  cleanUrls: true,
  // Keep fragment targets below the compact navigation and at or above the
  // reading line (128px), including h3 and h4 headings with no top padding.
  scrollOffset: 124,
  // Examples can move unrelated chapter links into view while offline.
  // Load those chapters when followed, independent of viewport changes.
  router: { prefetchLinks: false },
  buildConcurrency: 8,
  vite: { plugins: [bookBuildMemory], build: { license: { fileName: 'notices/dependencies.txt' } } },
  vue: { template: { compilerOptions: { nodeTransforms: [cacheMathSpans] } } },
  lastUpdated: true,
  ignoreDeadLinks: false,
  transformHtml: deferInterFontPreload,
  sitemap: { hostname: 'https://docjlm.github.io/llm-from-zero/' },
  head: [
    ['meta', { name: 'theme-color', content: '#0071e3' }],
    ['link', { rel: 'icon', type: 'image/svg+xml', href: '/llm-from-zero/favicon.svg' }]
  ],
  markdown: { codeCopyButtonTitle: '复制代码', codeTransformers: [restoreFinalBlankLines], config: md => {
    md.use(markFinalBlankLines)
    md.use(katex, { throwOnError: true, trust: false, transformer: checkMathOutput })
    md.use(useStaticMath)
    md.use(searchHeadingMath)
    md.use(mermaidFences)
    md.use(zipSizes)
    const renderLink = md.renderer.rules.link_open
    md.renderer.rules.link_open = (tokens, index, options, env, renderer) => {
      const token = tokens[index]
      if (token.attrGet('class')?.split(/\s+/).includes('header-anchor')) {
        const label = token.attrGet('aria-label') || ''
        const title = headingLabel(tokens, index)
        token.attrSet('aria-label', title ? `定位到“${title}”` : label.replace(/^Permalink to /, '定位到'))
      }
      return renderLink ? renderLink(tokens, index, options, env, renderer) : renderer.renderToken(tokens, index, options)
    }
  } },
  themeConfig: {
    siteTitle: '零基础入门大模型',
    nav: [...sections.slice(0, 5).map(([path, text]) => ({ text, link: `/zh-cn/${path}/` })), { text: '我的阅读', link: '/zh-cn/reading' }],
    sidebar: buildSidebar(),
    outline: { level: [2, 3], label: '这一页' },
    search: { provider: 'local', options: {
      _render: renderForSearch,
      miniSearch: { options: { tokenize: tokenizeSearch }, searchOptions: { combineWith: 'AND', fuzzy: false, prefix: true } },
      locales: { root: { translations: {
      button: { buttonText: '搜索', buttonAriaLabel: '搜索教程' },
      modal: { displayDetails: '显示详细内容', resetButtonTitle: '清空', backButtonTitle: '关闭', noResultsText: '没有找到相关内容', footer: { selectText: '选择', navigateText: '切换', closeText: '关闭' } }
    } } } } },
    socialLinks: [{ icon: 'github', link: 'https://github.com/DocJlm/llm-from-zero' }],
    editLink: { pattern: 'https://github.com/DocJlm/llm-from-zero/edit/main/docs/:path', text: '在 GitHub 上改进这一页' },
    docFooter: { prev: '上一节', next: '下一节' },
    returnToTopLabel: '回到顶部', sidebarMenuLabel: '目录', darkModeSwitchLabel: '外观',
    skipToContentLabel: '跳到正文', darkModeSwitchTitle: '切换为深色', lightModeSwitchTitle: '切换为浅色',
    lastUpdated: { text: '更新于', formatOptions: { dateStyle: 'medium' } },
    footer: { message: '基于 <a href="https://github.com/datawhalechina/easy-vibe">Datawhale easy-vibe</a> 改造 · <a href="/llm-from-zero/zh-cn/resources/#site-credits">CC BY-NC-SA 4.0 与第三方许可</a>', copyright: '零基础入门大模型' }
  }
})
