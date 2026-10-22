async page => {
 const title='带读GLM-4.5：分数、梯度和工具轨迹怎样接起来',favorite=page.getByRole('main').getByRole('link',{name:title,exact:true})
 if(await favorite.count()!==1)throw new Error('favorite missing')
 const href=await favorite.getAttribute('href');if(!href.endsWith('/papers/glm45'))throw new Error('favorite target')
 await page.evaluate(()=>scrollTo(0,0));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const screenshot='output/playwright/glm45-formal/reading-library.png';await page.screenshot({path:screenshot})
 const audit=page.__glm45Audit;if(!audit)throw new Error('audit missing')
 return {raw_gate_passed:audit.errors.length===0&&audit.console.length===0&&audit.responses.every(r=>r.status<400)&&audit.failedRequests.length===0,
  favorite_href:href,screenshots:[screenshot],audit,scope:'raw request gate; a download navigation abort, if present, needs separate actual download evidence'}
}
