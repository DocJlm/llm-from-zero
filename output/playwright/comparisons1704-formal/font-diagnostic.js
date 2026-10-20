async page => {
  const observed=await page.evaluate(()=>({
    faces:[...document.fonts].filter(f=>/Inter/.test(f.family)).map(f=>({family:f.family,status:f.status,weight:f.weight,style:f.style})),
    fontReady:document.fonts.status,
    usedFamilies:['body','.vp-doc','.cc-lab','.cc-stream code'].map(s=>({selector:s,family:getComputedStyle(document.querySelector(s)).fontFamily})),
    preloads:[...document.querySelectorAll('link[rel="preload"][as="font"]')].map(e=>({href:e.href,as:e.as,crossOrigin:e.crossOrigin})),
    fontResources:performance.getEntriesByType('resource').filter(e=>e.name.includes('.woff')).map(e=>({url:e.name,type:e.initiatorType,duration:e.duration,bytes:e.transferSize}))
  }))
  return {passed:true,scope:'diagnostic only; inspect delayed unused-preload warning, no suppression or product changes',observed,diagnostics:page.researchQA}
}
