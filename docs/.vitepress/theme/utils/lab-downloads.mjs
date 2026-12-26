// SubtleCrypto.digest consumes a complete buffer. Use the terminal path on larger inputs.
export const MAX_FILE_BYTES = 80 * 1024 * 1024

export function normalizedSHA256(value) {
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
export function recordedPath(result) {
  if (result?.kind !== 'current' || !result.pkg || result.hash !== result.pkg.hash) return null
  return result.pkg.recordedPath ?? null
}

export async function fileSHA256(file, subtle = globalThis.crypto?.subtle) {
  if (!subtle?.digest || !file.arrayBuffer || file.size>MAX_FILE_BYTES) return ''
  const bytes = await file.arrayBuffer()
  const hash = await subtle.digest('SHA-256',bytes)
  return Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')
}
