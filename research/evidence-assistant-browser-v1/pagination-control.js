async page => {
  // Deliberately authored response control: no real token or DB mutations.
  const requests=[],checks=[];
  const tasks=Array.from({length:123},(_,i)=>({task_id:'control-'+i,title:'分页控制任务 '+i}));
  await page.route('**/api/library?*',async route=>{
    const offset=Number(new URL(route.request().url()).searchParams.get('offset'));
    requests.push(offset);
    await route.fulfill({status:200,contentType:'application/json',body:JSON.stringify({state:{revision:0,allowed_assets:[],current_heads:{}},tasks:tasks.slice(offset,offset+50),bundles:[],attempts:[],notes:[],asrs:[],jobs:[],backends:{},more:{tasks:offset+50<tasks.length},allow_review:true,allow_note_write:true})});
  });
  const count=()=>page.locator('.item-list li').count();
  const check=(id,passed)=>{checks.push({id,passed});if(!passed)throw new Error(JSON.stringify({checks,requests}));};
  await page.getByRole('textbox',{name:'连接令牌',exact:true}).fill('authored-pagination-control-not-a-credential');
  await page.getByRole('button',{name:'连接工作库',exact:true}).click();
  await page.getByRole('button',{name:'分页控制任务 49',exact:true}).waitFor();
  check('first_page_50',await count()===50);
  await page.getByRole('button',{name:'加载更早记录',exact:true}).click();
  await page.getByRole('button',{name:'分页控制任务 99',exact:true}).waitFor();
  check('second_page_100',await count()===100);
  const start=requests.length;
  // Observe the actual four-second background poll, not a synthetic function call.
  while(!requests.slice(start).includes(0))await page.waitForTimeout(100);
  await page.getByRole('button',{name:'加载更早记录',exact:true}).click();
  await page.getByRole('button',{name:'分页控制任务 122',exact:true}).waitFor();
  check('third_page_after_background_refresh_123',await count()===123&&requests.includes(100));
  check('exhausted_has_no_more_button',await page.getByRole('button',{name:'加载更早记录',exact:true}).count()===0);
  await page.getByRole('button',{name:'刷新',exact:true}).click();
  check('refresh_keeps_loaded_rows_and_exhaustion',await count()===123&&await page.getByRole('button',{name:'加载更早记录',exact:true}).count()===0);
  await page.getByRole('button',{name:'断开',exact:true}).click();
  return {passed:true,kind:'authored HTTP-response pagination control',real_DB_writes:0,checks,requested_offsets:requests};
}
