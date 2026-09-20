export const FAVORITES_KEY = 'llm0-favorites-v1'

export function readFavorites(storage) {
  try {
    const value = JSON.parse(storage?.getItem(FAVORITES_KEY) || '[]')
    return new Set(Array.isArray(value) ? value.filter(id => typeof id === 'string') : [])
  } catch { return new Set() }
}

export function writeFavorites(storage, ids) {
  try {
    if (!storage) return false
    storage.setItem(FAVORITES_KEY, JSON.stringify([...ids]))
    return true
  } catch { return false }
}

export function getReadingStorage() {
  try { return window.localStorage } catch { return null }
}
