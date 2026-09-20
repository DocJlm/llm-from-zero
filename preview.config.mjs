// Preview the VitePress build with Vite's gzip defaults.
// VitePress alpha.16 compresses each response with Brotli; see research/search-transfer-probe.json.
import fs from 'node:fs'
import path from 'node:path'
import site from './docs/.vitepress/config.mjs'

export default {
  root: 'docs',
  base: site.base,
  appType: 'mpa',
  build: { outDir: '.vitepress/dist' },
  preview: { host: '127.0.0.1' },
  plugins: [{
    name: 'vitepress-preview-pages',
    configurePreviewServer(server) {
      const output = path.resolve(server.config.root, server.config.build.outDir)
      const isFile = file => fs.statSync(file, { throwIfNoEntry: false })?.isFile()
      // Vite has already resolved clean URLs here. Preserve directory links and the site's 404 page.
      return () => server.middlewares.use((req, res, next) => {
        if (!['GET', 'HEAD'].includes(req.method)) return next()
        const accept = req.headers.accept ?? '*/*'
        if (!accept.includes('text/html') && !accept.includes('*/*')) return next()
        let url, requested
        try {
          url = new URL(req.url, 'http://preview.local')
          requested = path.resolve(output, '.' + decodeURIComponent(url.pathname))
        } catch { return next() }
        if (requested !== output && !requested.startsWith(output + path.sep)) return next()
        if (isFile(requested)) return next()
        if (!url.pathname.endsWith('/') && isFile(path.join(requested, 'index.html'))) {
          res.writeHead(302, { Location: site.base + url.pathname.slice(1) + '/' + url.search })
          return res.end()
        }
        res.statusCode = 404
        res.setHeader('Content-Type', 'text/html; charset=utf-8')
        if (req.method === 'HEAD') return res.end()
        try { res.end(fs.readFileSync(path.join(output, '404.html'))) }
        catch (error) { next(error) }
      })
    }
  }]
}
