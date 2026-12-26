const units = { GB: 1e9, GiB: 2 ** 30 }
const names = { v35: 'Qwen3.5', v4: 'Qwen4', fp8: 'Qwen4 FP8' }

export function storageRows(records, part = 'all', unit = 'GB') {
  if (!['GB', 'GiB'].includes(unit) || !['all', 'ngram', 'rest'].includes(part))
    throw new RangeError('未知存储口径')
  const rows = Object.keys(names).map(key => {
    const { components, header, files } = records[key]
    const values = Object.values(components)
    if (![...values, header, files].every(n => Number.isSafeInteger(n) && n > 0))
      throw new RangeError('请核对分片大小')
    const total = values.reduce((a, b) => a + b, 0)
    const table = components.ngram ?? 0
    const plain = part === 'ngram' ? 0 : total - table
    const lookup = part === 'rest' ? 0 : table
    return { key, label: names[key], plain, lookup, total, header, files,
      bytes: plain + lookup, value: ((plain + lookup) / units[unit]).toFixed(3) }
  })
  const limit = Math.max(...rows.map(row => row.total))
  const [base, current, quantized] = rows
  const gap = current.bytes - base.bytes
  const share = 100 * current.lookup / (current.total - base.total)
  return { rows, limit, gap, difference: (gap / units[unit]).toFixed(3),
    share: share.toFixed(1), saving: ((current.bytes - quantized.bytes) / units[unit]).toFixed(3) }
}
