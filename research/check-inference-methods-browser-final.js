(() => {
  const displays=[...document.querySelectorAll('.vp-doc .katex-display')];
  const target=displays.find(e=>{
    const text=e.querySelector('annotation')?.textContent || '';
    return text.includes('\\min_') && text.includes('\\mathcal G');
  });
  if(!target) return {url:location.href,targetFound:false,renderedMath:document.querySelectorAll('.vp-doc .katex').length};
  target.scrollIntoView({block:'center'});
  return {url:location.href,viewport:[innerWidth,innerHeight],pageWidth:document.documentElement.scrollWidth,
    renderedMath:document.querySelectorAll('.vp-doc .katex').length,displayMath:displays.length,
    targetFound:true,formula:target.querySelector('annotation').textContent,
    width:target.clientWidth,content:target.scrollWidth,height:target.getBoundingClientRect().height,
    followingText:target.nextElementSibling?.textContent || target.parentElement.nextElementSibling?.textContent,
    mathErrors:[...document.querySelectorAll('.katex-error')].map(e=>e.textContent),
    scope:'Only changed grid-constrained GPTQ objective and adjacent definition; earlier full UI acceptance retained'};
})()
