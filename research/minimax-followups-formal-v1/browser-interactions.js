async page => {
 const states=[],screenshots=[],d=page.locator('[data-denominator]'),s=page.locator('[data-selection-bias]');
 const check=async(root,values,label)=>{const actual={};for(const [k,v]of Object.entries(values)){const str=await root.locator(`[data-value="${k}"]`).innerText();actual[k]=str;const n=Number(str.replace('%','').replace('分钟',''));if(!Number.isFinite(n)||Math.abs(n-v)>.00501)throw new Error(JSON.stringify({label,k,v,str}));}states.push({label,expected:values,actual});};
 const ref=k=>{let cdf=0,previous=0,mean=0,tail=0;const choose=(n,r)=>{let c=1;for(let j=1;j<=r;j++)c=c*(n-j+1)/j;return c};for(let i=0;i<=20;i++){cdf+=choose(20,i)/1048576;const next=Math.min(1,cdf)**k,p=next-previous;mean+=i*p/20;if(i>=15)tail+=p;previous=next}return{mean:mean*100,tail:tail*100,heldout:50}};
 await page.setViewportSize({width:1365,height:1000});await check(d,{speed:100*(31.3/22.8-1),time:100*(31.3-22.8)/31.3,saved:8.5},'time-default');
 for(const [label,old,current]of [['耗时减半',30,15],['反而更慢',20,25]]){await d.getByRole('button',{name:label,exact:true}).click();await check(d,{speed:100*(old/current-1),time:100*(old-current)/old,saved:old-current},label)}
 await d.locator('[data-control="old"]').fill('60');
 await d.locator('[data-control="current"]').fill('0.1');await check(d,{speed:59900,time:99.8333333333,saved:59.9},'time-boundary');
 await d.getByRole('button',{name:'恢复历史例子',exact:true}).click();await d.locator('[data-control="old"]').focus();await d.locator('[data-control="old"]').press('ArrowRight');await check(d,{speed:100*(31.4/22.8-1),time:100*(31.4-22.8)/31.4,saved:8.6},'time-keyboard');await d.getByRole('button',{name:'恢复历史例子',exact:true}).click();
 await check(s,ref(10),'selection-default');
 for(const k of [1,2,100]){await s.getByRole('button',{name:`${k}个候选`,exact:true}).click();await check(s,ref(k),'selection-'+k)}
 await s.locator('[data-control="candidates"]').fill('37');await check(s,ref(37),'selection-range37');
 await s.locator('[data-control="candidates"]').focus();await s.locator('[data-control="candidates"]').press('Home');await s.locator('[data-control="candidates"]').press('ArrowRight');await check(s,ref(2),'selection-keyboard');
 await s.getByText('查看全部21种分数的概率',{exact:true}).click();if(await s.locator('tbody tr').count()!==21)throw new Error('distribution rows');
 const probabilities=await s.locator('tbody td').allTextContents();if(probabilities.length!==21)throw new Error('probability values');
 await s.getByRole('button',{name:'恢复10个候选',exact:true}).click();await check(s,ref(10),'selection-reset');
 const report={passed:true,states,distribution_rows:21,probabilities,screenshots};page.__mmAudit.interactions=report;return report;
}
