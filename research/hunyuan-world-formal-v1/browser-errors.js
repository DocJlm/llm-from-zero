async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)},url='http://127.0.0.1:4215/llm-from-zero/zh-cn/labs/doorway-world';
 const before=JSON.parse(JSON.stringify(page.__worldAudit)),indexPattern='**/labs/155-doorway-world/interactive/index.json';let injectedIndexFailures=0,injectedImageFailures=0;
 await page.route(indexPattern,async route=>{injectedIndexFailures++;await route.fulfill({status:503,contentType:'application/json',body:'{"test_fixture":"temporary unavailable"}'})});
 await page.goto(url);const hidden=page.locator('[data-hidden-branch]'),world=page.locator('[data-persistent-world]');
 await hidden.getByRole('alert').waitFor();await world.getByRole('alert').waitFor();assert(await hidden.locator('select').count()===0&&await world.locator('select').count()===0,'unavailable data not presented as valid');
 await page.unroute(indexPattern);await hidden.getByRole('button',{name:'重新载入观测',exact:true}).click();await world.getByRole('button',{name:'重新载入资产',exact:true}).click();
 await page.waitForFunction(()=>[...document.querySelectorAll('[data-hidden-branch],[data-persistent-world]')].every(e=>e.querySelector('select')&&[...e.querySelectorAll('img')].every(im=>im.complete&&im.naturalWidth===96&&!im.classList.contains('pending'))));
 const imagePattern='**/labs/155-doorway-world/interactive/images/truth0/C1.png';await page.route(imagePattern,async route=>{injectedImageFailures++;await route.abort('failed')});
 await hidden.locator('[data-control="hidden-camera"]').selectOption('C1');await hidden.getByRole('alert').filter({hasText:'图像未载入'}).waitFor();
 await page.unroute(imagePattern);await hidden.getByRole('button',{name:'重试当前图片',exact:true}).click();
 await page.waitForFunction(()=>[...document.querySelectorAll('[data-hidden-branch] img')].every(im=>im.complete&&im.naturalWidth===96&&!im.classList.contains('pending')));
 assert(await hidden.getByRole('alert').count()===0,'image error cleared on retry');assert(injectedIndexFailures>0&&injectedImageFailures>0,'fault injection reached resource');
 const after=JSON.parse(JSON.stringify(page.__worldAudit));assert(after.errors.length===before.errors.length,'no runtime JS exception during retry');
 await page.reload();await hidden.locator('[data-control="hidden-camera"]').waitFor();await world.locator('[data-control="world-variant"]').waitFor();
 return {passed:true,source_index_failure_and_retry:true,image_failure_and_retry:true,injectedIndexFailures,injectedImageFailures,before,after,scope:'intentional local503 and aborted image fixtures, all routes removed afterwards'};
}
