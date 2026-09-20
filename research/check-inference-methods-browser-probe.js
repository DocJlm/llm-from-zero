(() => ({
  copies: [...document.querySelectorAll('.vp-doc button.copy')].map(e=>({title:e.title,cls:e.className})),
  headings: [...document.querySelectorAll('.vp-doc h2')].map((e,index)=>({index,text:e.textContent})),
  formulas: [...document.querySelectorAll('.vp-doc .katex-display')].map((e,index)=>({index,text:e.querySelector('annotation')?.textContent,width:e.scrollWidth,client:e.clientWidth}))
}))()
