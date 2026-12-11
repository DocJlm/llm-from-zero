// VitePress serializes this function for the browser: keep it self-contained.
// Deterministic overlapping Han pairs avoid differing server/browser dictionaries.
export function tokenizeSearch(text, fieldName) {
  // Unicode letters include Han: stop a Latin/number run before adjacent Chinese.
  const normalized = String(text).normalize('NFC')
  const pieces = normalized.match(/\p{Script=Han}+|(?:(?!\p{Script=Han})[\p{L}\p{N}_])+/gu) || []
  const tokens = []
  for (const piece of pieces) {
    if (!/^\p{Script=Han}+$/u.test(piece)) {
      tokens.push(piece.toLowerCase())
      continue
    }
    const chars = Array.from(piece)
    if (fieldName !== undefined || chars.length === 1) tokens.push(...chars)
    for (let index = 0; index + 1 < chars.length; index++) {
      tokens.push(chars[index] + chars[index + 1])
    }
  }
  // Readers often omit punctuation when typing a heading. Keep the original
  // terms and add just the new pairs at those gaps in the title field. Do
  // not join separate sentences in the body or adjacent breadcrumb titles.
  if (fieldName === 'title') {
    const gaps = /(\p{Script=Han})[ \t]*[，、：；。！？,;:!?]+[ \t]*(?=(\p{Script=Han}))/gu
    const seen = new Set(tokens)
    for (const [, left, right] of normalized.matchAll(gaps)) {
      const pair = left + right
      if (!seen.has(pair)) {
        tokens.push(pair)
        seen.add(pair)
      }
    }
  }
  return tokens
}
