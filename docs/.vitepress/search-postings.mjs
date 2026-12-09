// Static MiniSearch 7.2.0 v2 index only. No document or field is dropped.
// Base-32 digits with a continuation bit, printable without JSON escapes.
const digits = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_'

function encode(n) {
  if (!Number.isSafeInteger(n) || n < 0) throw Error('Invalid search integer')
  let s = ''
  while (n >= 32) {
    s += digits[32 + n % 32]
    n = Math.floor(n / 32)
  }
  return s + digits[n]
}

function packFields(fields) {
  let out = ''
  for (const [field, entries] of Object.entries(fields)) {
    out += encode(Number(field))
    let previous = -1
    // Integer object keys enumerate in increasing order. Zero ends a field.
    for (const [id, count] of Object.entries(entries)) {
      const delta = Number(id) - previous
      if (delta <= 0 || !Number.isSafeInteger(count) || count < 1) throw Error('Invalid search frequency')
      out += encode(2 * delta + (count > 1 ? 1 : 0))
      if (count > 1) out += encode(count)
      previous = Number(id)
    }
    out += digits[0]
  }
  return out
}

function unpackFields(s) {
  let offset = 0
  function read() {
    let value = 0, place = 1
    for (;;) {
      const digit = digits.indexOf(s[offset++])
      if (digit < 0 || place > Number.MAX_SAFE_INTEGER) throw Error('Invalid search integer')
      value += (digit % 32) * place
      if (!Number.isSafeInteger(value)) throw Error('Search integer overflow')
      if (digit < 32) return value
      place *= 32
    }
  }
  const fields = {}
  while (offset < s.length) {
    const field = read()
    const entries = {}
    let id = -1
    for (let n = read(); n; n = read()) {
      id += Math.floor(n / 2)
      const count = n % 2 ? read() : 1
      if (n < 2 || !count || !Number.isSafeInteger(id)) throw Error('Invalid posting')
      entries[id] = count
    }
    fields[field] = entries
  }
  return fields
}

export function packSearch(data) {
  const { index, serializationVersion, ...header } = data
  if (serializationVersion !== 2 || data.dirtCount !== 0 || !Array.isArray(index)) {
    throw Error('Recheck static search serialization before building')
  }
  const rows = index.map(([term, fields]) => {
    const packed = packFields(fields)
    if (!term || JSON.stringify(unpackFields(packed)) !== JSON.stringify(fields)) {
      throw Error('Search posting round trip failed')
    }
    return [term, packed]
  })
  return { ...header, bookPostings: 1, rows }
}

// Reuse MiniSearch's own scoring and result construction. Keep all documents,
// field lengths, and global averages even when only a few terms match.
export function openPostings({ bookPostings, rows, sourceSHA256, ...header }) {
  if (bookPostings !== 1) throw Error('Unknown search packing')
  const buckets = new Map()
  for (const row of rows) {
    const key = row[0][0]
    if (!buckets.has(key)) buckets.set(key, [])
    buckets.get(key).push(row)
  }
  return function unpack(terms) {
    const index = []
    if (!terms) {
      for (const [term, text] of rows) index.push([term, unpackFields(text)])
    } else {
      // A term can match several overlapping prefixes. Decode it once, keeping
      // the original insertion order within each prefix for score ties.
      const groups = new Map()
      for (const token of new Set(terms)) {
        if (!groups.has(token[0])) groups.set(token[0], [])
        groups.get(token[0]).push(token)
      }
      for (const [key, prefixes] of groups) {
        for (const [term, text] of buckets.get(key) || []) {
          if (prefixes.some(p => term.startsWith(p))) index.push([term, unpackFields(text)])
        }
      }
    }
    return { ...header, index, serializationVersion: 2 }
  }
}
