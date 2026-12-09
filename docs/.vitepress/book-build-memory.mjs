import { fileURLToPath } from 'node:url'
import { createHash } from 'node:crypto'
import { packSearch } from './search-postings.mjs'
import { splitPostings } from './search-split.mjs'
import { searchStatus } from './search-status.mjs'

// The generated files stay on disk. VitePress only needs chunk names, module IDs
// and imports from the client build while it renders the pages.
export const bookBuildMemory = {
  name: 'book-build-memory',
  apply: 'build',
  enforce: 'pre',
  config(_config, { isSsrBuild }) {
    if (isSsrBuild) return { build: { copyPublicDir: false } }
  },
  resolveId(source, importer, options) {
    // Only the production search dialog reads this static index. Keep the
    // upstream package for SSR, index generation and all other consumers.
    if (!options.ssr && source === 'minisearch' &&
        importer?.replaceAll('\\', '/').split('?')[0].endsWith('/vitepress/dist/client/theme-default/components/VPLocalSearchBox.vue')) {
      return fileURLToPath(new URL('./search-reuse.mjs', import.meta.url)).replaceAll('\\', '/')
    }
    if (options.ssr && source === '@localSearchIndex') return '\0book-search-ssr'
  },
  load(id) {
    if (id === '\0book-search-ssr') return 'export default {}'
  },
  transform(source, id) {
    if (id.replaceAll('\\', '/').endsWith('/vitepress/dist/client/theme-default/components/VPLocalSearchBox.vue')) {
      return { code: searchStatus(source), map: null }
    }
    // VitePress 2.0.0-alpha.16 emits a JSON string literal for the root locale.
    // Keep the default lazy import, locale map and the SSR path untouched.
    if (id !== '/@localSearchIndexroot') return
    const prefix = 'export default '
    if (!source.startsWith(prefix)) throw Error('Unexpected VitePress search module')
    const raw = JSON.parse(source.slice(prefix.length).trim().replace(/;$/, ''))
    const packed = packSearch(JSON.parse(raw))
    // The audit can reconstruct and compare the entire input, independent
    // of concurrent Markdown indexing changing numeric IDs between builds.
    packed.sourceSHA256 = createHash('sha256').update(raw).digest('hex')
    // Small sites keep the inline path. Only emit static JSON on the client build.
    const manifest = raw.length > 500_000 ? splitPostings(packed, asset => this.emitFile(asset)) : packed
    return { code: prefix + JSON.stringify(JSON.stringify(manifest)), map: null }
  },
  writeBundle: {
    order: 'post',
    sequential: true,
    handler(_options, bundle) {
      for (const chunk of Object.values(bundle)) {
        // Each module's code getter retains its Rollup MagicString and the
        // compiler graph. The HTML renderer uses the separate moduleIds array.
        if (chunk.type === 'chunk') chunk.modules = Object.create(null)
      }
    }
  }
}
