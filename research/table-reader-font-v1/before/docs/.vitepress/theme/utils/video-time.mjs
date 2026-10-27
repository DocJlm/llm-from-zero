// Exact author arithmetic for teaching. No video decoder, model or network calls.
const ZERO = { n: 0n, d: 1n }, ONE = { n: 1n, d: 1n }
function gcd(a, b) { a = a < 0n ? -a : a; b = b < 0n ? -b : b; while (b) [a, b] = [b, a % b]; return a }
function rational(n, d = 1n) {
  if (!d) throw new RangeError('zero denominator')
  if (d < 0n) { n = -n; d = -d }
  const g = gcd(n, d)
  return { n: n / g, d: d / g }
}
function q(value) {
  if (typeof value === 'bigint') return rational(value)
  if (typeof value === 'number') {
    if (!Number.isFinite(value) || (Number.isInteger(value) && !Number.isSafeInteger(value))) throw new TypeError('unsafe numeric input')
    value = String(value)
  }
  if (typeof value !== 'string' || value.length > 100) throw new TypeError('expected a rational string or safe number')
  if (/^-?\d+(?:\/\d+)?$/.test(value)) { const [n, d = '1'] = value.split('/'); return rational(BigInt(n), BigInt(d)) }
  if (/^-?\d+\.\d{1,12}$/.test(value)) {
    const negative = value.startsWith('-'), [whole, part] = value.replace(/^-/, '').split('.')
    return rational(BigInt(whole + part) * (negative ? -1n : 1n), 10n ** BigInt(part.length))
  }
  throw new TypeError('invalid rational input')
}
const add = (a, b) => rational(a.n * b.d + b.n * a.d, a.d * b.d)
const sub = (a, b) => rational(a.n * b.d - b.n * a.d, a.d * b.d)
const mul = (a, b) => rational(a.n * b.n, a.d * b.d)
const div = (a, b) => rational(a.n * b.d, a.d * b.n)
const cmp = (a, b) => a.n * b.d < b.n * a.d ? -1 : a.n * b.d > b.n * a.d ? 1 : 0
const abs = a => rational(a.n < 0n ? -a.n : a.n, a.d)
const max = (a, b) => cmp(a, b) >= 0 ? a : b
const min = (a, b) => cmp(a, b) <= 0 ? a : b
const str = a => a.d === 1n ? String(a.n) : `${a.n}/${a.d}`
const sum = list => list.reduce(add, ZERO)
function integer(value, lower, upper, name) {
  if (!Number.isSafeInteger(value) || value < lower || value > upper) throw new RangeError(name)
}
function tick(value) {
  if (typeof value !== 'string' || !/^-?\d{1,20}$/.test(value)) throw new TypeError('ticks must be decimal integer strings')
  const n = BigInt(value)
  if (n < -(2n ** 63n) || n > 2n ** 63n - 1n) throw new RangeError('signed64 tick')
  return n
}

export function fractionNumber(value) { const a = q(value); return Number(a.n) / Number(a.d) }
export function fractionString(value) { return str(q(value)) }

export function normalizeTimeline(source) {
  if (!source || !Array.isArray(source.frames) || !Array.isArray(source.time_base) || source.time_base.length !== 2) throw new TypeError('source shape')
  source.time_base.forEach(x => integer(x, 1, 1000000000, 'time_base'))
  if (source.frames.length > 256) throw new RangeError('teaching frame limit')
  const base = rational(BigInt(source.time_base[0]), BigInt(source.time_base[1]))
  const origin = tick(source.origin_tick), endTick = tick(source.end_tick)
  if (endTick <= origin) throw new RangeError('source interval')
  const ids = new Set()
  const frames = source.frames.map((f, i) => {
    if (typeof f.frame_id !== 'string' || !f.frame_id || ids.has(f.frame_id)) throw new TypeError('frame ID')
    if (typeof f.content_id !== 'string') throw new TypeError('content ID')
    ids.add(f.frame_id)
    const pts = tick(f.pts_tick), next = i + 1 < source.frames.length ? tick(source.frames[i + 1].pts_tick) : endTick
    if (pts < origin || pts >= endTick || next <= pts) throw new RangeError('PTS order or range')
    let duration = null
    if (f.duration_tick !== null) {
      const d = tick(f.duration_tick)
      if (d <= 0n || pts + d > next) throw new RangeError('duration overlaps or leaves source')
      duration = mul(rational(d), base)
    }
    return { id: f.frame_id, content: f.content_id, pts_tick: f.pts_tick,
      time: str(mul(rational(pts - origin), base)), duration: duration === null ? null : str(duration),
      state: f.state ? { ...f.state } : null }
  })
  return { source_id: source.source_id, origin_tick: source.origin_tick, time_base: [...source.time_base],
    end: str(mul(rational(endTick - origin), base)), frames }
}

