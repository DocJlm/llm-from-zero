import MiniSearch from 'minisearch'
import { openPostings } from './search-postings.mjs'

function readIndex(json, options) {
  const data = JSON.parse(json)
  if (!Object.hasOwn(data, 'bookPostings')) return MiniSearch.loadJS(data, options)
  const unpack = openPostings(data)
  const search = options.searchOptions
  // The production dialog uses the book's pure tokenizer, default lowercase
  // processing, and no fuzziness. Other query modes need the complete index.
  if (!options.tokenize || options.processTerm || search?.tokenize ||
      search?.processTerm || search?.fuzzy !== false) return MiniSearch.loadJS(unpack(), options)
  return {
    search(query, overrides) {
      const terms = typeof query === 'string' && overrides === undefined
        ? options.tokenize(query).map(t => t.toLowerCase()).filter(Boolean)
        : undefined
      return MiniSearch.loadJS(unpack(terms), options).search(query, overrides)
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
export function makeLoader(clock = globalThis) {
  let cached, timer
  function clear() {
    clock.clearTimeout(timer)
    cached = undefined
  }
  function loadJSON(json, options) {
    if (!cached || clock.performance.now() >= cached.until ||
        cached.json !== json || !sameOptions(cached.options, options)) {
      clear()
      cached = { json, options, index: readIndex(json, options) }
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
