// From inference-cpu-record/attempt. Times in seconds, in Q01 through Q06 order.
// The passed IDs use the original grades, not a new automatic score.
const rounds = [
  {
    seconds: 12.05387130001327, passed: ["Q05"],
    first: [0.4242304999497719,0.3507355999900028,0.5259455000050366,0.3791310000233352,0.5769272999605164,0.3839264999842271],
    elapsed: [2.009076499962248,1.7382160000270233,1.9856657000491396,1.1134009000379592,2.13799239997752,1.9144451000029221]
  },
  {
    seconds: 8.917103199986741, passed: ["Q02","Q05"],
    first: [0.09360429999651387,0.050343999988399446,0.057710800028871745,0.06013440003152937,0.051568099996075034,0.06824410002445802],
    elapsed: [3.3830721999984235,3.5190165999811143,1.5483964000013657,1.5504234000109136,3.2703004000359215,2.8420246000168845]
  },
  {
    seconds: 8.237317299994174, passed: ["Q05"],
    first: [0.07483549998141825,0.07884629996260628,0.07534139999188483,0.0823870999738574,0.06568150001112372,0.07823300000745803],
    elapsed: [2.3438348000054248,3.0050371999968775,1.695831699995324,1.279071800003294,3.485488600039389,3.1368019999936223]
  },
  {
    seconds: 9.922953300003428, passed: ["Q02","Q05"],
    first: [0.056197900034021586,0.05394040001556277,0.047640400007367134,0.04321269999491051,0.0433072000159882,0.04362979996949434],
    elapsed: [1.2541075000190176,1.3567713999655098,1.213601400027983,0.778936100017745,1.7717474999953993,2.419423899962567]
  }
]
export const groups = ['R01','R02','R03','R04','A 两轮','B 两轮']
const members = [[0],[1],[2],[3],[0,3],[1,2]]

export function benchmarkGroup(index, field) {
  if (!Number.isInteger(index) || !members[index] || !['first','elapsed'].includes(field)) {
    throw new RangeError('Unknown round or timing')
  }
  const rows = members[index].map(i => rounds[i])
  const seconds = rows.reduce((s,r) => s+r.seconds,0)
  const passed = rows.reduce((s,r) => s+r.passed.length,0)
  const times = rows.flatMap(r => r[field]).sort((a,b) => a-b)
  const n = times.length
  function quantile(p) {
    const h = (n-1)*p
    const j = Math.floor(h)
    return times[j]+(h-j)*(times[Math.ceil(h)]-times[j])
  }
  return {
    n, passed, seconds, rate: passed/seconds,
    p50: quantile(0.5), p95: quantile(0.95), position: 1+(n-1)*0.95,
    left: times[n-2], right: times[n-1]
  }
}
