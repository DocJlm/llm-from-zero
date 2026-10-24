import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {latentGeometry,paperVisibility,publishedMask,publishedVisibility,labVisibility} from '../docs/.vitepress/theme/utils/image-generation.mjs'
const reference=JSON.parse(readFileSync(new URL('../research/hunyuan-image-formal-v1/interactive-reference.json',import.meta.url)))
function check(fn,cases){for(const c of cases){const actual=fn(c.input);for(const [key,value] of Object.entries(c.expected))assert.deepEqual(actual[key],value,`${JSON.stringify(c.input)} ${key}`)}}
test('latent grids conserve scalar and byte counts across 192 independent cases',()=>check(latentGeometry,reference.shape))
test('training illustration excludes earlier noisy generation groups',()=>check(paperVisibility,reference.paper))
test('published mask exactly matches accepted source fixture and 54 query phases',()=>{assert.deepEqual(publishedMask(),reference.published_matrix);check(publishedVisibility,reference.published)})
test('144 lab cases preserve padding counts and expose stale noisy conditions',()=>check(labVisibility,reference.lab))
test('invalid geometry and mask state are rejected',()=>{
 for(const args of [{route:'missing'},{height:513},{bytes:3},{width:NaN},{height:0}])assert.throws(()=>latentGeometry(args),RangeError)
 for(const args of [{query:27},{query:-1},{phase:'invalid'}])assert.throws(()=>publishedVisibility(args),RangeError)
 for(const args of [{textValid:8},{moment:3},{condition:'target'},{policy:'unknown'}])assert.throws(()=>labVisibility(args),RangeError)
 assert.throws(()=>paperVisibility(5),RangeError)
})
