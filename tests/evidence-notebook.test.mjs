import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import crypto from 'node:crypto'
import {geometryExample,sampleExample,citationExample,initialNoteState,noteAction,noteProjection,receiptExample,denominatorExample} from '../docs/.vitepress/theme/utils/evidence-notebook.mjs'

const saved=JSON.parse(fs.readFileSync('docs/.vitepress/theme/data/evidence-notebook-examples.json','utf8'))
test('recorded Python locator sources retain exact identities and limited scope',()=>{
  for(const source of saved.sources){const b=fs.readFileSync(source.path);assert.equal(b.length,source.bytes);assert.equal(crypto.createHash('sha256').update(b).digest('hex'),source.sha256)}
  assert.match(saved.scope,/No media bytes, model/)
})
for(const row of saved.geometry)test('geometry agrees with Python Fraction oracle '+JSON.stringify(row.input),()=>{
  const result=geometryExample(row.input)
  if(row.error){assert.equal(result.ok,false);assert.equal(result.error,row.error);return}
  assert.equal(result.ok,true);assert.deepEqual(result.source_fractions,row.result.source_box_fraction);assert.deepEqual(result.pixel_cover,row.result.source_pixel_cover);assert.deepEqual(result.view_fractions,row.result.view_box_fraction)
})
for(const row of saved.clock)test('sample selection agrees with Python Fraction oracle '+JSON.stringify(row.input),()=>{
  const result=sampleExample(row.input)
  if(row.error){assert.equal(result.ok,false);assert.equal(result.error,row.error);return}
  assert.equal(result.ok,true);assert.deepEqual(result.view_frames,row.result.view_sample_frames);assert.deepEqual(result.source_frames,row.result.source_sample_frames);assert.deepEqual(result.source_seconds,row.result.source_sample_seconds_fraction)
})
test('image selector does not silently accept fractional pixel or permille inputs',()=>{
  assert.equal(geometryExample({left:'251.5'}).error,'integer_box_required');assert.equal(geometryExample({left:''}).ok,false)
})
test('sample grid uses two ceilings and strict decimal input, including end boundary',()=>{
  assert.deepEqual(sampleExample({start:'0.9999375',end:'1'}).source_frames,[23999,24000])
  assert.equal(sampleExample({start:'1e-4',end:'1'}).ok,false);assert.equal(sampleExample({start:'0',end:'1.00001'}).ok,false)
})
test('valid wrong-column citation remains unreviewed by checker; duplicate slots are one origin',()=>{
  const wrong=citationExample('wrong_column');assert.equal(wrong.mechanical,'passed');assert.equal(wrong.checker_semantic_status,'unreviewed');assert.equal(wrong.semantic,'unsupported')
  const repeated=citationExample('duplicate');assert.equal(repeated.slots.length,2);assert.equal(repeated.independent_sources,1)
  assert.equal(citationExample('missing_slot').mechanical,'unknown_or_dropped_slot');assert.equal(citationExample('no_context').semantic,'unknown')
})
test('review and source replacement do not rewrite an already saved note',()=>{
  let s=initialNoteState();s=noteAction(s,'save');const old=structuredClone(s.notes[0]);s=noteAction(s,'review');s=noteAction(s,'save')
  assert.deepEqual(s.notes[0],old);assert.equal(s.notes[1].review,'supported');s=noteAction(s,'replace');assert.equal(noteProjection(s).notes[0].visibility,'historical')
  s=noteAction(s,'save');assert.equal(s.notes.length,2);s=noteAction(s,'prepare');s=noteAction(s,'save');assert.equal(s.notes[2].source,'v2');assert.equal(s.notes[2].review,'unreviewed')
})
test('revoked projection removes content and restore preserves the original snapshot',()=>{
  let s=noteAction(initialNoteState(),'save');s=noteAction(s,'hide');const v=noteProjection(s);assert.equal(v.candidate,null);assert.deepEqual(v.notes,[{revision:1,visibility:'redacted'}])
  s=noteAction(s,'save');assert.equal(s.notes.length,1);s=noteAction(s,'restore');assert.equal(noteProjection(s).notes[0].review,'unreviewed')
})
test('same request after committed response loss returns receipt without writing twice',()=>{
  const r=receiptExample();assert.equal(r.visible_before,'未确认');assert.equal(r.database_notes_before,1);assert.equal(r.response.outcome,'original_receipt');assert.equal(r.database_notes_after,1)
  const rolledBack=receiptExample({phase:'before_commit'});assert.equal(rolledBack.database_notes_before,0);assert.equal(rolledBack.response.outcome,'committed');assert.equal(rolledBack.database_notes_after,1)
})
test('operation conflict, revision conflict and a new note identity are distinct',()=>{
  assert.equal(receiptExample({retry:'changed'}).response.outcome,'operation_conflict')
  assert.equal(receiptExample({retry:'new_operation'}).response.outcome,'note_revision_conflict')
  assert.equal(receiptExample({retry:'new_note'}).database_notes_after,2)
  const absent=receiptExample({phase:'before_commit',retry:'changed'});assert.equal(absent.response.outcome,'committed');assert.equal(absent.notes.Note01.annotation,'改过的注释')
})
test('all planned questions remain in coverage and empty denominators stay undefined',()=>{
  const r=denominatorExample();assert.equal(r.support_all.value,.5);assert.equal(r.support_given_answer.value,2/3);assert.deepEqual([r.missing,r.location_failed,r.support_unconfirmed],[3,1,2])
  const none=denominatorExample({total:12,answered:0,located:0,supported:0});assert.equal(none.support_all.value,0);assert.equal(none.support_given_answer.value,null)
  assert.equal(denominatorExample({total:0,answered:0,located:0,supported:0}).support_all.value,null)
  assert.equal(denominatorExample({answered:5}).ok,false);assert.equal(denominatorExample({total:''}).ok,false)
})
