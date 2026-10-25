async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},rows=[];
 await page.goto('http://127.0.0.1:4214/llm-from-zero/zh-cn/papers/hunyuan3d25');
 const root=page.locator('[data-shared-material]');await root.waitFor();const snapshot=await root.ariaSnapshot();
 const range=root.locator('[data-control="material-weight"]');
 for(const mode of ['separate','copied','constant']){
  await root.locator('[data-control="material-mode"]').selectOption(mode);
  for(const w of [0,25,50,75,100]){
   await range.press(w>50?'End':'Home');for(let i=0;i<(w>50?100-w:w);i++)await range.press(w>50?'ArrowLeft':'ArrowRight');
   assert(Number(await range.inputValue())===w,'keyboard range');const a=.8*w/100+.2*(1-w/100),b=.1*w/100+.9*(1-w/100),expected=mode==='constant'?[.5,.5]:[a,mode==='copied'?a:b];
   const values=await root.locator('[data-observed]').allTextContents();assert(values.every((x,i)=>x===expected[i].toFixed(3)),JSON.stringify({w,mode,values,expected}));rows.push({mode,w,values});
  }
 }
 await root.getByRole('button',{name:'回到75%与25%',exact:true}).click();assert(await range.inputValue()==='75','reset');await range.press('ArrowRight');assert(await range.inputValue()==='76','keyboard next step');
 await root.scrollIntoViewIfNeeded();await page.screenshot({path:'output/playwright/hunyuan-3d-formal/shared-material.png',animations:'disabled'});
 return {passed:true,states:15,keyboard_and_reset:true,snapshot,rows,errors:page.__starAudit||null};
}
