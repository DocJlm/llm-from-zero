async page => {
 const steps=[];
 for(const [name,suffix]of [['配套专题','/models/minimax-m1'],['CISPO带读','/papers/minimax-m1-cispo'],['Lab137','/labs/cispo-weights']]){
  const from=page.url();await page.locator('.vp-doc').getByRole('link',{name,exact:true}).click();await page.waitForFunction(s=>location.pathname.endsWith(s),suffix);await page.locator('.vp-doc h1').waitFor({state:'visible'});steps.push({from,label:name,to:page.url()});
 }
 page.__mmAudit.crosslinks=steps;return {passed:true,steps};
}
