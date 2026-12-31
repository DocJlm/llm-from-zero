// Only the resources page imports this lookup. No selected file is sent to a server.
import { readFileSync, statSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { basename } from 'node:path/posix'
import { resolve } from 'node:path'
import { MAX_FILE_BYTES } from '../utils/lab-downloads.mjs'

const labList = 'docs/public/labs/archive-checksums.txt'
const revisionList = 'docs/public/notices/reader-versions.txt'
const noticeList = 'docs/public/notices/experiment-packages.txt'
const planFile = 'scripts/pages-downloads.json'
const noticeVersions = 'docs/.vitepress/notice-versions.json'
const updateFile = 'docs/.vitepress/application-versions.json'
const catalog = 'docs/.vitepress/theme/data/catalog.json'
const recordedPaths = 'docs/.vitepress/recorded-paths.json'
const tensorFiles = 'docs/.vitepress/tensor-files.json'
const read = name => readFileSync(resolve(name), 'utf8').replace(/^\uFEFF/, '').replaceAll('\r\n','\n')
const check = (ok, message) => { if (!ok) throw new Error('Download lookup: ' + message) }
const validHash = value => /^[0-9a-f]{64}$/.test(value)

function lessonLinks() {
  const links = new Map()
  const pages = JSON.parse(read(catalog))
  // Prefer a hands-on lab when both a course and a lab refer to the same file.
  const priority = kind => kind === 'lab' ? 0 : kind === 'navigation' ? 2 : 1
  pages.sort((a,b) => priority(a.kind) - priority(b.kind))
  for (const {slug, link, title} of pages) {
    const md = read('docs/zh-cn/' + slug + '.md')
    for (const [, path] of md.matchAll(/\]\(\/(labs\/[^)\s]+\.zip)\)/g)) {
      // The workbook spans part 15. Its wheel installation instructions are in lesson 1514.
      if (path==='labs/assistant-workbook/assistant-workbook.zip' && !slug.endsWith('/delivering-a-debuggable-assistant')) continue
      if (!links.has(path)) links.set(path, {link, title})
    }
  }
  return links
}

function load() {
  return buildDownloadIndex(path=>statSync(resolve('docs/public',path)).size)
}

