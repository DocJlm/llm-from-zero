async page => {
 return await page.evaluate(()=>({url:location.href,scrollY,hash:location.hash,bookmark:localStorage.getItem('llm0-reading-bookmark:'+location.pathname),anchors:['spatial-camera','spatial-evaluation'].map(id=>({id,top:document.getElementById(id)?.getBoundingClientRect().top})),widgets:[...document.querySelectorAll('.seed-spatial-lab')].map(e=>({top:e.getBoundingClientRect().top,height:e.getBoundingClientRect().height})),active:document.activeElement?.outerHTML.slice(0,200)}));
}
