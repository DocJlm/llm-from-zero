async page => {
 const results=[];
 await page.getByRole('link',{name:'M2.1到M2.7对照',exact:true}).first().click();await page.waitForURL('**/models/minimax-m2-followups');results.push(page.url());
 await page.locator('.vp-doc').getByRole('link',{name:'Lab139',exact:true}).first().click();await page.waitForURL('**/labs/workflow-selection');results.push(page.url());
 await page.locator('.vp-doc').getByRole('link',{name:'Lab138',exact:true}).first().click();await page.waitForURL('**/labs/prefix-requests');results.push(page.url());
 await page.locator('.vp-doc').getByRole('link',{name:'Lab139',exact:true}).first().click();await page.waitForURL('**/labs/workflow-selection');results.push(page.url());
 const report={passed:true,results};page.__mmAudit.links=report;return report;
}
