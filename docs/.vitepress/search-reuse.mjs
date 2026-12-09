import MiniSearch from 'minisearch'
import { openPostings } from './search-postings.mjs'

async function fetchPart({fileName,integrity}) {
  if (!/^assets\/search\/[a-f0-9]{32}\.json$/.test(fileName) || !integrity?.startsWith('sha256-')) {
    throw Error('Invalid search asset')
  }
  const response = await fetch(import.meta.env.BASE_URL + fileName, {
    integrity, mode: 'same-origin', redirect: 'error', credentials: 'omit', referrerPolicy: 'no-referrer'
  })
  if (!response.ok) throw Error('Search asset HTTP ' + response.status)
  return response.json()
}

function readIndex(json, options, readPart) {
  const data = JSON.parse(json)
  if (!Object.hasOwn(data, 'bookPostings')) return MiniSearch.loadJS(data, options)
  const search = options.searchOptions
  const narrow = options.tokenize && !options.processTerm && !search?.tokenize &&
    !search?.processTerm && search?.fuzzy === false
  const tokens = (query, overrides) => narrow && typeof query === 'string' && overrides === undefined
    ? options.tokenize(query).map(t => t.toLowerCase()).filter(Boolean)
    : undefined

  if (!data.parts) {
    const unpack = openPostings(data)
    if (!narrow) return MiniSearch.loadJS(unpack(), options)
    return {
      search(query, overrides) {
        return MiniSearch.loadJS(unpack(tokens(query, overrides)), options).search(query, overrides)
      }
    }
  }

  const { parts, ...header } = data
  // A failed asset must neither yield partial matches nor poison the next lookup.
  const pending = new Map()
  function get(part) {
    if (!pending.has(part)) {
      const request = Promise.resolve().then(() => readPart(part)).then(rows => {
        if (!Array.isArray(rows) || rows.length !== part.count) throw Error('Incomplete search asset')
        return rows
      }).catch(error => {
        pending.delete(part)
        throw error
      })
      pending.set(part, request)
    }
    return pending.get(part)
  }
  return {
    async search(query, overrides) {
      const terms = tokens(query, overrides)
      if (terms?.length === 0) return []
      const keys = terms && [...new Set(terms.map(term => term[0]))]
      const needed = keys ? parts.filter(p => keys.some(k => p.initials.includes(k))) : parts
      if (!needed.length) return []
      // Promise.all keeps the manifest order even if requests finish out of order.
      const rows = (await Promise.all(needed.map(get))).flat()
      const plain = openPostings({ ...header, rows })(terms)
      return MiniSearch.loadJS(plain, options).search(query, overrides)
    }
  }
}

// VitePress 2.0.0-alpha.16 recreates its search dialog and options on each
// opening. Options here are plain records, arrays and the tokenizer function.
function sameOptions(a, b) {
  if (Object.is(a, b)) return true
  if (!a || !b || typeof a !== 'object' || typeof b !== 'object') return false
  const proto = Object.getPrototypeOf(a)
  if (proto !== Object.getPrototypeOf(b) || (proto !== Object.prototype && proto !== Array.prototype)) return false
  const keys = Object.keys(a)
  return keys.length === Object.keys(b).length &&
    keys.every(key => Object.hasOwn(b, key) && sameOptions(a[key], b[key]))
}

// One read-only index per tab for a short burst of lookups. Retain no
// queries, results or DOM. The open dialog keeps its own normal reference.
export function makeLoader(clock = globalThis, readPart = fetchPart) {
  let cached, timer
  function clear() {
    clock.clearTimeout(timer)
    cached = undefined
  }
  function loadJSON(json, options) {
    if (!cached || clock.performance.now() >= cached.until ||
        cached.json !== json || !sameOptions(cached.options, options)) {
      clear()
      cached = { json, options, index: readIndex(json, options, readPart) }
    }
    clock.clearTimeout(timer)
    cached.until = clock.performance.now() + 30000
    timer = clock.setTimeout(clear, 30000)
    return cached.index
  }
  return { loadJSON, clear }
}

const loader = makeLoader()
if (typeof window !== 'undefined') window.addEventListener('pagehide', loader.clear)

export default class BookSearch extends MiniSearch {
  static loadJSON(json, options) {
    return loader.loadJSON(json, options)
  }
}