export function sampleTimeline(source, { count = 4, queries = null, policy = 'nearest_pts', maxError = null } = {}) {
  if (!['nearest_pts', 'causal_previous', 'hold_interval'].includes(policy)) throw new RangeError('sampling policy')
  const line = normalizeTimeline(source), end = q(line.end)
  const tolerance = maxError === null ? null : q(maxError)
  if (tolerance && cmp(tolerance, ZERO) < 0) throw new RangeError('negative tolerance')
  let requests
  if (queries === null) {
    integer(count, 1, 64, 'slot count')
    requests = Array.from({ length: count }, (_, i) => mul(end, rational(BigInt(2 * i + 1), BigInt(2 * count))))
  } else {
    if (!Array.isArray(queries) || queries.length > 64) throw new RangeError('request list')
    requests = queries.map(q)
  }
  const records = requests.map(request => {
    const row = { query: str(request), status: 'selected', frame_id: null, signed_error: null, abs_error: null, future: null, candidate: null }
    if (cmp(request, ZERO) < 0 || cmp(request, end) >= 0) return { ...row, status: 'out_of_segment' }
    if (!line.frames.length) return { ...row, status: 'no_frame' }
    let chosen = null
    if (policy === 'hold_interval') {
      chosen = line.frames.find(f => f.duration !== null && cmp(q(f.time), request) <= 0 && cmp(request, add(q(f.time), q(f.duration))) < 0)
      if (!chosen) {
        const unknown = line.frames.some((f, i) => f.duration === null && cmp(q(f.time), request) <= 0 && cmp(request, q(line.frames[i + 1]?.time ?? line.end)) < 0)
        return { ...row, status: unknown ? 'unknown_duration' : 'uncovered' }
      }
    } else if (policy === 'causal_previous') {
      chosen = line.frames.filter(f => cmp(q(f.time), request) <= 0).at(-1)
      if (!chosen) return { ...row, status: 'no_past_frame' }
    } else {
      for (const frame of line.frames) if (!chosen || cmp(abs(sub(q(frame.time), request)), abs(sub(q(chosen.time), request))) < 0) chosen = frame
    }
    const error = sub(q(chosen.time), request)
    row.candidate = { frame_id: chosen.id, time: chosen.time, signed_error: str(error), abs_error: str(abs(error)), future: cmp(error, ZERO) > 0 }
    if (policy !== 'hold_interval' && tolerance !== null && cmp(abs(error), tolerance) > 0) return { ...row, status: 'too_far' }
    return { ...row, frame_id: chosen.id, signed_error: str(error), abs_error: str(abs(error)), future: cmp(error, ZERO) > 0 }
  })
  const selected = records.filter(r => r.status === 'selected').map(r => line.frames.find(f => f.id === r.frame_id))
  return { policy, max_error: tolerance === null ? null : str(tolerance), source: line,
    queries: records.map(r => r.query), frames: records.map(r => r.frame_id), statuses: records.map(r => r.status),
    signed_errors: records.map(r => r.signed_error), abs_errors: records.map(r => r.abs_error), future: records.map(r => r.future), records,
    query_count: records.length, successes: selected.length, success_fraction: records.length ? str(rational(BigInt(selected.length), BigInt(records.length))) : null,
    unique_frames: new Set(selected.map(f => f.id)).size, unique_contents: new Set(selected.map(f => f.content)).size,
    lamp_evidence: selected.some(f => f.state?.lamp_on) ? 'observed' : 'unobserved' }
}

