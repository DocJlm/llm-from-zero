import { normalizePosition } from './readingPosition.js'

// Version 1 bookmarks with only scrollY remain readable. The landmark is optional.
export const READING_BOOKMARK_VERSION = 1
// Adapted from Datawhale easy-vibe (CC BY-NC-SA 4.0). Keep this course's state isolated.
export const READING_BOOKMARK_KEY_PREFIX = 'llm0-reading-bookmark:'

export const getReadingBookmarkKey = (path) =>
  `${READING_BOOKMARK_KEY_PREFIX}${path || '/'}`

// The catalog uses clean paths. A search string or fragment changes the
// entry point, but both the article and the recent list need the same key.
export const articlePath = path => path.split(/[?#]/, 1)[0].replace(/\.html$/, '')

// Older progress keys included location.search. Read only records belonging
// to this catalog, once per refresh, without copying query strings to new keys.
export function articleBookmarks(storage, paths) {
  const wanted = new Set(paths)
  const latest = new Map()
  if (!storage) return latest
  for (const path of wanted) {
    const saved = readReadingBookmark(storage, path)
    if (saved) latest.set(path, saved)
  }
  try {
    const count = storage.length
    for (let i = 0; i < count; i++) {
      const key = storage.key(i)
      if (!key?.startsWith(READING_BOOKMARK_KEY_PREFIX)) continue
      const oldPath = key.slice(READING_BOOKMARK_KEY_PREFIX.length)
      const path = articlePath(oldPath)
      if (path === oldPath || !wanted.has(path)) continue
      const saved = readReadingBookmark(storage, oldPath)
      if (!saved || !Number.isSafeInteger(saved.updatedAt) || saved.updatedAt < 0) continue
      const current = latest.get(path)
      if (!current || saved.updatedAt > current.updatedAt) latest.set(path, { ...saved, path })
    }
  } catch {
    // Some storage implementations support getItem but not enumeration.
  }
  return latest
}

const clampNumber = (value, min, max, fallback = min) => {
  const numeric = Number(value)
  if (!Number.isFinite(numeric)) return fallback
  return Math.min(max, Math.max(min, numeric))
}

export const createReadingBookmark = ({
  path,
  title = '',
  section = '',
  scrollY = 0,
  progress = 0,
  position = null,
  now = () => Date.now()
}) => ({
  version: READING_BOOKMARK_VERSION,
  path: path || '/',
  title: String(title || '').trim(),
  section: String(section || '').trim(),
  scrollY: Math.max(0, Math.round(Number(scrollY) || 0)),
  progress: Math.round(clampNumber(progress, 0, 100, 0)),
  position: normalizePosition(position),
  updatedAt: now()
})

export const createReadingBookmarkSnapshot = ({
  path,
  getTitle = () => '',
  getSection = () => '',
  getScrollY = () => 0,
  getProgress = () => 0,
  getPosition = () => null,
  now = () => Date.now()
}) =>
  createReadingBookmark({
    path,
    title: getTitle(),
    section: getSection(),
    scrollY: getScrollY(),
    progress: getProgress(),
    position: getPosition(),
    now
  })

const normalizeBookmark = (
  value,
  expectedPath,
  maxScrollY = Number.MAX_SAFE_INTEGER
) => {
  if (!value || typeof value !== 'object') return null
  if (value.version !== READING_BOOKMARK_VERSION) return null
  if (value.path !== expectedPath) return null

  return {
    version: READING_BOOKMARK_VERSION,
    path: value.path,
    title: String(value.title || '').trim(),
    section: String(value.section || '').trim(),
    scrollY: Math.round(
      clampNumber(value.scrollY, 0, Math.max(0, maxScrollY), 0)
    ),
    progress: Math.round(clampNumber(value.progress, 0, 100, 0)),
    position: normalizePosition(value.position),
    updatedAt: Number(value.updatedAt) || 0
  }
}

export const readReadingBookmark = (storage, path, maxScrollY) => {
  if (!storage) return null

  try {
    const expectedPath = path || '/'
    const raw = storage.getItem(getReadingBookmarkKey(expectedPath))
    if (!raw) return null
    return normalizeBookmark(JSON.parse(raw), expectedPath, maxScrollY)
  } catch {
    return null
  }
}

export const writeReadingBookmark = (storage, bookmark) => {
  if (!storage || !bookmark?.path) return false

  try {
    storage.setItem(
      getReadingBookmarkKey(bookmark.path),
      JSON.stringify(bookmark)
    )
    return true
  } catch {
    return false
  }
}
