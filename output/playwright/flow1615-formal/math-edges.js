async page => {
  const panel=page.locator('summary').filter({hasText:'展开完整解答'}).first().locator('..');
  if(!await panel.evaluate(e=>e.open))await panel.locator('summary').click();
  await page.setViewportSize({width:390,height:844});
  const rows=await panel.locator('.katex-display').evaluateAll(nodes=>nodes.map(e=>{
    const r=e.getBoundingClientRect(),k=e.querySelector('.katex'),kr=k.getBoundingClientRect(),html=e.querySelector('.katex-html'),hr=html.getBoundingClientRect();
    return {text:e.textContent.slice(0,140),outer:{x:r.x,width:r.width,scrollWidth:e.scrollWidth,scrollLeft:e.scrollLeft,overflow:getComputedStyle(e).overflowX},
      katex:{x:kr.x,width:kr.width,scrollWidth:k.scrollWidth,scrollLeft:k.scrollLeft,overflow:getComputedStyle(k).overflowX,textAlign:getComputedStyle(k).textAlign},
      html:{x:hr.x,width:hr.width},children:[...html.children].map(c=>({text:c.textContent,rect:{x:c.getBoundingClientRect().x,width:c.getBoundingClientRect().width}}))};
  }));
  return {passed:true,rows,diagnostics:page.formalFlowQA,scope:'inspect left and right formula geometry after screenshot raised a clipping question'};
}
