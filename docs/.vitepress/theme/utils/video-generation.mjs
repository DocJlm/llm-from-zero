// Original finite teaching calculations; no trained model, GPU or media evaluation.
const finite = (x, lo, hi) => { if (typeof x !== 'number' || !Number.isFinite(x) || x < lo || x > hi) throw new RangeError('outside finite teaching range'); return x }
const integer = (x, lo, hi) => { finite(x, lo, hi); if (!Number.isInteger(x)) throw new RangeError('integer required'); return x }
const choice = (x, values) => { if (!values.includes(x)) throw new RangeError('unsupported teaching choice'); return x }
const sum = xs => xs.reduce((a, b) => a + b, 0)

export function jointExample({ p = .5, policy = 'independent', selected = 0 } = {}) {
  finite(p, 0, 1); choice(policy, ['independent', 'shared']); integer(selected, 0, 15)
  const rows = Array.from({ length: 16 }, (_, mask) => {
    const offsets = Array.from({ length: 4 }, (_, j) => (mask >> (3-j)) & 1 ? 1 : -1)
    const plus = offsets.filter(x => x === 1).length
    const weight = policy === 'shared' ? mask === 0 ? 1-p : mask === 15 ? p : 0 : p ** plus * (1-p) ** (4-plus)
    const positions = offsets.map((x, j) => x+j)
    return { mask, offsets, positions, weight, valid: offsets.every(x => x === offsets[0]), selected: mask === selected }
  })
  const marginals = Array.from({ length: 4 }, (_, j) => ({ frame: j, low: j-1, high: j+1,
    low_probability: sum(rows.filter(r => r.offsets[j] === -1).map(r => r.weight)),
    high_probability: sum(rows.filter(r => r.offsets[j] === 1).map(r => r.weight)) }))
  return { rows, marginals, total_probability: sum(rows.map(r => r.weight)),
    valid_probability: sum(rows.filter(r => r.valid).map(r => r.weight)),
    positive_weight_trajectories: rows.filter(r => r.weight > 0).length, displayed: rows[selected],
    criterion: 'all three position increments equal one; this is a defined toy task' }
}

export function clocksExample({ level = 0, fps = 4, correlation = 0 } = {}) {
  choice(level, [0, 1]); choice(fps, [4, 8]); finite(correlation, 0, 1)
  const clean = [1,2,3,4], epsilon = [1,-1,1,-1], [alpha, sigma] = [[.8,.6],[.6,.8]][level]
  return { clean, epsilon, alpha, sigma, level, fps,
    state: clean.map((v, j) => alpha*v + sigma*epsilon[j]), media_seconds: clean.map((_, j) => j/fps),
    observation_span_seconds: 3/fps, constant_fps_duration_seconds: 4/fps,
    covariance: Array.from({ length: 4 }, (_, i) => Array.from({ length: 4 }, (_, j) => i===j ? 1 : correlation)),
    expected_squared_norm: 4, adjacent_difference_variance: 2*(1-correlation),
    covariance_scope: 'separate unit-variance noise family; not an estimate from the displayed fixed epsilon sample' }
}

export function attentionExample({ frames = 4, spatial = 6, videoSlots = 3, images = 2 } = {}) {
  integer(frames,2,16);integer(spatial,2,64);integer(videoSlots,1,6);integer(images,0,3)
  const full = (frames*spatial)**2, factorized = frames*spatial**2 + spatial*frames**2
  const values = [...Array.from({ length: videoSlots }, (_, j) => j+1), ...Array.from({ length: images }, (_, j) => 10*(j+1))]
  const mask = values.map((_, i) => values.map((_, j) => (i < videoSlots && j < videoSlots) || i===j ? 1 : 0))
  const mixed = mask.map(row => sum(row.map((m, j) => m*values[j]))/sum(row))
  return { frames, spatial, batch:2, heads:3, bytes_per_score:4, full_slots:full, factorized_slots_sum:factorized,
    full_score_bytes:full*24, factorized_score_bytes_sum:factorized*24,
    doubled_full_slots:(2*frames*spatial)**2,
    doubled_factorized_slots_sum:2*frames*spatial**2 + spatial*(2*frames)**2,
    full_growth:4, factorized_growth:(2*frames*spatial**2 + spatial*(2*frames)**2)/factorized,
    mask, values, mixed, unmasked_mean:sum(values)/values.length, allowed:videoSlots**2+images,
    measured_memory:false, factorized_arrays_simultaneously_live_claimed:false }
}

