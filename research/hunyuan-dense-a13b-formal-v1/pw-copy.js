async page => {
 const buttons=page.locator('.vp-doc div[class*="language-"] button.copy');const count=await buttons.count();if(count<5)throw Error('Missing code blocks');await page.context().grantPermissions(['clipboard-read','clipboard-write']);const copies=[]
 for(let i=0;i<5;i++){const b=buttons.nth(i);await b.scrollIntoViewIfNeeded();const expected=await b.locator('..').locator('code').innerText();await b.click({force:true});await page.waitForFunction(text=>navigator.clipboard.readText().then(value=>value.trim()===text.trim()),expected);copies.push({index:i,length:expected.length,text:await page.evaluate(()=>navigator.clipboard.readText())})}
 return {passed:true,copies}
}
