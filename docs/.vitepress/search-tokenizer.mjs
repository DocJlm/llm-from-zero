// VitePress serializes this function for the browser: keep it self-contained.
// Deterministic overlapping Han pairs avoid differing server/browser dictionaries.
export function tokenizeSearch(text, fieldName) {
  // Unicode letters include Han: stop a Latin/number run before adjacent Chinese.
  const pieces = String(text).normalize('NFC').match(/\p{Script=Han}+|(?:(?!\p{Script=Han})[\p{L}\p{N}_])+/gu) || []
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
  return tokens
}
