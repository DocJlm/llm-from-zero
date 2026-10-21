async page => {
 const article=page.getByRole('main');const title='带读GLM-130B：一场大训练怎样跑到结束'
 const favorite=article.getByRole('link',{name:title,exact:true});if(await favorite.count()!==1)throw new Error('favorite missing from library')
 const href=await favorite.getAttribute('href');if(!href.endsWith('/papers/glm130b'))throw new Error('favorite target')
 await page.evaluate(()=>scrollTo(0,0));await page.waitForFunction(()=>document.getAnimations().every(a=>a.playState!=='running'));const screenshot='output/playwright/glm130b-formal/reading-library.png';await page.screenshot({path:screenshot})
 const a=page.__glmAudit;if(!a)throw new Error('missing audit')
 return {passed:a.errors.length===0&&a.responses.every(r=>r.status<400)&&a.failedRequests.length===0,favorite_href:href,screenshots:[screenshot],audit:a}
}
