// A landmark within this article, never a selector or a copy of the reader's text.
// The reference line clears the default theme's sticky navigation at all breakpoints.
const referenceY = height => Math.min(128, height / 2)
const section = el => /^H[1-3]$/.test(el.tagName) && !!el.id

export function normalizePosition(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null
  const { heading, tag, ordinal, fraction, gap } = value
  if (typeof heading !== 'string' || !heading || heading.length > 512 ||
      typeof tag !== 'string' || !/^[A-Z][A-Z0-9-]{0,63}$/.test(tag) ||
      !Number.isSafeInteger(ordinal) || ordinal < 0 || ordinal > 10000 ||
      !Number.isFinite(fraction) || fraction < 0 || fraction > 1 ||
      !Number.isFinite(gap) || gap < 0 || gap > 128) return null
  return { heading, tag, ordinal, fraction, gap }
}

// Only direct children of the Markdown article participate. In particular, an h3
// inside an interactive example must not change the identity of the next paragraph.
export function describePosition(block, y) {
  if (!block) return null
  const { top, height } = block.getBoundingClientRect()
  if (height <= 0 || top > y) return null
  let heading = block
  let ordinal = 0
  while (heading && !section(heading)) {
    heading = heading.previousElementSibling
    if (heading?.tagName === block.tagName) ordinal++
  }
  if (!heading) return null
  return normalizePosition({
    heading: heading.id, tag: block.tagName, ordinal,
    fraction: Math.min(1, (y - top) / height), gap: Math.max(0, y - top - height)
  })
}

export function currentPosition(article) {
  if (!article || window.scrollY <= 0) return null
  const y = referenceY(window.innerHeight)
  const rect = article.getBoundingClientRect()
  if (rect.top > y || rect.bottom < y) return null
  // Avoid measuring the entire article on scroll. This runs once after scrolling stops.
  const point = document.elementsFromPoint(rect.left + rect.width / 2, y)
  const block = point.find(node => node.parentElement === article)
  if (block) return describePosition(block, y)
  // If the reference line falls in a margin, keep the distance from the preceding block.
  let previous
  for (const el of article.children) {
    const r = el.getBoundingClientRect()
    if (!r.height) continue
    if (r.top > y) break
    previous = el
  }
  return describePosition(previous, y)
}

export function destination(article, saved, viewportHeight, scrollY, limit) {
  const clamp = n => Math.max(0, Math.min(limit, Math.round(n)))
  const pos = normalizePosition(saved.position)
  if (!article || !pos || saved.scrollY <= 0) return clamp(saved.scrollY)
  const heading = Array.from(article.children).find(el => section(el) && el.id === pos.heading)
  if (!heading) return clamp(saved.scrollY)
  const guide = referenceY(viewportHeight)
  let ordinal = 0
  for (let el = heading; el; el = el.nextElementSibling) {
    if (el !== heading && section(el)) break
    if (el.tagName !== pos.tag || ordinal++ !== pos.ordinal) continue
    const { top, height } = el.getBoundingClientRect()
    if (height > 0) return clamp(scrollY + top + pos.fraction * height + pos.gap - guide)
    break
  }
  // A removed block must not turn into one from the following section.
  return clamp(scrollY + heading.getBoundingClientRect().top - guide)
}
