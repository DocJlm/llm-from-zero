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
  // Keep the old component terms. With AND + prefix search, "1" and "5"
  // alone also match "0.1" followed elsewhere by "500". Require adjacency.
  // Dotted versions keep overlapping pairs, so "3.12" still finds "3.12.16".
  for (const [, run] of normalized.matchAll(/(?:^|\D)(\d+(?:\.\d+)+)/g)) {
    const groups = run.split('.')
    for (let i = 1; i < groups.length; i++) tokens.push(groups[i - 1] + '.' + groups[i])
  }
  return tokens
}
