async page => {
 page.__ocrAudit={started:new Date().toISOString(),errors:[],console:[],failedRequests:[]};
 page.on('pageerror',e=>page.__ocrAudit.errors.push(String(e)));
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__ocrAudit.console.push({type:m.type(),text:m.text()})});
 page.on('requestfailed',r=>page.__ocrAudit.failedRequests.push({url:r.url(),failure:r.failure()}));
 await page.locator('[data-ocr-faithful]').waitFor();
 return await page.evaluate(async () => {
 const reference=await (await fetch('/llm-from-zero/labs/150-faithful-cells/interactive-reference.json')).json()
 const frame=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
 const assert=(value,message)=>{if(!value)throw new Error(message)}
 const set=(root,key,value)=>{const el=root.querySelector('[data-control="'+key+'"]');assert(el,'control '+key);el.value=String(value);el.dispatchEvent(new Event('change',{bubbles:true}))}
 const value=(root,key)=>root.querySelector('[data-value="'+key+'"]').textContent.trim()
 const card=document.querySelector('[data-ocr-faithful]'),draft=document.querySelector('[data-ocr-draft]');assert(card&&draft,'Both widgets required on Lab page')
 let current=null;const cards=[],rounds=[]
 try{
  for(const row of reference.card_cases){
   current={type:'card',controls:row.controls}
   if(card.querySelector('[data-control="index"]').disabled){set(card,'mutation','normal');await frame()}
   set(card,'index',row.controls.index);set(card,'mutation',row.controls.mutation);set(card,'response',row.controls.response);await frame()
   const e=row.expected
   assert(value(card,'response')===(e.raw||'（空输出）'),'response')
   assert(value(card,'presence')===(e.visible?e.present+' / '+e.visible:'不适用：无可见文字'),'presence')
   assert(value(card,'cells')===e.correct+' / 6 格','cell total')
   assert(value(card,'characters')===(e.characterScore*100).toFixed(2)+'%','characters')
   assert(card.querySelector('[data-value="format"] b').textContent===(e.format?'符合六格协议':'不符合六格协议'),'format')
   const cells=[...card.querySelectorAll('[data-cell] [data-value="cell-match"]')].map(el=>el.textContent)
   assert(JSON.stringify(cells)===JSON.stringify(e.rows.map(r=>r.correct?'对':'错')),'cell rows')
   const pixels=[...card.querySelectorAll('svg rect[fill="#111"]')].map(el=>[Number(el.getAttribute('x')),Number(el.getAttribute('y'))])
   const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(pixels))),hash=[...new Uint8Array(digest)].map(n=>n.toString(16).padStart(2,'0')).join('')
   assert(pixels.length===row.pixelCount&&hash===row.pixelSHA256,'rendered glyph positions')
   cards.push({controls:row.controls,correct:e.correct,present:e.present,pixels:pixels.length,pixelSHA256:hash})
  }
  card.querySelector('.branch-actions button').click();await frame()
  assert(card.querySelector('[data-control="mutation"]').value==='letter'&&card.querySelector('[data-control="index"]').value==='0'&&card.querySelector('[data-control="response"]').value==='original','card reset')
  for(const row of reference.draft_cases){
   current={type:'draft',controls:row.controls};set(draft,'scenario',row.controls.scenario);set(draft,'pause',row.controls.pause);await frame()
   const e=row.expected,observed=[]
   for(const stage of row.controls.pause===0?[0]:[0,1,2]){
    draft.querySelector('[data-stage="'+stage+'"]').click();await frame()
    assert(draft.querySelector('[data-stage="'+stage+'"]').getAttribute('aria-pressed')==='true','stage selection')
    const slots=[...draft.querySelectorAll('[data-value="slot"]')].map(el=>el.textContent)
    assert(JSON.stringify(slots)===JSON.stringify(stage===0?['A','□','□','□']:e.block),'slot contents')
    assert(value(draft,'verified')===String(stage>0?e.verified:0),'verified')
    assert(value(draft,'kv')===String(stage===2?e.kvAdded:0),'KV')
    assert(value(draft,'discarded')===String(stage===2?e.discarded:0),'discarded')
    assert(value(draft,'committed')===(stage===2&&e.committed.length?e.committed.join(' · '):'尚无'),'committed')
    assert(value(draft,'pending')===(stage===2?(e.pending??'无，已结束'):'A'),'pending')
    if(stage===1){
     const labels=[...draft.querySelectorAll('.ocr-slots li>span')].map(el=>el.textContent)
     let active=true
     for(let i=1;i<4;i++){
      if(!active)assert(labels[i]==='后续不再采用','unused suffix must not look adopted')
      else if(e.block[i]!==e.target[i]){assert(labels[i]==='目标选 '+e.target[i]+'，不接受','mismatch text');active=false}
      else {assert(labels[i]==='目标也选 '+e.target[i],'match text');if(e.block[i]==='EOS')active=false}
     }
    }
    observed.push({stage,status:value(draft,'status'),verified:value(draft,'verified'),kv:value(draft,'kv'),pending:value(draft,'pending')})
   }
   if(row.controls.pause===0)assert(draft.querySelector('[data-stage="1"]').disabled&&draft.querySelector('[data-stage="2"]').disabled,'zero pause blocks verification')
   rounds.push({controls:row.controls,stages:observed})
  }
  draft.querySelector('.branch-actions button:last-child').click();await frame()
  assert(draft.querySelector('[data-control="scenario"]').value==='first'&&draft.querySelector('[data-control="pause"]').value==='99'&&value(draft,'pending')==='A','draft reset')
  const hash=async rows=>[...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(rows))))].map(n=>n.toString(16).padStart(2,'0')).join(''); return {passed:true,card_cases:cards.length,draft_cases:rounds.length,draft_stage_states:rounds.reduce((n,r)=>n+r.stages.length,0),cardDOMSHA256:await hash(cards),draftDOMSHA256:await hash(rounds),firstCard:cards[0],lastCard:cards.at(-1),roundExamples:rounds.filter(r=>(r.controls.scenario==='all'&&r.controls.pause===1)||(r.controls.scenario==='confirmed'&&r.controls.pause===2)||(r.controls.scenario==='unconfirmed'&&r.controls.pause===99)),resets_checked:true,scope:'Actual rendered DOM and SVG pixels against independent Python fixture; all cases asserted, condensed result with observed hashes; no model inference'}
 }catch(error){return {passed:false,current,message:String(error),cards_completed:cards.length,draft_completed:rounds.length}}
}
);
}