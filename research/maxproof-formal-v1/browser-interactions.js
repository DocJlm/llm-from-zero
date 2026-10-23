async () => {
 const response=await fetch('/llm-from-zero/labs/144-proof-population/interactive-reference-v1.json');if(!response.ok)throw Error('Reference HTTP');const raw=await response.text(),reference=JSON.parse(raw);const sha=[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))].map(x=>x.toString(16).padStart(2,'0')).join('')
 const wait=async()=>{await Promise.resolve();await Promise.resolve()}
 const set=(root,key,value)=>{const el=root.querySelector('[data-control="'+key+'"]');if(!el)throw Error('Missing '+key);if(el.type==='checkbox'){if(el.checked!==value)el.click()}else{el.value=String(value);el.dispatchEvent(new Event(el.tagName==='SELECT'?'change':'input',{bubbles:true}))}}
 const probabilityRoot=document.querySelector('[data-judge-agreement]'),selectionRoot=document.querySelector('[data-proof-selection]')
 if(!probabilityRoot||!selectionRoot)throw Error('Missing widgets')
 const ids=[...document.querySelectorAll('[data-judge-agreement] :is(input,select),[data-proof-selection] :is(input,select)')].map(el=>el.id)
 if(new Set(ids).size!==ids.length||ids.some(id=>!document.querySelector('label[for="'+id+'"]')))throw Error('Missing/duplicate control labels')
 const hiddenBefore=selectionRoot.querySelector('[data-value="validCount"]').textContent.trim();if(hiddenBefore!=='待揭示'||selectionRoot.querySelector('[data-truth]'))throw Error('Default reveal leaked')
 const probability=[]
 for(const row of reference.probability){
  for(const [key,value]of Object.entries(row.input))set(probabilityRoot,key,value)
  await wait()
  const actual={}
  for(const key of ['falseAccept','goodAccept','falseReject']){const el=probabilityRoot.querySelector('[data-value="'+key+'"]');actual[key]=Number(el.dataset.number);if(!Number.isFinite(actual[key])||Math.abs(actual[key]-row[key])>1e-10)throw Error('Probability DOM mismatch '+JSON.stringify(row.input)+key)}
  probability.push({input:row.input,actual})
 }
 set(selectionRoot,'reveal',true);await wait()
 const selection=[]
 for(const row of reference.selection){
  for(const [key,value]of Object.entries(row.input))set(selectionRoot,key,value)
  await wait()
  const get=key=>selectionRoot.querySelector('[data-value="'+key+'"]').textContent.trim()
  const actual={selected:get('selected'),validCount:Number(get('validCount')),selectedValid:get('selectedValid')==='是',distinctValidStructures:Number(get('distinct'))}
  for(const key of Object.keys(actual))if(actual[key]!==row[key])throw Error('Selection mismatch '+JSON.stringify(row.input)+key)
  const cards=[...selectionRoot.querySelectorAll('[data-candidate]')];if(cards.map(c=>c.dataset.candidate).join('')!==row.ids.join(''))throw Error('Pool mismatch')
  for(const card of cards){const id=card.dataset.candidate;const truth=card.querySelector('[data-truth]').dataset.truth==='true';const score=Number(card.querySelector('[data-score]').textContent);if(truth!==row.truth[id]||Math.abs(score-row.scores[id])>.00051)throw Error('Card mismatch '+id)}
  selection.push({input:row.input,actual})
 }
 for(const root of [probabilityRoot,selectionRoot]){const button=[...root.querySelectorAll('button')].find(x=>x.textContent.startsWith('恢复'));button.click()}
 await wait()
 if(probabilityRoot.querySelector('[data-control="k"]').value!=='4'||selectionRoot.querySelector('[data-control="reveal"]').checked||selectionRoot.querySelector('[data-value="selected"]').textContent!=='B')throw Error('Reset mismatch')
 const errors=[];window.addEventListener('error',e=>errors.push(String(e.message)));window.addEventListener('unhandledrejection',e=>errors.push(String(e.reason)));window.__maxproofErrors=errors
 return {passed:true,url:location.href,reference_sha256:sha,probability_states:probability.length,selection_states:selection.length,label_count:ids.length,hidden_truth_initially:true,resets:true,probability,selection}
}
