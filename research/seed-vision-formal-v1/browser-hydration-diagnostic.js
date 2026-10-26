async page => {
 const rows=[],events=[];let route='before';
 const listener=m=>{if(['error','warning'].includes(m.type()))events.push({route,url:page.url(),type:m.type(),text:m.text(),location:m.location()})};
 page.on('console',listener);
 try {
  for(const slug of ['models/seed-vision','papers/seed-vl','papers/bagel','labs/unified-multimodal','course/16-multimodal/video-time-evidence','course/16-multimodal/unified-multimodal','reading']){
   route=slug;const start=events.length;await page.goto('http://127.0.0.1:4225/llm-from-zero/zh-cn/'+slug);
   await page.waitForFunction(()=>!!document.querySelector('#app')?.__vue_app__);await page.waitForTimeout(800);
   rows.push({slug,events:events.slice(start)});
  }
 } finally {page.off('console',listener)}
 return {diagnostic:true,rows,events};
}
