// Authored counterexamples only. No code from the upstream Markdown is evaluated.
import assert from 'node:assert/strict'
import {writeFileSync} from 'node:fs'
import {Script} from 'node:vm'
import {createRequire} from 'node:module'
import {parse,parseExpression} from '@babel/parser'

const require=createRequire(import.meta.url)
const src='const seats = 12 + 4 * 3;'
const tree=parse(src,{tokens:true})
const tokens=tree.tokens.filter(t=>t.end>t.start).map(t=>src.slice(t.start,t.end))
assert.deepEqual(tokens,['const','seats','=','12','+','4','*','3',';'])
const statement=tree.program.body[0]
const item=statement.declarations[0]
const types=[statement.type,item.type,item.id.type,item.init.type]
assert.deepEqual(types,['VariableDeclaration','VariableDeclarator','Identifier','BinaryExpression'])
const before=item.init, after=parseExpression('(12 + 4) * 3')
const ops=[before.operator,before.right.operator,after.operator,after.left.operator]
assert.deepEqual(ops,['+','*','*','+'])
const dynamic=[]
for(const [name,code] of [
  ['badSyntax','const seats = ;'],
  ['missingPropertySource','const a = undefined; a.seats'],
  ['missingName','totalSeats + 2'],
  ['extraParameter','function seats(a,b){return a+b} seats(12,4,3)'],
  ['mutatingLoop','const a=[0,1]; let n=0; for(let i=0;i<a.length;i++){n++; if(!i)a.push(2)} n'],
  ['movedRead','const a=[0,1]; let n=0; const size=a.length; for(let i=0;i<size;i++){n++; if(!i)a.push(2)} n'],
  ['unusedSideEffect','let n=0; const unused=++n; n'],
  ['removedSideEffect','let n=0; n']
]){
  let stage='compile'
  try {
    const compiled=new Script(code)
    stage='run'
    const value=compiled.runInNewContext({},{timeout:2000})
    dynamic.push({name,stage,value})
  } catch(e) {
    dynamic.push({name,stage,error:e.name})
  }
}
assert.deepEqual(dynamic.map(d=>[d.stage,d.error??d.value]),[
  ['compile','SyntaxError'],['run','TypeError'],['run','ReferenceError'],
  ['run',16],['run',3],['run',2],['run',1],['run',0]
])
const record={node:process.version,babel:require('@babel/parser/package.json').version,src,tokens,types,ops,dynamic,
  scope:'local examples only; no optimization tracing, throughput measurements, or upstream widget execution',
  references:['https://babeljs.io/docs/babel-parser','https://nodejs.org/api/vm.html#class-vmscript']}
writeFileSync(new URL('easy-vibe-compiler-probes-20261209.json',import.meta.url),JSON.stringify(record,null,2)+'\n')
console.log({types,ops,dynamic})
