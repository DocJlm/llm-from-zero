import { readFile } from 'node:fs/promises'

// The full catalog remains available to build checks and research scripts.
export default {
  watch: ['./catalog.json'],
  async load([catalogFile]) {
    const pages = JSON.parse(await readFile(catalogFile, 'utf8'))
    return pages.map(({ id, kind, order, link, title, description, family, part, hardware, codeLink, originalTitle, originalUrl }) => ({
      id, kind, link, title, description, family, part, hardware, codeLink,
      ...(kind === 'course' ? { order } : {}),
      ...(kind === 'paper' ? { originalTitle, originalUrl } : {})
    }))
  }
}