export function alignClocks({ videoStartMs = 1000, audioStartMs = 950, frame = 3, fps = 25,
  sample = 8160, sampleRate = 48000, originMs = 1000, policy = 'shared' } = {}) {
  for (const [name, value] of Object.entries({ videoStartMs, audioStartMs, originMs })) integer(value, -100000, 100000, name)
  integer(frame, 0, 100000, 'frame'); integer(sample, 0, 100000000, 'sample')
  integer(fps, 1, 10000, 'fps'); integer(sampleRate, 1, 1000000, 'sampleRate')
  if (!['shared', 'independent'].includes(policy)) throw new RangeError('clock policy')
  const vs = rational(BigInt(videoStartMs), 1000n), as = rational(BigInt(audioStartMs), 1000n), origin = rational(BigInt(originMs), 1000n)
  const video = add(vs, rational(BigInt(frame), BigInt(fps))), audio = add(as, rational(BigInt(sample), BigInt(sampleRate)))
  const v = sub(video, policy === 'shared' ? origin : vs), a = sub(audio, policy === 'shared' ? origin : as)
  return { policy, video_media: str(video), audio_media: str(audio), original_difference: str(sub(audio, video)),
    video_reference: str(policy === 'shared' ? origin : vs), audio_reference: str(policy === 'shared' ? origin : as),
    video: str(v), audio: str(a), difference: str(sub(a, v)), introduced_shift: str(sub(sub(a, v), sub(audio, video))) }
}

export function videoLayout({ frames = 4, height = 64, width = 96, kind = 'qwen', maskPercent = 75 } = {}) {
  integer(frames, 2, 16, 'frames'); integer(height, 32, 128, 'height'); integer(width, 32, 128, 'width')
  integer(maskPercent, 0, 100, 'mask percent')
  if (!['timesformer', 'videomae', 'qwen'].includes(kind) || height % 32 || width % 32 || frames % 2) throw new RangeError('layout geometry')
  const h = height / 16, w = width / 16, spatial = h * w, temporal = kind === 'timesformer' ? 1 : 2, groups = frames / temporal
  const packing = []
  if (kind === 'timesformer') {
    for (let n = 0; n < spatial; n++) for (let t = 0; t < frames; t++) packing.push({ t, h: Math.floor(n / w), w: n % w, group: n })
  } else if (kind === 'videomae') {
    for (let t = 0; t < groups; t++) for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) packing.push({ t, h: y, w: x, group: t })
  } else {
    for (let t = 0; t < groups; t++) for (let gy = 0; gy < h / 2; gy++) for (let gx = 0; gx < w / 2; gx++)
      for (let dy = 0; dy < 2; dy++) for (let dx = 0; dx < 2; dx++) packing.push({ t, h: gy * 2 + dy, w: gx * 2 + dx, group: t * spatial / 4 + gy * w / 2 + gx })
  }
  const maskedSpatial = Math.floor(spatial * maskPercent / 100)
  return { kind, frames, grid: [groups, h, w], temporal_patch: temporal, spatial_patches: spatial, raw_tokens: groups * spatial,
    scalars_per_patch: 3 * temporal * 16 * 16, language_visual_tokens: kind === 'qwen' ? groups * spatial / 4 : null,
    masked_tokens: kind === 'videomae' ? groups * maskedSpatial : 0,
    visible_tokens: kind === 'videomae' ? groups * (spatial - maskedSpatial) : groups * spatial,
    mask_spatial: kind === 'videomae' ? Array.from({ length: spatial }, (_, i) => i < maskedSpatial) : null,
    packing, includes_CLS: kind === 'timesformer', scope: 'authored_layout_only_not_model_forward' }
}

