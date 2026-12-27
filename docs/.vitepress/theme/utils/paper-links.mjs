// Show full text only when the article actually cites that version.
import { sourceURL } from './reader-sources.mjs'

function counterpart(primary, url) {
  const arxiv = /^https:\/\/arxiv\.org\/abs\/(\d{4}\.\d{4,5}v\d+)$/.exec(primary)
  if (arxiv) {
    if (url === 'https://arxiv.org/pdf/' + arxiv[1]) return '同版全文（PDF）'
    if (url === 'https://arxiv.org/html/' + arxiv[1]) return '同版全文（HTML）'
  }
  const acl = /^https:\/\/aclanthology\.org\/([\w.-]+)\/$/.exec(primary)
  if (acl && url === 'https://aclanthology.org/' + acl[1] + '.pdf') return '论文全文（PDF）'
  const pmlr = /^https:\/\/proceedings\.mlr\.press\/(v\d+)\/(\w+)\.html$/.exec(primary)
  if (pmlr && url === 'https://proceedings.mlr.press/' + pmlr[1] + '/' + pmlr[2] + '/' + pmlr[2] + '.pdf') return '论文全文（PDF）'
  const neurips = /^https:\/\/proceedings\.neurips\.cc\/paper_files\/paper\/\d{4}\/hash\/[a-f0-9]+-Abstract\.html$/
  if (neurips.test(primary) && url === primary.replace('/hash/', '/file/').replace('-Abstract.html', '-Paper.pdf')) return '论文全文（PDF）'
  return ''
}

export function extraPaperLinks({ id, kind, originalUrl, sources }) {
  if (kind !== 'paper') return []
  const seen = new Set([originalUrl])
  const links = []
  for (const { url, directoryLabel } of sources) {
    const automatic = counterpart(originalUrl, url)
    if (!automatic && directoryLabel === undefined) continue
    const label = directoryLabel === undefined ? automatic : directoryLabel
    if (seen.has(url) || !sourceURL(url) || typeof label !== 'string' || !label.trim()) {
      throw new Error('Invalid extra paper link in ' + id)
    }
    seen.add(url)
    links.push({ label: label.trim(), url })
  }
  return links
}
