// SubtleCrypto.digest consumes a complete buffer. Use the terminal path on larger inputs.
export const MAX_FILE_BYTES = 80 * 1024 * 1024

export function normalizedSHA256(value) {
  if (typeof value !== 'string') return ''
  const hex = value.trim().toLowerCase()
  return /^[0-9a-f]{64}$/.test(hex) ? hex : ''
}

export function identifyDownload(packages, value, filename = '') {
  const hash = normalizedSHA256(value)
  if (!hash) return {kind:'invalid'}
  const match = (kind, pkg, name, member) => ({
    kind, pkg, hash, name, member,
    renamed: Boolean(filename && filename !== name)
  })
  for (const pkg of packages) {
    if (pkg.hash === hash) return match('current',pkg,pkg.name)
    if (pkg.original === hash) return match('original',pkg,pkg.name)
    const previous = pkg.older.find(item=>item.hash===hash)
    if (previous) return match('retired',pkg,previous.name)
    const member = pkg.inside.find(item=>item.hash===hash)
    if (member) return match('member',pkg,member.path.split('/').at(-1),member)
  }
  const sameName = filename && packages.find(pkg=>pkg.name===filename)
  return {kind:'unknown',hash,sameName}
}

// A familiar filename or a match for an older ZIP cannot identify the layout of the current package.
function isCurrent(result) {
  return result?.kind === 'current' && result.pkg && result.hash === result.pkg.hash
}

export function recordedPath(result) {
  return isCurrent(result) ? result.pkg.recordedPath ?? null : null
}

export function tensorFiles(result) {
  return isCurrent(result) ? result.pkg.inventory ?? null : null
}

// A name or the current outer package alone cannot identify a historical archive.
export function archivedLicense(result) {
  if (!result?.pkg || !['retired','member'].includes(result.kind)) return null
  return result.pkg.archivedNotices?.[result.hash] ?? null
}

export function noticeScope(result) {
  if (isCurrent(result)) return result.pkg.notes[0].startsWith('查来源记录') ? 'source' : 'package'
  if (result?.kind === 'member') return 'member'
  if (result?.pkg || result?.sameName) return 'comparison'
  return null
}

export async function fileSHA256(file, subtle = globalThis.crypto?.subtle) {
  if (!subtle?.digest || !file.arrayBuffer || file.size>MAX_FILE_BYTES) return ''
  const bytes = await file.arrayBuffer()
  const hash = await subtle.digest('SHA-256',bytes)
  return Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')
}
