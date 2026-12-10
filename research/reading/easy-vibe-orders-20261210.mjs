// Run four fixed tutorial excerpts in separate, in-memory PostgreSQL schemas.
import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const read = path => JSON.parse(readFileSync(path,'utf8'))
const manifest = read('research/manifests/datawhalechina--easy-vibe.json')
const byPath = new Map(manifest.files.map(f=>[f.path,f]))
assert.equal(manifest.commit,'130e9b75b28b524e8cc74e615fd9733a4e2b330d')
const pkg = resolve('.references/pg-orders-20261210')
const name = '@electric-sql/pglite'
const lock = read(pkg+'/package-lock.json').packages['node_modules/'+name]
assert.equal(lock.version,'0.3.14')
assert.equal(lock.integrity,'sha512-3DB258dhqdsArOI1fIt7cb9RpUOgcDg5hXWVgVHAeqVQ/qxtFy605QKs4gx6mFq3jWsSPqDN8TgSEsqC3OfV9Q==')
const {PGlite} = await import(pathToFileURL(resolve(pkg,'node_modules',name,'dist/index.js')).href)
const db = new PGlite()
const locales = ['zh-cn','ar-sa','de-de','en','es-es','fr-fr','ja-jp','ko-kr','vi-vn','zh-tw']
const results = []
const count = async()=> (await db.query('SELECT count(*)::int AS n FROM orders')).rows[0].n
try {
  for (const [i,locale] of locales.entries()) {
    const path = 'docs/'+locale+'/stage-2/backend/database-supabase/index.md'
    const bytes = readFileSync(resolve('.references/datawhalechina/easy-vibe',path))
    assert.equal(createHash('sha256').update(bytes).digest('hex'),byPath.get(path).sha256)
    const lines = bytes.toString('utf8').split(/\r?\n/)
    function block(pattern) {
      const point = lines.findIndex(s=>pattern.test(s))
      assert.ok(point>=0)
      const open = lines.slice(0,point).lastIndexOf('```sql')
      const end = lines.indexOf('```',point+1)
      assert.ok(open>=0 && end>point)
      const sql = lines.slice(open+1,end).join('\n')
      return {sql, lines:[open+1,end+1],sha256:createHash('sha256').update(sql).digest('hex')}
    }
    const create = block(/^CREATE TABLE IF NOT EXISTS orders \(/i)
    const insert = block(/^INSERT INTO orders \(user_id, status, amount, details, placed_at, is_paid\) VALUES/i)
    const queries = block(/^SELECT id, user_id, amount FROM orders WHERE status = 'pending'/i)
    const append = block(/^INSERT INTO orders \(user_id, status, amount, details, is_paid\)\s*$/i)
    await db.exec('CREATE SCHEMA fixture'+i+'; SET search_path TO fixture'+i)
    await db.exec(create.sql)
    assert.equal(await count(),0)
    await db.exec(insert.sql)
    const seeded = await count()
    const queryResults = await db.exec(queries.sql)
    const counts = queryResults.map(r=>r.rows.length)
    const short = locale==='de-de'
    assert.deepEqual(counts,short?[2,1,1,2]:[11,3,5,11])
    assert.equal(seeded,counts[0])
    await db.exec(append.sql)
    const withExtra = await count()
    assert.equal(withExtra,seeded+1)
    const item = (await db.query("SELECT amount::text, ((details->'items'->0->>'qty')::numeric * (details->'items'->0->>'price')::numeric)::text AS line_total FROM orders WHERE user_id=2012")).rows
    assert.deepEqual(item,[{amount:'9.99',line_total:'100000'}])
    await db.exec(create.sql)
    assert.equal(await count(),withExtra)
    await db.exec(insert.sql)
    const afterReplay = await count()
    assert.equal(afterReplay,withExtra+seeded)
    results.push({locale,path,blob:byPath.get(path).blob_sha,excerpts:[create,insert,queries,append].map(({lines,sha256})=>({lines,sha256})),
      seeded,query_counts:counts,with_extra:withExtra,extra:item[0],after_repeat_seed:afterReplay})
  }
  const version=(await db.query("SELECT version() AS v")).rows[0].v
  console.log(JSON.stringify({commit:manifest.commit,package:name,version:lock.version,integrity:lock.integrity,postgres:version,results},null,2))
} finally {
  await db.close()
}
