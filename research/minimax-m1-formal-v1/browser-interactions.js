async page => {
 const results=[],screenshots=[],c=page.locator('[data-cispo-weights]'),l=page.locator('[data-response-length]');
 const set=async(root,key,value)=>{const el=root.locator(`[data-control="${key}"]`);if(['action','advantage'].includes(key))await el.selectOption(String(value));else await el.fill(String(value));};
 const check=async(root,expected,label)=>{const actual={};for(const [key,value]of Object.entries(expected)){const t=await root.locator(`[data-value="${key}"]`).innerText();actual[key]=t;if(value===null?t!=='边界未定义':Math.abs(Number(t)-value)>0.00000051)throw new Error(JSON.stringify({label,key,value,t}));}results.push({label,expected,actual});};
 await page.setViewportSize({width:1365,height:1000});await c.scrollIntoViewIfNeeded();
 await check(c,{ratio:2.5,weight:1.2,score:.95,ppo:0,cispo:1.14},'default');
 await c.getByRole('button',{name:'遗漏停止梯度',exact:true}).click();
 await check(c,{ratio:1,weight:1,score:.9,ppo:.9,cispo:.9,noDetach:.9*(Math.log(.1)+1)},'missing-stop-gradient');
 await c.screenshot({path:'output/playwright/minimax-m1-formal/v1/cispo-wrong-desktop.png'});screenshots.push('output/playwright/minimax-m1-formal/v1/cispo-wrong-desktop.png');
 await c.getByRole('button',{name:'降低坏动作的概率',exact:true}).click();await check(c,{ratio:.25,ppo:0,cispo:-.2375},'negative');
 await set(c,'advantage',0);await check(c,{ppo:0,cispo:0},'zero');
 await c.getByRole('button',{name:'恢复2%到5%',exact:true}).click();await set(c,'action',0);await check(c,{ratio:.95/.98,score:-.05,ppo:-.05*.95/.98,cispo:-.05*.95/.98},'action-zero');
 await set(c,'old',25);await set(c,'current',30);await set(c,'action',1);await c.getByRole('checkbox').check();
 await check(c,{ratio:1.2,ppo:.84,cispo:.84,noDetach:null},'upper-boundary');
 if(!(await c.innerText()).includes('原min在拐点没有唯一导数'))throw new Error('missing boundary note');
 await set(c,'advantage',0);await check(c,{ppo:0,cispo:0,noDetach:0},'zero-at-boundary');
 await set(c,'old',25);await set(c,'current',20);await set(c,'advantage',-1);await check(c,{ratio:.8,ppo:-.64,cispo:-.64},'lower-boundary');
 await c.getByRole('button',{name:'恢复2%到5%',exact:true}).click();await c.locator('[data-control="current"]').focus();await c.locator('[data-control="current"]').press('ArrowRight');await check(c,{ratio:3,cispo:1.128},'keyboard-probability');
 await c.getByRole('button',{name:'恢复2%到5%',exact:true}).click();await check(c,{ratio:2.5,cispo:1.14},'reset');
 await check(l,{group0:-.6,sample:0,token:-.6},'length-default');await l.getByRole('checkbox').check();await check(l,{group0:-.6,group1:0,sample:0,token:-.3,pooled:-3/7},'two-questions');
 await l.screenshot({path:'output/playwright/minimax-m1-formal/v1/length-two-desktop.png'});screenshots.push('output/playwright/minimax-m1-formal/v1/length-two-desktop.png');
 await l.getByRole('button',{name:'让每题两份回答等长',exact:true}).click();await check(l,{group0:0,group1:0,token:0,pooled:0},'equal');
 await set(l,'positive',32);await set(l,'negative',1);await set(l,'positiveB',1);await set(l,'negativeB',2);await check(l,{group0:31/33,group1:-1/3,token:10/33,pooled:5/6},'asymmetric-max');
 await l.getByRole('button',{name:'恢复2词与8词',exact:true}).click();await l.locator('[data-control="positive"]').focus();await l.locator('[data-control="positive"]').press('ArrowRight');await check(l,{group0:-5/11,token:-5/11},'keyboard-length');
 await l.getByRole('button',{name:'恢复2词与8词',exact:true}).click();await check(l,{token:-.6},'length-reset');if(await l.locator('[data-value="pooled"]').count())throw new Error('hidden B not reset');
 const report={passed:true,states:results,screenshots};page.__mmAudit.interactions=report;return report;
}
