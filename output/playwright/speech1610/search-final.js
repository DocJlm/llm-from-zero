async page => {
  const checks=[],assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  try {
    const titleQuery=await page.getByRole('searchbox').inputValue();
    const title=await page.locator('.VPLocalSearchBox a').first().evaluate(e=>({href:e.getAttribute('href'),text:e.textContent}));
    assert(titleQuery==='模型怎样发出声音'&&title.text.includes('模型怎样发出声音并参与对话'),'title search');
    checks.push({query:titleQuery,firstHit:title});
    await page.getByRole('searchbox').fill('1572864000');
    await page.waitForFunction(()=>{
      const a=[...document.querySelectorAll('.VPLocalSearchBox a')];
      return a.length===1&&a[0].getAttribute('href').includes('speech-generation-dialogue#_9-4-');
    });
    const hit=page.locator('.VPLocalSearchBox a').first();
    const body=await hit.evaluate(e=>({href:e.getAttribute('href'),text:e.textContent}));
    checks.push({query:await page.getByRole('searchbox').inputValue(),hits:[body],snapshot:await page.locator('.VPLocalSearchBox').ariaSnapshot()});
    await page.screenshot({path:'output/playwright/speech1610/final-search-body.png',fullPage:false});
    await hit.click();
    await page.waitForFunction(()=>location.hash.startsWith('#_9-4-')&&!document.querySelector('.VPLocalSearchBox'));
    const anchor=await page.evaluate(()=>{
      const e=document.getElementById(decodeURIComponent(location.hash.slice(1)));
      return {title:e.textContent,top:e.getBoundingClientRect().top,hash:location.hash};
    });
    assert(anchor.top>=60&&anchor.top<300,'search scroll anchor');
    checks.push({anchor});
    await page.screenshot({path:'output/playwright/speech1610/final-search-anchor.png',fullPage:false});
    const diagnostics={errors:page.speechQA.errors,warnings:page.speechQA.warnings,badResponses:page.speechQA.badResponses};
    assert(Object.values(diagnostics).every(a=>a.length===0),'browser diagnostics');
    page.speechQA.checks.push(...checks);
    return {passed:true,checks,diagnostics};
  } catch(error) { return {passed:false,error:String(error),checks}; }
}
