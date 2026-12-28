import { readFile } from 'node:fs/promises'
import { extraPaperLinks } from '../utils/paper-links.mjs'

// The full catalog remains available to build checks and research scripts.
export default {
  watch: ['./catalog.json'],
  async load([catalogFile]) {
    const pages = JSON.parse(await readFile(catalogFile, 'utf8'))
    return pages.map(page => {
      const { id, kind, order, link, title, description, family, part, hardware, codeLink, originalTitle, originalUrl } = page
      const entry = { id, kind, link, title, description, family, part, hardware, codeLink }
      if (kind === 'course') entry.order = order
      if (kind === 'model') entry.versions = page.versions
      if (kind === 'paper') {
        Object.assign(entry, { originalTitle, originalUrl })
        const other = extraPaperLinks(page)
        if (other.length) entry.otherReadings = other
      }
      return entry
    })
  }
}
