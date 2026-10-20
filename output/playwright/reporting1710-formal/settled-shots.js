async page => {
 const shots=[];
 const a=page.getByRole('region',{name:'数字相符，这句话就成立了吗？',exact:true});
 const b=page.getByRole('region',{name:'“提高了多少”，究竟在数什么？',exact:true});
 const align=loc=>loc.evaluate(el=>window.scrollTo({top:el.getBoundingClientRect().top+scrollY-110,behavior:'instant'}));
 const shot=async(name,loc=null)=>{shots.push(name);await (loc??page).screenshot({path:'output/playwright/reporting1710-formal/'+name,animations:'disabled'})};
 await page.setViewportSize({width:1280,height:2000});
 await a.getByRole('combobox',{name:'选择待核句',exact:true}).selectOption('C12');
 await a.getByRole('button',{name:'展开作者讲评',exact:true}).click();
 await align(a);await page.waitForFunction(()=>document.querySelector('[data-reporting-mode="claims"]').getBoundingClientRect().top>=100);
 await shot('settled-claim-c12.png',a);
 await page.setViewportSize({width:1280,height:960});
 await b.getByRole('button',{name:'复位本例',exact:true}).click();
 const summary=b.getByText('逐题查看：总数抵消了哪些变化？（18题）',{exact:true});
 if(!await summary.evaluate(e=>e.parentElement.open))await summary.click();
 await align(b.locator('.rr-pairs li').filter({hasText:'P01-comparison'}));await shot('settled-pairs-loss.png');
 await align(b.locator('.rr-pairs li').filter({hasText:'P04-comparison'}));await shot('settled-pairs-gains.png');
 await summary.click();
 await page.locator('.katex-display').first().evaluate(el=>window.scrollTo({top:el.getBoundingClientRect().top+scrollY-150,behavior:'instant'}));
 await page.waitForFunction(()=>[...document.querySelectorAll('.VPDocAsideOutline .outline-link.active')].some(e=>e.textContent.includes('3 给每个百分比')),{},{timeout:5000});
 await shot('settled-formula.png');
 await a.getByRole('button',{name:'复位本例',exact:true}).click();
 await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
 return {passed:true,shots,note:'Viewport-aligned captures avoid fixed navigation appearing inside oversized element screenshots; original captures retained.',diagnostics:page.reportingQA};
}
