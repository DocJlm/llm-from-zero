// Original finite teaching examples. No model inference or training.
export const layerMatrices = Object.freeze([[[1, 2], [0, 1]], [[1, 0], [1, 1]], [[2, 0], [0, 1]]].map(m => Object.freeze(m.map(Object.freeze))))
export const calibrationScores = Object.freeze([1.2, 2, 0.5])
const integer = (x, lo, hi, name) => { if (!Number.isInteger(x) || x < lo || x > hi) throw new RangeError(name) }
export function layerOrderState(x = 1, y = 2, keep = 2, inverse = false) {
  integer(x, -3, 3, 'x'); integer(y, -3, 3, 'y'); integer(keep, 1, 3, 'keep')
  if (typeof inverse !== 'boolean') throw new TypeError('inverse')
  const scores = calibrationScores.map(v => inverse ? 1 / v : v)
  const ranked = [0, 1, 2].sort((a, b) => scores[b] - scores[a] || a - b).slice(0, keep)
  const ordered = [...ranked].sort((a, b) => a - b)
  const trace = sequence => {
    let vector = [x, y]
    const steps = [{ layer: null, vector: [...vector] }]
    for (const layer of sequence) {
      vector = layerMatrices[layer].map(row => row.reduce((s, w, i) => s + w * vector[i], 0))
      steps.push({ layer, vector: [...vector] })
    }
    return { steps, output: vector }
  }
  const correct = trace(ordered), wrong = trace(ranked)
  return { scores, ranked, ordered, correct, wrong, sameOrder: ordered.every((v, i) => v === ranked[i]), sameOutput: correct.output.every((v, i) => v === wrong.output[i]) }
}
export function cascadeState(target = 'small', path = 'cascade', replaceTeacher = false) {
  if (!['medium', 'small'].includes(target) || !['cascade', 'direct'].includes(path) || typeof replaceTeacher !== 'boolean') throw new RangeError('cascade controls')
  const cascaded = target === 'small' && path === 'cascade'
  const source = cascaded ? 'medium-recovered' : 'teacher-fixed'
  const teacher = replaceTeacher && cascaded ? 'medium-recovered' : 'teacher-fixed'
  return { target, source, teacher, cascaded, fixedTeacher: teacher === 'teacher-fixed',
    teacherSteps: 5000, priorStudentSteps: cascaded ? 2000 : 0, currentStudentSteps: 2000,
    studentSteps: cascaded ? 4000 : 2000, teacherParameters: teacher === 'teacher-fixed' ? 449952 : 152256,
    targetParameters: target === 'medium' ? 152256 : 49488 }
}