export function latentExample({ latentFrames = 13, imageCondition = false, cfg = true, resetEachChunk = false } = {}) {
  choice(latentFrames,[9,11,13])
  if ([imageCondition,cfg,resetEachChunk].some(x => typeof x !== 'boolean')) throw new TypeError('boolean required')
  const chunks = [{ start:0, end:3, count:3, output:9 }]
  for (let start=3;start<latentFrames;start+=2) chunks.push({ start,end:start+2,count:2,output:resetEachChunk?5:8 })
  const visual = latentFrames*30*45
  return { latentFrames, sample_btchw:[1,latentFrames,16,60,90], vae_bcthw:[1,16,latentFrames,60,90],
    patch_weight:[3072,imageCondition?32:16,2,2], input_channels:imageCondition?32:16,
    visual_tokens:visual, text_tokens:226, joint_tokens:visual+226, network_batch:cfg?2:1,
    chunks, output_frames:sum(chunks.map(c => c.output)), expected_frames:4*(latentFrames-1)+1,
    single_latent_bf16_bytes:latentFrames*16*60*90*2,
    intentional_first_chunk_rule_error:resetEachChunk, model_executed:false }
}

export function conditionalExample({ rho = .6, alpha = .8, known = 1, weight = 1, detach = false } = {}) {
  finite(rho,-.9,.9);finite(alpha,.1,.95);finite(known,-2,2);finite(weight,0,3)
  if (typeof detach !== 'boolean') throw new TypeError('boolean required')
  const sigma2 = 1-alpha**2, off = alpha**2*rho, determinant = 1-off**2
  const kaa = alpha*(1-rho*off)/determinant, kab = alpha*(rho-off)/determinant
  const paa = 1-alpha*(kaa+rho*kab)
  const exact = rho*sigma2/(alpha**2*(1-rho**2)+sigma2)*known
  const score = sigma2/alpha*kab/paa*known
  const approximate = detach?0:weight*alpha*kab*known
  return { rho,alpha,sigma:Math.sqrt(sigma2),known,weight,detach,z:[0,0],unconditional_mean:0,
    kaa,kab,posterior_variance_a:paa,exact_conditional_mean:exact,score_identity_mean:score,
    reconstruction_mean:approximate,absolute_error:Math.abs(exact-approximate),
    scope:'one noise level, analytic Gaussian means; no reverse sampling or autograd execution' }
}

export function denominatorExample({ aggregation = 'pairs', eligible = 2, red = 1, returned = 80, success = 60 } = {}) {
  choice(aggregation,['pairs','videos']);integer(eligible,0,8);integer(red,0,eligible);integer(returned,0,96);integer(success,0,returned)
  const clips = [{ name:'A',frames:2,score:1 },{ name:'B',frames:4,score:1/6 }]
  const weights = clips.map(c => aggregation === 'pairs' ? c.frames-1 : 1)
  return { clips,weights,aggregation,subject_score:sum(clips.map((c,i) => c.score*weights[i]))/sum(weights),
    color_eligible:eligible,color_red:red,color_total:8,color_conditional:eligible?red/eligible:null,
    color_coverage:eligible/8,color_all_frame_success:red/8,
    requested:96,returned,success,failed_or_missing:96-returned,
    planned_success:success/96,returned_success:returned?success/returned:null,
    scope:'given artificial scores and counts; no detector, benchmark or distributed execution' }
}

export function teachingRecord(mode, input, result, sources) {
  return JSON.stringify({ schema:'lab112-video-teaching-v1',mode,input,result,sources,
    scope:'deterministic teaching calculation; no model training, generated video or measured resource result' },null,2)
}
