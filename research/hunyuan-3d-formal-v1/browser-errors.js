async page => {
 const test=await page.context().newPage(),base='http://127.0.0.1:4214/llm-from-zero/',assert=(v,m)=>{if(!v)throw Error(m)},rows=[];
 try{
  await test.route('**/labs/154-star-surface/interactive/index.json',r=>r.fulfill({status:503,body:'intentional read-error fixture'}));
  await test.goto(base+'zh-cn/labs/star-surface');const root=test.locator('[data-surface-evidence]');await root.getByRole('button',{name:'重新载入资料',exact:true}).waitFor();
  rows.push({case:'index failure',snapshot:await root.ariaSnapshot()});await test.unroute('**/labs/154-star-surface/interactive/index.json');await root.getByRole('button',{name:'重新载入资料',exact:true}).click();await root.locator('[data-control="asset-variant"]').waitFor();
  await test.route('**/interactive/images/copy_back/view-04-light-3.png',r=>r.fulfill({status:503,body:'intentional image-error fixture'}));await test.reload();await root.getByRole('button',{name:'重试当前图像',exact:true}).waitFor();
  rows.push({case:'image failure',snapshot:await root.ariaSnapshot()});await test.unroute('**/interactive/images/copy_back/view-04-light-3.png');await root.getByRole('button',{name:'重试当前图像',exact:true}).click();
  await test.waitForFunction(()=>{const x=[...document.querySelectorAll('[data-surface-evidence] .asset-pictures img')];return x.length===2&&x.every(i=>i.complete&&i.naturalWidth===64&&!i.classList.contains('pending'))});
  assert(await root.getByRole('button',{name:'重试当前图像',exact:true}).count()===0,'error cleared');
  return {passed:true,intentional_failed_resources:2,retries_recovered:true,isolated_test_tab_closed:true,rows};
 }finally{await test.close()}
}