export function videoBudget({ frames = 2048, height = 448, width = 448, textTokens = 2048, outputTokens = 512, batch = 1,
  layers = 28, kvHeads = 8, headDim = 128, bytesPerScalar = 2, context = 262144 } = {}) {
  for (const [name, value, hi] of [['frames',frames,100000],['height',height,4096],['width',width,4096],['layers',layers,256],
    ['kvHeads',kvHeads,256],['headDim',headDim,2048],['batch',batch,64],['bytesPerScalar',bytesPerScalar,8],['context',context,2000000]]) integer(value,1,hi,name)
  integer(textTokens,0,2000000,'text tokens'); integer(outputTokens,0,100000,'output tokens')
  if (height % 32 || width % 32) throw new RangeError('budget spatial dimensions must divide merge grid')
  const groups = Math.ceil(frames / 2), visual = groups * (height / 32) * (width / 32), total = visual + textTokens + outputTokens
  const perToken = 2n * BigInt(layers) * BigInt(kvHeads) * BigInt(headDim) * BigInt(bytesPerScalar)
  const kv = perToken * BigInt(total) * BigInt(batch)
  return { frames, padded_frames: groups * 2, time_groups: groups, visual_tokens: visual, text_tokens: textTokens,
    output_reserve: outputTokens, planned_sequence: total, context_budget: context, fits_budget: total <= context,
    remaining: context - total, batch, KV_bytes_per_token_per_request: String(perToken), KV_bytes: String(kv),
    KV_GiB: str(rational(kv, 2n ** 30n)), scope: 'conditional_full_KV_arithmetic_not_measured_memory' }
}

export function intervalMetric(gold, prediction, duration = 30) {
  if (!Array.isArray(gold) || gold.length !== 2 || !Array.isArray(prediction) || prediction.length !== 2) throw new TypeError('interval shape')
  const g = gold.map(q), limit = q(duration)
  if (cmp(g[0], ZERO) < 0 || cmp(g[1], g[0]) <= 0 || cmp(g[1], limit) > 0) throw new RangeError('invalid gold interval')
  let p
  try { p = prediction.map(q) } catch { return { status: 'invalid_interval', reason: 'non_numeric', iou: null } }
  if (cmp(p[0], ZERO) < 0 || cmp(p[1], p[0]) <= 0 || cmp(p[1], limit) > 0) return { status: 'invalid_interval', reason: 'order_or_extent', iou: null }
  const intersection = max(ZERO, sub(min(g[1], p[1]), max(g[0], p[0])))
  const union = sub(add(sub(g[1], g[0]), sub(p[1], p[0])), intersection)
  return { status: 'valid', gold: g.map(str), prediction: p.map(str), intersection: str(intersection), union: str(union),
    iou: str(div(intersection, union)), start_error: str(sub(p[0], g[0])), end_error: str(sub(p[1], g[1])) }
}

export function recallAtK(queries, k = 1, threshold = '1/2', strict = false, duration = 30) {
  integer(k, 1, 100, 'K'); const t = q(threshold)
  if (cmp(t, ZERO) < 0 || cmp(t, ONE) > 0 || !Array.isArray(queries)) throw new RangeError('recall input')
  const rows = queries.map(row => {
    const metrics = row.predictions.slice(0, k).map(p => intervalMetric(row.gt, p, duration))
    return { id: row.id, ious: metrics.map(m => m.iou), hit: metrics.some(m => m.iou !== null && (strict ? cmp(q(m.iou), t) > 0 : cmp(q(m.iou), t) >= 0)) }
  })
  const correct = rows.filter(r => r.hit).length
  return { k, threshold: str(t), comparison: strict ? '>' : '>=', queries: rows, correct, total: rows.length,
    recall: rows.length ? str(rational(BigInt(correct), BigInt(rows.length))) : null }
}

