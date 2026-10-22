async page => {
 const title='带读Bebop：把“多接受几个字”写成训练目标',favorite=page.getByRole('region',{name:'收藏的文章',exact:true}).getByRole('link',{name:title,exact:true})
 if(await favorite.count()!==1)throw new Error('favorite missing')
 const href=await favorite.getAttribute('href');if(!href.endsWith('/papers/bebop'))throw new Error('favorite target')
 await page.evaluate(()=>scrollTo(0,0));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const screenshot='output/playwright/glm-next-formal/final-v2/reading-library.png';await page.mouse.move(1,1);await page.screenshot({path:screenshot})
 const audit=page.__glmnextAudit;if(!audit)throw new Error('audit missing')
 return {raw_gate_passed:audit.errors.length===0&&audit.console.length===0&&audit.responses.every(r=>r.status<400)&&audit.failedRequests.length===0,
  favorite_href:href,screenshots:[screenshot],audit,scope:'raw request gate; a download navigation abort, if present, needs separate actual download evidence'}
}
