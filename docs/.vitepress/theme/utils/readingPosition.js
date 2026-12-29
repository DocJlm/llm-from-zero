// A landmark within this article, never a selector or a copy of the reader's text.
// The reference line clears the default theme's sticky navigation at all breakpoints.
const referenceY = height => Math.min(128, height / 2)

// Capture the initial router inset only if it actually clears the reading line.
// A layout shift before the first ResizeObserver callback can already have moved
// the focused section down into the next line of text.
export function linkedHeadingInset(top, viewportHeight) {
  const preferred = Math.min(124, referenceY(viewportHeight))
  return top >= 96 && top <= preferred ? top : preferred
}

// destination rounds scrollY to whole CSS pixels. Use that same boundary for
// both the saved heading and its name, even after fractional layout shifts.
const reached = (top, y) => Math.round(top - y) <= 0
const headingBlock = block => /^H[1-4]$/.test(block.tagName) && !!block.id

export function readingSection(headings, viewportHeight) {
  const y = referenceY(viewportHeight)
  let current = ''
  for (const heading of headings) {
    if (heading.closest('details:not([open])')) continue
    const { top, height } = heading.getBoundingClientRect()
    if (height <= 0) continue
    if (!reached(top, y)) break
    // VitePress appends a zero-width permalink to the title.
    current = (heading.textContent || '').replace(/[\s\u200b]+$/u, '').trimStart()
  }
  return current
}

const section = el => /^H[1-3]$/.test(el.tagName) && !!el.id
const validOffset = ({ fraction, gap }) =>
  Number.isFinite(fraction) && fraction >= 0 && fraction <= 1 &&
  Number.isFinite(gap) && gap >= 0 && gap <= 128
const offset = (distance, height) => ({
  fraction: Math.min(1, distance / height), gap: Math.max(0, distance - height)
})

export function normalizePosition(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null
  const { heading, tag, ordinal, fraction, gap } = value
  if (typeof heading !== 'string' || !heading || heading.length > 512 ||
      typeof tag !== 'string' || !/^[A-Z][A-Z0-9-]{0,63}$/.test(tag) ||
      !Number.isSafeInteger(ordinal) || ordinal < 0 || ordinal > 10000 ||
      !validOffset(value)) return null
  const pos = { heading, tag, ordinal, fraction, gap }
  const inner = value.inside
  if (tag === 'DETAILS' && gap === 0 && inner && !Array.isArray(inner) &&
      Number.isSafeInteger(inner.index) && inner.index > 0 && inner.index <= 10000 &&
      Number.isInteger(inner.stamp) && inner.stamp >= 0 && inner.stamp <= 0xffffffff &&
      validOffset(inner)) {
    const { index, stamp, fraction, gap } = inner
    pos.inside = { index, stamp, fraction, gap }
  }
  return pos
}

// Identical summaries are common. Guard against reusing a position in an edited
// answer without persisting the answer itself. This is a change hint, not a proof.
function answerStamp(box) {
  let hash = 2166136261
  for (const child of box.children) {
    const text = child.tagName + ':' + child.textContent.replace(/\s+/g, '') + '\n'
    for (let i = 0; i < text.length; i++) hash = Math.imul(hash ^ text.charCodeAt(i), 16777619)
  }
  return hash >>> 0
}

function answerPosition(box, y) {
  if (box.children[0]?.tagName !== 'SUMMARY') return
  let inside
  for (let i = 1; i < box.children.length; i++) {
    const { top, height } = box.children[i].getBoundingClientRect()
    if (height <= 0) continue
    if (top > y) break
    inside = { index: i, ...offset(y - top, height) }
  }
  if (inside) return { ...inside, stamp: answerStamp(box) }
}

// The outer landmark uses direct article children only. A heading inside
// a solution must never change the identity of a later paragraph.
export function describePosition(block, y) {
  if (!block) return null
  const { top, height } = block.getBoundingClientRect()
  if (height <= 0) return null
  if (top > y) {
    if (!headingBlock(block) || !reached(top, y)) return null
    y = top
  }
  let heading = block
  let ordinal = 0
  while (heading && !section(heading)) {
    heading = heading.previousElementSibling
    if (heading?.tagName === block.tagName) ordinal++
  }
  if (!heading) return null
  return normalizePosition({
    heading: heading.id, tag: block.tagName, ordinal,
    ...offset(y - top, height),
    inside: block.tagName === 'DETAILS' && block.open && y < top + height
      ? answerPosition(block, y) : undefined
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
    if (r.top > y && !(headingBlock(el) && reached(r.top, y))) break
    previous = el
  }
  return describePosition(previous, y)
}

function findBlock(heading, pos) {
  let ordinal = 0
  for (let el = heading; el; el = el.nextElementSibling) {
    if (el !== heading && section(el)) break
    if (el.tagName === pos.tag && ordinal++ === pos.ordinal) return el
  }
}

const findHeading = (article, pos) =>
  Array.from(article.children).find(el => section(el) && el.id === pos.heading)

// Open once, before measuring the new scroll limit. A resize must never reopen
// a solution that the reader has just closed.
export function reopenAnswer(article, saved) {
  const pos = normalizePosition(saved.position)
  if (!article || !pos?.inside || saved.scrollY <= 0) return
  const box = findBlock(findHeading(article, pos), pos)
  if (box?.children[0]?.tagName !== 'SUMMARY' || !box.children[pos.inside.index] ||
      answerStamp(box) !== pos.inside.stamp) return
  box.open = true
  return box.children[pos.inside.index]
}

export function destination(article, saved, viewportHeight, scrollY, limit, answer) {
  const clamp = n => Math.max(0, Math.min(limit, Math.round(n)))
  const pos = normalizePosition(saved.position)
  if (!article || !pos || saved.scrollY <= 0) return clamp(saved.scrollY)
  const heading = findHeading(article, pos)
  if (!heading) return clamp(saved.scrollY)
  const guide = referenceY(viewportHeight)
  const block = findBlock(heading, pos)
  if (block) {
    const inside = pos.inside && block.open && answer && block.children[pos.inside.index] === answer
    const { top, height } = (inside ? answer : block).getBoundingClientRect()
    const { fraction, gap } = inside ? pos.inside : pos
    if (height > 0) return clamp(scrollY + top + fraction * height + gap - guide)
  }
  // A removed block must not turn into one from the following section.
  return clamp(scrollY + heading.getBoundingClientRect().top - guide)
}
