async page => {
 const rows=await page.evaluate(()=>[...document.querySelectorAll('.VPContent *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.right>innerWidth+1&&!e.closest('.VPSidebar')}).map(e=>({tag:e.tagName,cls:typeof e.className==='string'?e.className:'',text:e.textContent.slice(0,140),rect:{left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,width:e.getBoundingClientRect().width},overflow:getComputedStyle(e).overflowX})).slice(0,50));
 const over=page.locator('.vp-doc .katex').filter({hasText:'a_1'});await page.screenshot({path:'output/playwright/hunyuan-video-formal/overflow-before.png',fullPage:true});
 return {url:page.url(),rows};
}
