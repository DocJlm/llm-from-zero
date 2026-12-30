// Author-side, read-only verification. This cannot produce files for a site build.
import { createHash } from 'node:crypto'
import { execFileSync, spawn } from 'node:child_process'
import { createReadStream } from 'node:fs'
import { lstat, readFile, readdir } from 'node:fs/promises'
import { join } from 'node:path'

function indexed(root, sums = false) {
  const entries = new Map()
  const list = execFileSync('git', ['ls-files', '-t', '--stage', '-z', '--', 'docs/public/labs'],
    { cwd: root, encoding: 'utf8', maxBuffer: 32 << 20 })
  for (const line of list.split('\0')) {
    if (sums ? !line.endsWith('/SHA256SUMS.txt') : !/\.zip$/i.test(line)) continue
    const match = /^([HS]) 100644 ([0-9a-f]{40}) 0\tdocs\/public\/(labs\/[^\t\n\r]+)$/.exec(line)
    if (!match || entries.has(match[3])) throw new Error('请检查 ZIP 的 Git 索引、冲突和文件类型')
    entries.set(match[3], { omitted: match[1] === 'S', oid: match[2] })
  }
  if (!entries.size && !sums) throw new Error('当前仓库没有登记实验 ZIP')
  return entries
}

async function onDisk(folder, index, prefix = 'labs') {
  for (const file of await readdir(folder, {withFileTypes:true})) {
    const path = prefix + '/' + file.name
    if (file.isSymbolicLink()) throw new Error('请核对实验目录中的链接 ' + path)
    if (file.isDirectory()) await onDisk(join(folder,file.name), index, path)
    else if (/\.zip$/i.test(path) && (!file.isFile() || !index.has(path)))
      throw new Error('存在未登记的 ZIP ' + path)
  }
}

async function measure(stream, object) {
  const hash = createHash('sha256')
  let bytes = 0
  for await (const chunk of stream) {
    hash.update(chunk)
    object?.update(chunk)
    bytes += chunk.length
  }
  return {sha256:hash.digest('hex'), bytes}
}

async function inspect(root, path, entry) {
  const file = join(root,'docs/public',path)
  const stat = await lstat(file).catch(error=>{
    if (error.code !== 'ENOENT') throw error
    return null
  })
  if (stat) {
    if (!stat.isFile()) throw new Error('不是普通文件 ' + path)
    const hash = createHash('sha1').update('blob '+stat.size+'\0')
    const data = await measure(createReadStream(file), hash)
    if (hash.digest('hex') !== entry.oid) throw new Error('ZIP 与 Git 索引不同 ' + path)
    return {...data, fromGit:false}
  }
  if (!entry.omitted) throw new Error('未标为按需省略的 ZIP 缺失 ' + path)
  const child = spawn('git',['--no-replace-objects','cat-file','blob',entry.oid],{
    cwd:root, stdio:['ignore','pipe','ignore'], windowsHide:true, env:{...process.env,GIT_NO_LAZY_FETCH:'1',GIT_ALLOW_PROTOCOL:'file'}
  })
  const ended = new Promise((resolve,reject)=>{
    child.once('error',reject)
    child.once('close',code=>code===0 ? resolve() : reject(new Error('无法读取本地 Git 对象 ' + path)))
  })
  const [data] = await Promise.all([measure(child.stdout), ended])
  return {...data, fromGit:true}
}

async function singleEntry(root, path, sums) {
  const entry = indexed(root,sums).get(path)
  if (!entry) throw new Error((sums?'没有登记此校验文件 ':'没有登记此 ZIP ') + path)
  let dir = root
  for (const part of ['docs','public',...path.split('/').slice(0,-1)]) {
    dir = join(dir,part)
    const info = await lstat(dir).catch(error=>{
      if (error.code !== 'ENOENT') throw error
      return null
    })
    if (!info) break
    if (!info.isDirectory()) throw new Error('实验目录必须是本地目录 ' + path)
  }
  return entry
}

export async function indexedDownload(root, path) {
  return inspect(root,path,await singleEntry(root,path,false))
}

// Keep the small adjacent checksum file in memory. Large ZIPs still use streaming.
export async function indexedSums(root, path) {
  const entry = await singleEntry(root,path,true)
  const file = join(root,'docs/public',path)
  const info = await lstat(file).catch(error=>{
    if (error.code !== 'ENOENT') throw error
    return null
  })
  if (info && !info.isFile()) throw new Error('不是普通文件 ' + path)
  if (!info && !entry.omitted) throw new Error('未标为按需省略的校验文件缺失 ' + path)
  const data = info ? await readFile(file) : execFileSync('git',
    ['--no-replace-objects','cat-file','blob',entry.oid],
    {cwd:root,windowsHide:true,env:{...process.env,GIT_NO_LAZY_FETCH:'1',GIT_ALLOW_PROTOCOL:'file'}})
  const oid = createHash('sha1').update('blob '+data.length+'\0').update(data).digest('hex')
  if (oid!==entry.oid) throw new Error('校验文件与 Git 索引不同 ' + path)
  return data
}

export async function verifySparseDownloads(root) {
  const {history,release} = JSON.parse(await readFile(join(root,'scripts/pages-downloads.json'),'utf8'))
  const retired = new Set(history.map(row=>row.path))
  const attachments = new Map(release.map(row=>[row.path,row]))
  const index = indexed(root)
  if (retired.size !== history.length || attachments.size !== release.length)
    throw new Error('下载计划存在重复路径')
  for (const path of attachments.keys()) {
    if (!index.has(path) || retired.has(path)) throw new Error('附件清单缺少现用 ZIP ' + path)
  }
  const dir = join(root,'docs/public/labs')
  if (!(await lstat(dir)).isDirectory()) throw new Error('实验目录必须是本地目录')
  await onDisk(dir, index)
  const lines=[]
  let fromGit=0, bytes=0
  for (const path of [...index.keys()].sort()) {
    if (retired.has(path)) continue
    const record = await inspect(root,path,index.get(path))
    const item = attachments.get(path)
    if (item && (item.bytes !== record.bytes || item.sha256 !== record.sha256))
      throw new Error('独立附件版本不符 ' + path)
    lines.push(record.sha256+'  '+path)
    if (record.fromGit) fromGit++
    bytes+=record.bytes
  }
  const saved = await readFile(join(dir,'archive-checksums.txt'),'utf8')
  if (!lines.length || saved !== lines.join('\n')+'\n') throw new Error('现用 ZIP 与校验总表不符，未写入文件')
  return {current:lines.length, fromGit, bytes, attachments:attachments.size}
}
