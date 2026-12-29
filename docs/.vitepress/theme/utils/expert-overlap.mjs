// The dimensions apply to a single routed expert in the preview checkpoints.
// The two example selections are invented. Neither is a routing trace.
export const formats = {
  Nano: { latent: 768, hidden: 4096, layers: 28 },
  Flash: { latent: 1536, hidden: 7168, layers: 36 }
}

export function overlap(model, repeated) {
  if (!Object.hasOwn(formats, model) || !Number.isInteger(repeated) || repeated < 0 || repeated > 10)
    throw new RangeError('Expected Nano or Flash and an overlap of 0 to 10 experts')
  const { latent, hidden, layers } = formats[model]
  const first = Array.from({ length: 10 }, (_, i) => i)
  const second = first.map(i => i + 10 - repeated)
  const unique = new Set([...first, ...second]).size
  const elements = 2 * latent * hidden
  const packed = elements / 2
  const scales = elements / 32
  return {
    first, second, unique, assignments: first.length + second.length,
    elements, packed, scales, bytes: unique * (packed + scales),
    bankBytes: 512 * layers * (packed + scales)
  }
}
