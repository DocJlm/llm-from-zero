async page => {
 const steps=[];
 for(const [name,suffix]of [['MiniMax‑M2专题','/models/minimax-m2'],['系列报告带读','/papers/minimax-m2-forge'],['Lab138','/labs/prefix-requests']]){
  const from=page.url();await page.locator('.vp-doc').getByRole('link',{name,exact:true}).click();await page.waitForFunction(s=>location.pathname.endsWith(s),suffix);await page.locator('.vp-doc h1').waitFor({state:'visible'});steps.push({from,label:name,to:page.url()});
 }
 page.__mmAudit.crosslinks=steps;return {passed:true,steps};
}
