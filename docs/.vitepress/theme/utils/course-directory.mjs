// Keep the short names readable in the native select at mobile widths.
const parts = [
  '认识大模型', '电脑与 Python', '数学与机器学习', '神经网络与 PyTorch',
  '文字与语言建模', 'Transformer', '从零训练', '数据与预训练',
  '架构与规模', '微调与后训练', '强化学习与推理', '训练系统与资源',
  '推理与部署', '评测与可靠性', '学习助手', '多模态', '独立研究与项目'
]

export function courseSections(courses) {
  const found = new Map()
  for (const course of courses) {
    const part = Math.floor(course.order / 100)
    if (found.has(course.part)) continue
    const name = parts[part - 1] ?? course.part
    found.set(course.part, String(part).padStart(2, '0') + '　' + name)
  }
  return [...found].map(([part, label]) => ({ part, label }))
}

export function findCourses(courses, part, query) {
  const terms = query.normalize('NFKC').trim().toLowerCase()
    .replace(/第\s*(\d{3,4})\s*课/g, '$1')
    .split(/\s+/).filter(Boolean)
  // A lesson may mention a different lesson's number in its description.
  const codes = new Set(courses.map(course => String(course.order)))
  return courses.filter(course => {
    if (part && part !== course.part) return false
    const text = [course.title, course.description, course.part, course.family]
      .filter(Boolean).join(' ').normalize('NFKC').toLowerCase()
    return terms.every(term => codes.has(term) ? String(course.order) === term : text.includes(term))
  })
}
