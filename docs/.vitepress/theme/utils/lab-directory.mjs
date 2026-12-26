// The catalog's sort order is separate from the experiment's source directory number.
export function labEntries(catalog, companions) {
  const lessons = new Map()
  const pages = []
  const numbers = new Set()
  for (const row of catalog) {
    if (row.kind === 'course') lessons.set(row.order, row)
    if (row.kind !== 'lab') continue
    const number = Number(row.codeLink?.match(/\/labs\/(\d+)-/)?.[1])
    if (!number || numbers.has(number)) throw new Error('Invalid lab number for ' + row.id)
    numbers.add(number)
    pages.push({ ...row, lab: number })
  }
  for (const { lab, lesson, fragment, title } of companions) {
    const course = lessons.get(lesson)
    if (!course || numbers.has(lab) || !Number.isInteger(lab) || lab < 1 ||
        !title || !fragment || /[\s/#?]/.test(fragment)) {
      throw new Error('Invalid course entry for Lab ' + lab)
    }
    numbers.add(lab)
    pages.push({
      id: 'companion-' + lab, lab, lesson, title,
      part: '随课实验 · ' + course.part,
      description: '第 ' + lesson + ' 课 · ' + course.title,
      link: course.link + '#' + fragment
    })
  }
  return pages
}

export function findLabs(pages, scope, query) {
  const words = query.normalize('NFKC').trim().toLowerCase()
    .replace(/^(?:lab|实验)\s*(?=\d)/, '')
    .split(/\s+/).filter(Boolean)
  const number = /^\d{1,3}$/.test(words[0]) ? Number(words.shift()) : null
  return pages.filter(page => {
    if (number !== null && page.lab !== number) return false
    if (scope === 'course' && !page.lesson || scope === 'standalone' && page.lesson) return false
    const text = [page.title, page.part, page.description, page.family, page.hardware]
      .filter(Boolean).join(' ').normalize('NFKC').toLowerCase()
    return words.every(word => text.includes(word))
  })
}
