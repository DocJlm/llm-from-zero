// One fixed 24 fps layout, measured in frames. No media or network calls.
export function framePlan(request) {
  if (!Number.isInteger(request) || request < 1 || request > 400) throw new RangeError('request')
  const n = Math.ceil((request - 5) / 17)
  const aligned = 17 * n + 5
  const first = Math.max(1, aligned - 16)
  const reason = aligned < 120 ? 'short' : aligned > 360 ? 'long' : null
  const plan = {
    request, first, aligned, reason, added: aligned-request, seconds: aligned/24,
    rawAllowed: request >= 120 && request <= 360,
    assembly: null
  }
  if (reason === null) {
    const clips = Math.ceil(aligned/17)
    const latent = clips*5 - 3
    plan.assembly = {
      clips, internal: clips*17, pad: clips*17-aligned, latent,
      decodeCalls: (latent-2)/5, restored: (latent-2)/5*17+5
    }
  }
  return plan
}
