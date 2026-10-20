async page => {
 const b=page.getByRole('region',{name:'“提高了多少”，究竟在数什么？',exact:true});
 await b.getByRole('button',{name:'复位本例',exact:true}).click();
 const summary=b.getByText('逐题查看：总数抵消了哪些变化？（18题）',{exact:true});
 if(!await summary.evaluate(e=>e.parentElement.open))await summary.click();
 const changed=await b.locator('.rr-changed').evaluateAll(es=>es.map(e=>e.closest('li').textContent));
 if(changed.length!==4||!['P01','P04','P05','P06'].every(id=>changed.some(s=>s.includes(id+'-comparison'))))throw Error('four changes '+JSON.stringify(changed));
 if(changed.filter(s=>s.includes('减少指定段')).length!==2||changed.filter(s=>s.includes('增加指定段')).length!==2)throw Error('gain loss classification');
 await summary.click();
 await page.getByRole('navigation',{name:'Pager',exact:true}).getByRole('link',{name:'下一节 模型专题',exact:true}).click();
 await page.waitForURL('**/zh-cn/models/');
 await page.goBack();await page.waitForURL('**/17-independent-research/writing-research-reports');
 return {passed:true,counts:{localChanges:4,nextSectionRoundtrip:1},changed,
   note:'Earlier denominator phase checked four changed badges but its nested-locator text extraction returned an empty array. This phase reads the four actual badge ancestors; application code unchanged.',diagnostics:page.reportingQA};
}
