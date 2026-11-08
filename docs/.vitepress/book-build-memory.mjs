// The generated files stay on disk. VitePress only needs chunk names, module IDs
// and imports from the client build while it renders the pages.
export const bookBuildMemory = {
  name: 'book-build-memory',
  apply: 'build',
  enforce: 'pre',
  config(_config, { isSsrBuild }) {
    if (isSsrBuild) return { build: { copyPublicDir: false } }
  },
  resolveId(source, _importer, options) {
    if (options.ssr && source === '@localSearchIndex') return '\0book-search-ssr'
  },
  load(id) {
    if (id === '\0book-search-ssr') return 'export default {}'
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