// A separate size reader allows checks against a sparse index without changing the site build.
export function buildDownloadIndex(sizeOf) {
  const lessons = lessonLinks()
  const active = new Map()
  const owners = new Map()
  const verified = new Set()
  const packages = []
  function register(hash, label) {
    check(validHash(hash) && !verified.has(hash), 'invalid or duplicate digest for ' + label)
    verified.add(hash)
  }
  for (const line of read(labList).trimEnd().split('\n')) {
    const [hash,path] = line.split('  ')
    register(hash,path)
    check(path?.startsWith('labs/') && path.endsWith('.zip') && !active.has(path),path)
    check(sizeOf(path) <= MAX_FILE_BYTES, 'size limit: '+path)
    const lesson = lessons.get(path)
    check(lesson,'no lesson for '+path)
    const item = {name:basename(path),hash,lesson,inside:[],older:[]}
    active.set(path,item)
    packages.push(item)
  }

  const inventory = JSON.parse(read(tensorFiles))
  check(inventory.listSHA256 === createHash('sha256').update(read(labList)).digest('hex'),
        'rerun scripts/index-tensor-files.py --write')
  const positive = value => Number.isSafeInteger(value) && value > 0
  for (const [path, {hash, formats, distinct, nested}] of Object.entries(inventory.packages)) {
    const pkg = active.get(path)
    check(pkg && pkg.hash === hash, 'stale inventory for ' + path)
    let total = 0
    for (const [ext, n] of Object.entries(formats)) {
      check(['.pt','.qpack','.bin','.safetensors'].includes(ext) && positive(n), path)
      total += n
    }
    check(positive(distinct) && distinct <= total && (nested === 0 || positive(nested)) && nested <= total, path)
    pkg.inventory = {formats, total, distinct, nested}
  }

  const guidance = JSON.parse(read(recordedPaths))
  check(Array.isArray(guidance), 'expected an array of package examples')
  for (const {path,hash,member,field,message} of guidance) {
    const pkg = active.get(path)
    check(pkg && pkg.hash === hash && !pkg.recordedPath, 'stale or repeated example for ' + path)
    check(typeof member === 'string' && member.endsWith('.json') && !/[\\:]/.test(member) &&
      !member.split('/').some(segment => ['', '.', '..'].includes(segment)), 'invalid example path')
    check(typeof field === 'string' && /^[a-z_]+$/.test(field) &&
      typeof message === 'string' && message.trim(), 'invalid field or explanation')
    pkg.recordedPath = { member, field, message }
  }

  const [, ...entries] = read(noticeList).split('\n◆ ')
  for (const entry of entries) {
    const [name,hashLine,pathLine,...body] = entry.trimEnd().split('\n')
    const path = pathLine?.replace(/^  教材路径  /,'')
    const item = active.get(path)
    check(item && !item.notes && item.name===name && hashLine==='  ZIP SHA-256  '+item.hash,name)
    item.notes = []
    for (const line of body) {
      const member=line.match(/^  内嵌文件  (.+)$/)
      const digest=line.match(/^    成员 SHA-256  ([a-f0-9]{64})$/)
      if (member) {
        item.inside.push({path:member[1]})
      } else if (digest) {
        const file = item.inside.at(-1)
        check(file && !file.hash && !owners.has(digest[1]),name)
        register(digest[1],file.path)
        file.hash=digest[1]
        owners.set(file.hash,file)
      } else if (line.startsWith('    内部说明  ')) {
        item.inside.at(-1).notice=line.trim().slice('内部说明  '.length)
      } else if (line.startsWith('  补入浏览器代码许可前的 SHA-256  ')) {
        check(!item.beforeBrowser,name)
        item.beforeBrowser = line.slice('  补入浏览器代码许可前的 SHA-256  '.length)
        check(validHash(item.beforeBrowser),name)
      } else if (line.startsWith('  补入来源说明前的 SHA-256  ')) {
        check(!item.beforeNotice, name)
        item.beforeNotice = line.slice('  补入来源说明前的 SHA-256  '.length)
        check(validHash(item.beforeNotice),name)
      } else {
        item.notes.push(line.trim())
      }
    }
    check(item.notes.length && item.inside.every(f=>f.hash), 'missing metadata for '+name)
  }
  check(packages.every(p=>p.notes),'regenerate experiment-packages.txt')

  const supplements = JSON.parse(read(noticeVersions))
  check(packages.filter(p=>p.beforeNotice).length===supplements.length,'notice revisions')
  const applications = JSON.parse(read(updateFile))
  check(packages.filter(p=>p.beforeBrowser).length===applications.filter(r=>r.browserMember).length,
    'browser notice revisions')
  for (const {path,previous,current,bytes,retired=[],member,browserMember} of [
    ...applications, JSON.parse(read('docs/.vitepress/voice-version.json')), ...supplements
  ]) {
    const item = active.get(path)
    check(item && item.hash===current && sizeOf(path)===bytes,path)
    if (browserMember || item.beforeBrowser) {
      check(browserMember && item.beforeBrowser===previous && item.notes.includes('另见  '+browserMember),
        'browser notice mismatch for '+path)
      item.browserMember=browserMember
    }
    if (member || item.beforeNotice) {
      check(item.beforeNotice===previous && item.notes.includes('另见  '+member),'notice mismatch for '+path)
    }
    register(previous,path)
    item.older.push({name:item.name,hash:previous})
    for (const hash of retired) {
      register(hash,path)
      item.older.push({name:item.name,hash})
    }
  }

  const [, ...revisions] = read(revisionList).trimEnd().split(/\n\n(?=labs\/)/)
  check(revisions.length,'no revision records')
  for (const block of revisions) {
    const [path,newLine,oldLine] = block.split('\n')
    const item = active.get(path)
    const historical = item?.older[0]?.hash ?? item?.hash
    check(item && !item.original && newLine==='  路径修订版  '+historical,path)
    item.original=oldLine.replace(/^  原包 +/,'')
    register(item.original,path)
  }

  // A file retired as an independent download can still be bundled inside a newer ZIP.
  const archived = JSON.parse(read('docs/.vitepress/archived-notices.json'))
  for (const [field,name] of [['book','BOOK-LICENSE.txt'],['notice','THIRD_PARTY_NOTICES.txt']]) {
    const bytes=readFileSync(resolve('docs/public/notices', name))
    check(createHash('sha256').update(bytes).digest('hex')===archived[field], 'historical notice: '+name)
  }
  const companions=new Map(archived.archives.map(row=>[row.sha256,row]))
  check(companions.size===archived.archives.length && companions.size===9,'historical notice count')
  const family = path => path.replace(/-v\d+\.zip$/, '')
  for (const {path,sha256:hash,bytes,previousSha256} of JSON.parse(read(planFile)).history) {
    const matches = [...active.keys()].filter(p=>family(p)===family(path))
    check(matches.length===1 && bytes<=MAX_FILE_BYTES,path)
    const item = active.get(matches[0])
    const name=basename(path)
    const nested=owners.get(hash)
    const record=companions.get(hash)
    if (record) {
      check(record.path===path && /^(?:[a-z0-9-]+\/)?(?:BOOK-LICENSE\.md|LICENSE(?:\.md)?)$/.test(record.member),
        'historical licence location: '+path)
      const owner=nested ? packages.find(p=>p.inside.includes(nested)) : item
      check(owner,'historical notice owner '+path)
      owner.archivedNotices ??= {}
      owner.archivedNotices[hash]=record.member
      companions.delete(hash)
    }
    if (nested) {
      check(basename(nested.path)===name && !nested.retired,name)
      nested.retired=item.name
    } else {
      register(hash,path)
      item.older.push({name,hash})
    }
    // Preserve recognition of an older copy without offering its original bytes.
    // Only the exact digest inside a current package can count as a member.
    if (previousSha256 !== undefined) {
      check(typeof previousSha256 === 'string',path)
      register(previousSha256,path)
      item.older.push({name,hash:previousSha256})
    }
  }
  check(!companions.size,'unmatched historical notice')
  return packages
}

export default {
  watch: ['./catalog.json','../../recorded-paths.json','../../tensor-files.json',
          '../../../zh-cn/**/*.md','../../../public/labs/archive-checksums.txt',
          '../../../public/notices/reader-versions.txt','../../../public/notices/experiment-packages.txt',
          '../../archived-notices.json','../../../public/notices/BOOK-LICENSE.txt',
          '../../../public/notices/THIRD_PARTY_NOTICES.txt','../../application-versions.json','../../voice-version.json','../../notice-versions.json',
          '../../../../scripts/pages-downloads.json'],
  load
}
