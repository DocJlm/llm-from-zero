import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import reader from '../docs/.vitepress/theme/data/reader-catalog.data.js'
import { courseSections, findCourses } from '../docs/.vitepress/theme/utils/course-directory.mjs'

const file = 'docs/.vitepress/theme/data/catalog.json'
const all = JSON.parse(await readFile(file, 'utf8'))
const byId = new Map(all.map(row => [row.id, row]))
const pages = await reader.load([file])
const courses = pages.filter(row => row.kind === 'course')

test('The compact catalog carries lesson numbers for courses only', () => {
  assert.equal(courses.length, 180)
  assert.equal(new Set(courses.map(row => row.order)).size, courses.length)
  assert.ok(pages.filter(p => p.kind !== 'course').every(p => !('order' in p)))
  const sections = courseSections(courses)
  assert.equal(sections.length, 17)
  const flattened = []
  for (const [i, { part, label }] of sections.entries()) {
    assert.equal(label.slice(0, 2), String(i + 1).padStart(2, '0'))
    const selection = findCourses(courses, part, '')
    assert.ok(selection.length)
    selection.forEach((row, j) => assert.equal(row.order, (i + 1) * 100 + j + 1))
    flattened.push(...selection)
  }
  assert.deepEqual(flattened, courses)
})

test('All course codes resolve on their own and within their section', () => {
  for (const course of courses) {
    assert.deepEqual(findCourses(courses, '', String(course.order)), [course])
    assert.deepEqual(findCourses(courses, course.part, '第 ' + course.order + ' 课'), [course])
  }
})

test('Combine code, title and description without leaking results across sections', () => {
  const chosen = courses.find(row => row.order === 1511)
  assert.deepEqual(findCourses(courses, '', '　１５１１  停得下来 工具观察 '), [chosen])
  assert.deepEqual(findCourses(courses, '', '第1511课'), [chosen])
  assert.deepEqual(findCourses(courses, '', '308').map(p => p.order), [308])
  assert.deepEqual(findCourses(courses, '', '308 403'), [])
  assert.deepEqual(findCourses(courses, courses[0].part, '1511'), [])
  assert.deepEqual(findCourses(courses, '', ' Notebook  脚本 '), [courses.find(row => row.order === 210)])
  assert.deepEqual(findCourses(courses, '', '   '), courses)
})

test('No lesson depends on a later lesson, even via a lab or another detour', () => {
  const seen = new Set()
  function check(id, limit, path) {
    assert.ok(!path.includes(id), path.join(' / '))
    if (seen.has(id)) return
    const row = byId.get(id)
    assert.ok(row, id)
    if (row.kind === 'course') assert.ok(row.order < limit, id + ' before ' + limit)
    assert.ok(row.prerequisites.length || row.order === 101, id)
    for (const entry of row.prerequisites) check(entry.id, limit, [...path, id])
    seen.add(id)
  }
  for (const row of courses) {
    seen.clear()
    for (const entry of byId.get(row.id).prerequisites) check(entry.id, row.order, [row.id])
  }
})
