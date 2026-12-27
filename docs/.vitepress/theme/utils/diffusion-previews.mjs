// Paths passed here must come from the matched digest, never from an uploaded file name.
export const galleryRoot = 'labs/conditional-ddim/'
export const chainRoot = 'labs/cifar-chains/'
export const examples = [
  { title: '最近模板改变', name: 'S-KL-101-n16-s1-r11-c0s1p0.png', tile: 2 },
  { title: '并列最近', name: 'Z-PIX-c0s1p1.png', tile: 3 },
  { title: '通过但画错', name: 'S-VQ-101-n64-s3-r11-c0s0p0.png', tile: 2 }
]

function required(ok, name) {
  if (!ok) throw Error('Unknown diffusion material: ' + name)
}

export function describeFrame(path, summary) {
  const name = path.split('/').at(-1)
  if (path.startsWith(chainRoot)) {
    const match = /^(ddpm1000|ddim100|ddim50)-([0-3])-(final|(?:state|clean)_(\d+))\.png$/.exec(name)
    required(match && path === chainRoot + name, path)
    const [, route, slot, field, time] = match
    required(field === 'final' || summary.chains[route].includes(Number(time)), path)
    const purpose = field === 'final' ? '最终输出'
      : '时间 ' + time + (field.startsWith('state') ? ' 的网络输入' : ' 的干净图预测')
    return { kind: 'chain', path, purpose, field, seed: 119000000 + Number(slot),
      member: 'C02-' + route + '/slot-0' + slot + '/states.npz', archives: [0] }
  }
  if (!path.startsWith(galleryRoot)) return null
  required(path === galleryRoot + name, path)
  if (name === 'slot-2054.png' || name === 'slot-2210.png') {
    const slot = Number(name.slice(5,9))
    return { kind: 'panel', path, slot, archives: [slot === 2054 ? 1 : 2] }
  }
  const target = name.endsWith('-target.png')
  const cid = target ? name.slice(0,-11) : name.slice(-10,-4)
  const i = summary.conditions.findIndex(c => c.id === cid)
  required(i !== -1, path)
  const condition = summary.conditions[i]
  if (target) return { kind:'target', path, condition, start:16*i, archives:[1] }
  const job = name.slice(0,-11)
  const record = Object.hasOwn(summary.jobs,job) && summary.jobs[job]
  required(record && job+'-'+cid+'.png' === name, path)
  const [route,steps,guidance,seed] = record.settings
  return { kind:'strip', path, condition, index:i, job, route, steps, guidance, seed,
    start:128*i, archives:record.archives, member:'sample-galleries/'+job+'.npz' }
}

export function compareTile(frame, tile, summary, scores) {
  required(frame.kind === 'strip' && Number.isInteger(tile) && tile >= 0 && tile < 4, tile)
  const pair = scores[frame.job][4*frame.index+tile]
  const options = pair.map(([first,distance,second,next,status]) => {
    const nearest = summary.conditions[Math.floor(first/16)]
    const name = id => summary.conditions[Math.floor(id/16)].label + ' · ' + String(id%16).padStart(2,'0')
    const verdict = status === 'tie' ? '并列，不接受' : status === 'out' ? '超出半径'
      : nearest.id === frame.condition.id ? '接受且符合请求' : '接受，条件不符'
    return {first, second, label:name(first), other:name(second), distance, next, verdict, status}
  })
  const changed = options[0].first !== options[1].first
  const tied = options.some(o => o.status === 'tie')
  return { slot:frame.start+tile, options, changed, tied }
}
