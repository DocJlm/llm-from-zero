// URL resolution and synthetic log rows only. No requests, listeners or process control.
const page = new URL('http://localhost:5173/chapter/index.html')
const inputs = ['/api/users','http://localhost:3000/api/users','/about','https://localhost:5173/about','http://127.0.0.1:5173/about']
const cases = inputs.map(input => {
  const endpoint = new URL(input,page)
  return { input, resolved:endpoint.href, sameOrigin:endpoint.origin===page.origin }
})
if (cases[0].resolved !== 'http://localhost:5173/api/users' || cases.map(c=>+c.sameOrigin).join('') !== '10100') throw Error('origin')
const example = [
  {local:'127.0.0.1:3000',remote:'0.0.0.0:0',state:'LISTENING',pid:101},
  {local:'127.0.0.1:30001',remote:'0.0.0.0:0',state:'LISTENING',pid:102},
  {local:'127.0.0.1:51999',remote:'127.0.0.1:3000',state:'ESTABLISHED',pid:103}
]
const substring = example.filter(r => JSON.stringify(r).includes(':3000')).map(r=>r.pid)
const exactLocal = example.filter(r => r.state==='LISTENING' && r.local.endsWith(':3000')).map(r=>r.pid)
if (substring.length!==3 || exactLocal.length!==1) throw Error('ambiguous substring')
console.log(JSON.stringify({runtime:process.version,base:page.href,cases,syntheticRows:example,substring,exactLocal,network:false},null,2))
