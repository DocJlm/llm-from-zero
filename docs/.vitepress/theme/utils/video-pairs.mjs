// Join the recorded input positions to their observed prompt strings.
// Keep the original formatting, including ties between distinct groups.
export function pairFrames(frames, view) {
  const { indices, time_strings: tags } = view
  if (!indices.length || tags.length !== Math.ceil(indices.length / 2)) throw new RangeError('pair count')
  const positions = indices.map((id, at) => {
    if (!Number.isInteger(id) || !Number.isSafeInteger(frames[id]?.ms) || id < 0 ||
        (at && indices[at - 1] >= id)) throw new RangeError('source frame')
    return { slot: at, id, ms: frames[id].ms }
  })
  return tags.map((tag, i) => {
    const left = positions[i * 2]
    const right = positions[i * 2 + 1]
    if (!/^<\d+\.\d seconds>$/.test(tag)) throw new TypeError('time label')
    const members = [left, right ?? left]
    const center = (left.ms + members[1].ms) / 2
    if (Math.abs(Number(tag.slice(1, -9)) * 1000 - center) > 50) throw new RangeError('time mismatch')
    return { tag, members, padded: !right, center, matches: tags.flatMap((s, j) => s === tag ? [j] : []) }
  })
}
