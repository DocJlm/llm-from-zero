async page => {
 const results=[],screenshots=[],f=page.locator('[data-window-fifo]'),p=page.locator('[data-shared-prefix]');
 const set=async(root,key,value)=>{const el=root.locator(`[data-control="${key}"]`);if(['mode','preset'].includes(key))await el.selectOption(String(value));else await el.fill(String(value));};
 const check=async(root,expected,label)=>{const actual={};for(const [key,value]of Object.entries(expected)){const t=await root.locator(`[data-value="${key}"]`).innerText();actual[key]=t;const parsed=Number(key==='short'?t.replace('%',''):t);if(!Number.isFinite(parsed)||Math.abs(parsed-value)>0.00000051)throw new Error(JSON.stringify({label,key,value,t}));}results.push({label,expected,actual});};
 await page.setViewportSize({width:1365,height:1000});await f.scrollIntoViewIfNeeded();
 await check(f,{short:75,time:9,offset:3,oldest:3,chosen:6,clock:9},'window4-default');
 for(const [button,expected] of [['严格FIFO',{short:50,time:9,offset:0}],['窗口2',{short:50,time:9,offset:1}],['全窗按完成顺序',{short:100,time:1,offset:7}]]){await f.getByRole('button',{name:button,exact:true}).click();await check(f,expected,button);}
 await f.screenshot({path:'output/playwright/minimax-m2-formal/v1/fifo-full-window.png'});screenshots.push('output/playwright/minimax-m2-formal/v1/fifo-full-window.png');
 await f.getByRole('button',{name:'恢复窗口4',exact:true}).click();await set(f,'step',1);await check(f,{oldest:1,chosen:2,clock:1},'first-consumption');await set(f,'step',2);await check(f,{oldest:1,chosen:4,clock:1},'anchor-does-not-skip');
 await set(f,'slow',12);await set(f,'step',4);await check(f,{time:12,clock:12,short:75},'duration12');
 await f.locator('[data-control="window"]').focus();await f.locator('[data-control="window"]').press('Home');await check(f,{short:50,time:12,offset:0},'keyboard-home');await f.locator('[data-control="window"]').press('End');await check(f,{short:100,time:1,offset:7},'keyboard-end');
 await f.getByRole('button',{name:'恢复窗口4',exact:true}).click();await check(f,{short:75,time:9,offset:3},'fifo-reset');
 const manual=(preset,theta,mode)=>{const [a,b,c,d]=[[2,3,7,11],[1,4,6,8],[3,2,9,5],[2,8,4,13]][preset];let paths=[[a,b,5],[a,b,c],[a,b,c,d],[a,13,c]],loss=0,gradient=0,terms=0,seen=new Set();for(let i=0;i<4;i++)for(let t=2;t<paths[i].length;t++){let prefix=paths[i].slice(0,t),target=paths[i][t],key=prefix.join(',')+'>'+target;if(mode==='dedup'&&seen.has(key))continue;seen.add(key);if(mode==='flat'&&i===2&&t===3)prefix=[a,b,5,c];const mean=prefix.reduce((s,x)=>s+x,0)/prefix.length,w=1/(4*(paths[i].length-2)),error=theta*mean-target;loss+=w*error*error/2;gradient+=w*error*mean;terms++}return {loss,gradient,terms};};
 for(const [preset,theta,mode]of [[0,.5,'shared'],[0,.5,'dedup'],[0,.5,'flat'],[0,0,'flat'],[1,-1,'shared'],[2,2,'dedup'],[3,.5,'flat']]){
  await set(p,'preset',preset);await set(p,'theta',Math.round(theta*100));await set(p,'mode',mode);const ref=manual(preset,theta,'shared'),actual=manual(preset,theta,mode);await check(p,{terms:5,prefixes:3,kept:actual.terms,referenceLoss:ref.loss,referenceGradient:ref.gradient,loss:actual.loss,gradient:actual.gradient,lossDifference:actual.loss-ref.loss,gradientDifference:actual.gradient-ref.gradient},`prefix-${preset}-${theta}-${mode}`);
  if(mode==='dedup'&&preset===0){const shot='output/playwright/minimax-m2-formal/v1/prefix-dedup.png';await p.screenshot({path:shot});screenshots.push(shot);if(await p.locator('tr.removed').count()!==1)throw new Error('dedup row not marked');}
 }
 await p.getByRole('button',{name:'恢复前缀例1',exact:true}).click();await p.locator('[data-control="theta"]').focus();await p.locator('[data-control="theta"]').press('ArrowRight');const r=manual(0,.51,'shared');await check(p,{loss:r.loss,gradient:r.gradient,lossDifference:0,gradientDifference:0},'keyboard-theta');
 await p.getByRole('button',{name:'恢复前缀例1',exact:true}).click();await check(p,{terms:5,prefixes:3,kept:5,lossDifference:0,gradientDifference:0},'prefix-reset');
 const report={passed:true,states:results,screenshots};page.__mmAudit.interactions=report;return report;
}
