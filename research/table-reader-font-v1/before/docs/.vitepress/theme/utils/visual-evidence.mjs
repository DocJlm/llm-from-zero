// Browser teaching calculations. CPU model/evaluation results are loaded separately.
export function parseFinite(raw, kind) {
  const text = raw.replace(/^[ \t\r\n\v\f]+|[ \t\r\n\v\f]+$/g, '').replace(/[A-Z]/g, c => c.toLowerCase())
  if (text === 'unknown') return text
  if (kind === 'boolean') return ['yes', 'no'].includes(text) ? text : null
  return /^(?:0|[1-9][0-9]{0,8})$/.test(text) ? Number(text) : null
}
export function ratio(numerator, denominator) {
  return { numerator, denominator, value: denominator ? numerator / denominator : null }
}
export function captionMetrics(rows) {
  const mentions = rows.reduce((n, r) => n + r.mentions.length, 0)
  const unsupported = rows.reduce((n, r) => n + r.unsupported.length, 0)
  return { mentions: ratio(unsupported, mentions), captions: ratio(rows.filter(r => r.unsupported.length).length, rows.length) }
}
export function constantBinary(positives, prediction, total = 8) {
  const TP = prediction === 'yes' ? positives : 0, FP = prediction === 'yes' ? total - positives : 0
  const TN = prediction === 'no' ? total - positives : 0, FN = prediction === 'no' ? positives : 0
  return { TP, FP, TN, FN, success: ratio(TP + TN, total), coverage: ratio(prediction === 'unknown' ? 0 : total, total),
    precision: ratio(TP, TP + FP), recall: ratio(TP, TP + FN), f1: ratio(2 * TP, 2 * TP + FP + FN) }
}
