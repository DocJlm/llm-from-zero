async page => {
  const checks=[],check=(id,passed,details=null)=>{checks.push({id,passed,details});if(!passed)throw new Error(JSON.stringify(checks));};
  const lab=mode=>page.locator('.en-lab[data-mode="'+mode+'"]');
  await page.setViewportSize({width:1440,height:1000});
  for(const mode of ['geometry','clock','citation','version','receipt','denominator'])await lab(mode).getByRole('button',{name:'复位本例',exact:true}).click();
  const g=lab('geometry'),citation=lab('citation');
  await citation.getByRole('button',{name:'查看作者判读',exact:true}).click();
  const v=lab('version');await v.getByRole('button',{name:'保存当前候选',exact:true}).click();await v.getByRole('button',{name:'明确审核为支持',exact:true}).click();await v.getByRole('button',{name:'保存当前候选',exact:true}).click();
  await v.getByRole('combobox',{name:'回看保存修订',exact:true}).selectOption('1');check('old_note_does_not_inherit_later_review',(await v.locator('.note-sheet').innerText()).includes('语义待审'));
  await v.getByRole('button',{name:'同一资产采用v2',exact:true}).click();await v.getByRole('button',{name:'保存当前候选',exact:true}).click();check('historical_candidate_rejected_without_extra_revision',await v.locator('select option').count()===2&&(await v.getByRole('status').innerText()).includes('source_stale'));
  await v.getByRole('button',{name:'隐藏资料',exact:true}).click();check('hidden_note_projection_omits_snapshot',!(await v.locator('.note-sheet').innerText()).includes('保存时审核'));
  await v.getByRole('button',{name:'恢复资料可见',exact:true}).click();check('restore_preserves_historical_unreviewed_note',(await v.locator('.note-sheet').innerText()).includes('历史资料')&&(await v.locator('.note-sheet').innerText()).includes('语义待审'));
  const r=lab('receipt');await r.getByRole('combobox',{name:'下一次怎么发送',exact:true}).selectOption('new_operation');check('new_operation_does_not_bypass_note_revision',(await r.innerText()).includes('笔记版本冲突'));
  await r.getByRole('combobox',{name:'下一次怎么发送',exact:true}).selectOption('new_note');check('new_note_identity_can_duplicate_work',(await r.innerText()).includes('生成了两个不同的笔记身份'));
  await r.getByRole('button',{name:'复位本例',exact:true}).click();
  const d=lab('denominator');check('two_support_denominators_visible',(await d.innerText()).includes('66.67%')&&(await d.innerText()).includes('50.00%'));
  for(const name of ['其中已确认支持','其中能定位','有回答','全部问题'])await d.getByRole('spinbutton',{name,exact:true}).fill('0');
  check('zero_denominators_are_undefined',(await d.locator('.rates').innerText()).match(/未定义/g)?.length===4);
  await d.getByRole('button',{name:'复位本例',exact:true}).click();
  await g.getByRole('spinbutton',{name:'左边',exact:true}).focus();await page.keyboard.press('Tab');
  check('keyboard_focus_is_visible',await page.evaluate(()=>getComputedStyle(document.activeElement).outlineStyle==='solid'&&getComputedStyle(document.activeElement).outlineWidth==='3px'));
  for(const mode of ['geometry','clock','citation','version','receipt','denominator'])await lab(mode).screenshot({path:'research/evidence-notebook-preview-v1/screenshots/desktop-'+mode+'.png'});
  await page.setViewportSize({width:390,height:844});await g.locator('summary').click();
  const mobile=await page.evaluate(()=>({viewport:innerWidth,body:document.body.scrollWidth,doc:document.documentElement.scrollWidth,rawOverflow:document.querySelector('.raw pre').scrollWidth>document.querySelector('.raw pre').clientWidth}));
  check('mobile_width_contains_raw_scroll',mobile.body<=mobile.viewport&&mobile.doc<=mobile.viewport&&mobile.rawOverflow,mobile);
  await g.screenshot({path:'research/evidence-notebook-preview-v1/screenshots/mobile-geometry-raw.png'});await d.screenshot({path:'research/evidence-notebook-preview-v1/screenshots/mobile-denominator.png'});
  await page.evaluate(()=>document.documentElement.classList.add('dark'));await citation.screenshot({path:'research/evidence-notebook-preview-v1/screenshots/mobile-citation-dark.png'});await page.evaluate(()=>document.documentElement.classList.remove('dark'));
  return {passed:true,checks,mocked_requests:false,scope:'local six-component SSR and browser controls; no main site acceptance'};
}
