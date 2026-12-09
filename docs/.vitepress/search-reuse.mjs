import MiniSearch from 'minisearch'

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
      cached = { json, options, index: MiniSearch.loadJSON(json, options) }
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
