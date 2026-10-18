async page => {
  const checks=[],check=(id,passed,details=null)=>{checks.push({id,passed,details});if(!passed)throw new Error(JSON.stringify(checks));};
  const lab=mode=>page.locator('.en-lab[data-mode="'+mode+'"]');
  const g=lab('geometry'),citation=lab('citation'),d=lab('denominator');
  await page.setViewportSize({width:1440,height:1000});
  await g.getByRole('spinbutton',{name:'左边',exact:true}).focus();await page.keyboard.press('Tab');
  check('keyboard_focus_is_visible',await page.evaluate(()=>document.activeElement.matches(':focus-visible')&&getComputedStyle(document.activeElement).outlineStyle==='solid'&&parseFloat(getComputedStyle(document.activeElement).outlineWidth)>=2));
  for(const mode of ['geometry','clock','citation','version','receipt','denominator'])await lab(mode).screenshot({path:'research/evidence-notebook-preview-v1/screenshots/desktop-'+mode+'.png'});
  await page.setViewportSize({width:390,height:844});await g.locator('summary').click();
  const mobile=await page.evaluate(()=>({viewport:innerWidth,body:document.body.scrollWidth,doc:document.documentElement.scrollWidth,rawOverflow:document.querySelector('.raw pre').scrollWidth>document.querySelector('.raw pre').clientWidth}));
  check('mobile_width_contains_raw_scroll',mobile.body<=mobile.viewport&&mobile.doc<=mobile.viewport&&mobile.rawOverflow,mobile);
  await g.screenshot({path:'research/evidence-notebook-preview-v1/screenshots/mobile-geometry-raw.png'});await d.screenshot({path:'research/evidence-notebook-preview-v1/screenshots/mobile-denominator.png'});
  await page.evaluate(()=>document.documentElement.classList.add('dark'));await citation.screenshot({path:'research/evidence-notebook-preview-v1/screenshots/mobile-citation-dark.png'});await page.evaluate(()=>document.documentElement.classList.remove('dark'));
  return {passed:true,checks,mocked_requests:false,scope:'local six-component SSR and browser controls; no main site acceptance'};
}
