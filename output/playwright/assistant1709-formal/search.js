async page => {
 const checks=[],shots=[];
 await page.setViewportSize({width:1280,height:960});
 await page.getByRole('button',{name:'搜索教程',exact:true}).click();
 if(!(await page.locator('.VPLocalSearchBox').ariaSnapshot()).includes('searchbox'))throw Error('search dialog missing');
 const query=page.getByRole('searchbox');await query.fill('让学习助手在新材料上可靠工作');
 await page.waitForFunction(()=>[...document.querySelectorAll('.VPLocalSearchBox a')].some(a=>a.href.includes('/assistant-research-project')),{},{timeout:20000});checks.push({titleMatch:true});
 await query.fill('zzq1709absent998877');
 await page.waitForFunction(()=>document.querySelectorAll('.VPLocalSearchBox a').length===0,{},{timeout:10000});checks.push({noMatch:true});
 await query.fill('两个增量和两个减量抵消');
 await page.waitForFunction(()=>[...document.querySelectorAll('.VPLocalSearchBox a')].some(a=>a.href.includes('/assistant-research-project#_3-3-')),{},{timeout:20000});
 const hits=await page.locator('.VPLocalSearchBox a').evaluateAll(es=>es.map(e=>({href:e.getAttribute('href'),text:e.textContent})));
 checks.push({bodyQuery:'两个增量和两个减量抵消',hits});
 shots.push('final-search-body.png');await page.screenshot({path:'output/playwright/assistant1709-formal/'+shots.at(-1),animations:'disabled'});
 await page.locator('.VPLocalSearchBox a').filter({hasText:'3.3 为什么相邻段有时反而丢掉数值'}).click();
 await page.waitForFunction(()=>location.hash.startsWith('#_3-3-')&&!document.querySelector('.VPLocalSearchBox'),{},{timeout:10000});
 await page.waitForFunction(()=>{const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));return e&&e.getBoundingClientRect().top>=60&&e.getBoundingClientRect().top<300},{},{timeout:10000});checks.push({bodyAnchor:await page.evaluate(()=>location.hash)});
 await page.getByRole('navigation',{name:'Main Navigation',exact:true}).getByRole('link',{name:'系统课程',exact:true}).click();await page.waitForURL('**/zh-cn/course/');
 const directory=page.locator('.content-directory');if(!(await directory.ariaSnapshot()).includes('筛选本目录'))throw Error('directory search missing');
 await directory.getByRole('searchbox',{name:'筛选本目录',exact:true}).fill('让学习助手在新材料上可靠工作');
 if(await directory.locator('.directory-group a').count()!==1)throw Error('directory result count');
 await directory.locator('.directory-group a').first().click();await page.waitForURL('**/17-independent-research/assistant-research-project');checks.push({directoryRoundtrip:true});
 await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'上一节 改进一种能力，同时检查付出了什么代价',exact:true}).click();await page.waitForURL('**/17-independent-research/capability-improvement-project');
 const pager=await page.getByRole('navigation',{name:'Pager',exact:true}).ariaSnapshot();if(!pager.includes('下一节 让学习助手在新材料上可靠工作'))throw Error('previous course forward link');
 await page.getByRole('navigation',{name:'相关讲解与实验',exact:true}).getByRole('link',{name:'让学习助手在新材料上可靠工作',exact:true}).click();await page.waitForURL('**/17-independent-research/assistant-research-project');checks.push({previousAndRelatedRoundtrip:true});
 return {passed:true,counts:{checks:checks.length},checks,shots,diagnostics:page.assistantQA};
}
