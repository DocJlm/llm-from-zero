async page => {
  const checks=[];
  const check=(id,passed,details=null)=>{checks.push({id,passed,details});if(!passed)throw new Error(JSON.stringify(checks));};
  await page.setViewportSize({width:1440,height:1000});
  await page.getByRole('button',{name:'回看 I1 的依据 ↗',exact:true}).click();
  const box=await page.locator('.selection-box').evaluate(e=>['x','y','width','height'].map(k=>Number(e.getAttribute(k))));
  check('installed_citation_rectangle',JSON.stringify(box)==='[70,580,1050,500]',box);
  check('installed_original_blob_loaded',await page.locator('svg image').evaluate(e=>e.getAttribute('href').startsWith('blob:')));
  await page.screenshot({path:'research/evidence-assistant-install-browser-v1/installed-desktop.png',fullPage:true});
  await page.getByRole('textbox',{name:'我的注释',exact:true}).fill('第三版由仓库外安装程序的浏览器保存；旧版保持原样。');
  await page.getByRole('button',{name:'保存学习笔记',exact:true}).click();
  await page.getByText('已保存 · 修订 3',{exact:true}).waitFor();
  check('installed_browser_saves_revision3',true);
  await page.getByRole('button',{name:'重新打开这份笔记',exact:true}).click();
  await page.getByText('第三版由仓库外安装程序的浏览器保存；旧版保持原样。',{exact:true}).waitFor();
  check('revision3_reopened_with_three_revisions',await page.locator('.note-meta select option').count()===3);
  await page.getByRole('combobox',{name:'修订'}).selectOption('note-revision-b5a2e2233d2541a0a0e9bf6a5e188dab');
  await page.getByText('语义待审',{exact:true}).waitFor();
  check('original_unreviewed_revision_still_intact',(await page.locator('.annotation').innerText()).endsWith('第一版保留语义待审。'));
  await page.setViewportSize({width:390,height:844});
  await page.screenshot({path:'research/evidence-assistant-install-browser-v1/installed-mobile-r1.png',fullPage:true});
  const dimensions=await page.evaluate(()=>({width:innerWidth,body:document.body.scrollWidth,doc:document.documentElement.scrollWidth}));
  check('installed_mobile_no_horizontal_overflow',dimensions.body<=dimensions.width&&dimensions.doc<=dimensions.width,dimensions);
  await page.getByRole('button',{name:'断开',exact:true}).click();
  await page.getByRole('button',{name:'连接工作库',exact:true}).waitFor();
  const clean=await page.evaluate(()=>({loadedClaim:document.body.innerText.includes('六除以九比较'),localKeys:Object.keys(localStorage),sessionKeys:Object.keys(sessionStorage),media:document.querySelectorAll('svg image,audio').length}));
  check('installed_disconnect_clears_content_and_storage',!clean.loadedClaim&&!clean.media&&!clean.localKeys.length&&!clean.sessionKeys.length);
  return {passed:true,checks,backend:'installed wheel outside checkout',mocked_requests:false,model_generation:false,auditory_review:false};
}