export function nmsCounterexample(example, threshold = '2/5', coupled = true) {
  const t = q(threshold), nt = coupled ? sub(t, q('1/20')) : q('7/20')
  if (cmp(nt, ZERO) < 0 || cmp(t, ONE) > 0) throw new RangeError('NMS threshold')
  if (example.predictions.length !== example.scores.length) throw new RangeError('NMS scores')
  const order = example.scores.map((score, i) => { if (!Number.isFinite(score)) throw new TypeError('score'); return i })
    .sort((a, b) => example.scores[b] - example.scores[a] || a - b)
  const keep = [], suppressed = []
  for (const i of order) {
    const conflict = keep.find(j => cmp(q(intervalMetric(example.predictions[j], example.predictions[i]).iou), nt) > 0)
    if (conflict === undefined) keep.push(i); else suppressed.push({ index: i, by: conflict })
  }
  const chosen = keep.slice(0, example.k)
  return { threshold: str(t), nms_threshold: str(nt), coupled, keep, suppressed, selected: chosen,
    hit: chosen.some(i => cmp(q(intervalMetric(example.gt, example.predictions[i]).iou), t) >= 0) }
}

export function denominatorScores(total, parsed, correct) {
  integer(total,0,1000000,'total'); integer(parsed,0,total,'parsed'); integer(correct,0,parsed,'correct')
  const ratio = (a,b) => b ? str(rational(BigInt(a),BigInt(b))) : null
  return { total, parsed, correct, unparseable_or_missing: total-parsed, full_accuracy: ratio(correct,total),
    parse_coverage: ratio(parsed,total), conditional_accuracy: ratio(correct,parsed) }
}
export function strictChoice(text, choices = 'ABCD') {
  if (typeof text !== 'string' || !/^[A-Z]+$/.test(choices) || new Set(choices).size !== choices.length) throw new TypeError('choice input')
  const value = text.trim()
  return value.length === 1 && choices.includes(value) ? value : null
}

export function accumulatedGradient(ranks, learningRate = '1/10', weight = '0') {
  if (!Array.isArray(ranks) || !ranks.length || ranks.length > 8 || !ranks[0].length || ranks[0].length > 16 || ranks.some(r => !Array.isArray(r) || r.length !== ranks[0].length)) throw new RangeError('rank/microbatch shape')
  const lr = q(learningRate), w = q(weight)
  if (cmp(lr,ZERO) < 0) throw new RangeError('learning rate')
  const rows = ranks.map((rank, index) => {
    const micros = rank.map(item => { integer(item.count,0,10000,'valid count'); const mean = q(item.meanGradient)
      return { count:item.count, mean_gradient:str(mean), gradient_sum:str(mul(mean,q(item.count))) } })
    const n = micros.reduce((a,b)=>a+b.count,0), s = sum(micros.map(m=>q(m.gradient_sum)))
    return { rank:index,micros,count:n,gradient_sum:str(s),local_mean:n?str(div(s,q(n))):null }
  })
  const n=rows.reduce((a,b)=>a+b.count,0), s=sum(rows.map(r=>q(r.gradient_sum))), R=ranks.length, A=ranks[0].length
  const mean=n?div(s,q(n)):null, scaled=rows.map(r=>n?str(div(mul(q(R),q(r.gradient_sum)),q(n))):null)
  const nonempty=rows.filter(r=>r.local_mean!==null), microMeans=rows.flatMap(r=>r.micros).filter(m=>m.count>0).map(m=>q(m.mean_gradient))
  return { ranks:rows,world_size:R,accumulation:A,valid_count:n,gradient_sum:str(s),global_mean:mean===null?null:str(mean),
    rank_scaled_sums:scaled,mean_of_nonempty_ranks:nonempty.length?str(div(sum(nonempty.map(r=>q(r.local_mean))),q(nonempty.length))):null,
    mean_of_nonempty_micros:microMeans.length?str(div(sum(microMeans),q(microMeans.length))):null,
    extra_division:mean===null?null:str(div(mean,q(A))),weight_before:str(w),learning_rate:str(lr),
    weight_after:mean===null?null:str(sub(w,mul(lr,mean))),action:n?'update':'skip_empty_window',scope:'given_gradient_arithmetic_not_training_or_DDP_execution' }
}

export function recordJson(kind, input, result, sources = []) {
  return JSON.stringify({ scope:'author_interaction_not_model_measurement', kind, input, result, sources }, (_,v)=>typeof v==='bigint'?String(v):v, 2)
}
