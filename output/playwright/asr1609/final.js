async page => {
 await page.locator('.VPLocalSearchBox a[href*="speech-recognition#_7-2-"]').click();await page.waitForTimeout(400);
 if(!decodeURI(page.url()).includes('#_7-2-'))throw Error('search navigation');
 const final={url:page.url(),title:await page.title(),widgets:await page.locator('.speech-lab').count(),diagnostics:page.asrQA};
 if(final.diagnostics.errors.length||final.diagnostics.warnings.length||final.diagnostics.badResponses.length)throw Error(JSON.stringify(final));
 return{passed:true,...final};
}
