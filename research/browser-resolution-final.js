async (page) => {
  const checks=[],states=[];
  const check=(name,actual,expected)=>checks.push({name,passed:JSON.stringify(actual)===JSON.stringify(expected),actual,expected});
  const settle=()=>page.evaluate(async()=>{await Promise.allSettled(document.getAnimations().filter(a=>a.effect?.getComputedTiming().iterations!==Infinity).map(a=>a.finished))});
  try {
    await page.reload();
    await page.locator('.resolution-lab').last().waitFor();
    await page.setViewportSize({width:1440,height:1000});await settle();
    const positions=page.locator('.resolution-lab[data-mode="positions"]');
    await positions.getByRole('combobox',{name:'切换算例',exact:true}).selectOption('S02');
    const tableSize=await positions.locator('.scroll').evaluate(el=>({container:el.clientWidth,table:el.querySelector('table').getBoundingClientRect().width}));
    check('desktop_position_table_fits',tableSize.table<=tableSize.container,true);
    const mapping=page.locator('.resolution-lab[data-mode="mapping"]');
    await mapping.getByRole('combobox',{name:'选择坐标算例',exact:true}).selectOption('R08');
    const originalLink=mapping.getByRole('link',{name:'查看P2原图（800×1300）',exact:true});
    check('original_page_link_base',await originalLink.getAttribute('href'),'/llm-from-zero/images/resolution/P2.png');
    const opened=page.context().waitForEvent('page');await originalLink.click();const original=await opened;
    await original.waitForLoadState('load');
    const image=await original.locator('img').evaluate(async el=>{await el.decode();return {width:el.naturalWidth,height:el.naturalHeight,contentType:document.contentType}});
    check('actual_original_image_opened',image,{width:800,height:1300,contentType:'image/png'});
    await original.close();await page.bringToFront();
    const answers=page.locator('.vp-doc details').filter({has:page.locator('summary',{hasText:/^查看解答$/})});
    for(let i=0;i<6;i++)if(await answers.nth(i).getAttribute('open')===null)await answers.nth(i).locator('summary').click();
    for(const width of [1440,390,320]){
      await page.setViewportSize({width,height:1000});await settle();
      const state=await page.evaluate(()=>({viewport:[innerWidth,innerHeight],root:[document.documentElement.clientWidth,document.documentElement.scrollWidth],
        widgets:[...document.querySelectorAll('.resolution-lab')].map(el=>({mode:el.dataset.mode,width:el.clientWidth,scroll:el.scrollWidth})),
        mathCount:document.querySelectorAll('.katex').length,displayCount:document.querySelectorAll('.katex-display').length,
        badMath:[...document.querySelectorAll('.katex')].filter(el=>{const r=el.getBoundingClientRect();return !r.width||!r.height}).length,
        imageRadius:[...document.querySelectorAll('.resolution-lab img')].map(el=>getComputedStyle(el).borderRadius),
        sidebar:{x:document.querySelector('.VPSidebar')?.getBoundingClientRect().x,opacity:getComputedStyle(document.querySelector('.VPSidebar')).opacity}}));
      states.push(state);
      check(width+'-final_root',state.root[1]<=state.root[0],true);
      check(width+'-final_widgets',state.widgets.length===7&&state.widgets.every(x=>x.scroll<=x.width),true);
      check(width+'-final_math',[state.mathCount,state.displayCount,state.badMath],[59,15,0]);
      check(width+'-square_images',state.imageRadius.every(r=>r==='0px'),true);
      if(width<960)check(width+'-sidebar_closed_after_resize',state.sidebar.x<0&&state.sidebar.opacity==='0',true);
    }
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    const font=page.getByRole('slider',{name:/^字号/});const oldFont=await font.inputValue();await font.press('End');
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    const large=await page.evaluate(()=>({root:[document.documentElement.clientWidth,document.documentElement.scrollWidth],
      overflowingParagraphs:[...document.querySelectorAll('.vp-doc p,.vp-doc li')].filter(el=>el.scrollWidth>el.clientWidth+2).map(el=>({tag:el.tagName,text:el.textContent.slice(0,70),width:el.clientWidth,scroll:el.scrollWidth}))}));
    states.push({largestFont:large});
    check('largest_font_no_root_overflow',large.root[1]<=large.root[0],true);
    check('largest_font_no_clipped_paragraphs',large.overflowingParagraphs,[]);
    const equation=answers.nth(2).getByRole('region',{name:'公式，较宽时可左右滚动',exact:true});
    check('long_exercise_formula_has_scroll_region',await equation.count(),1);
    await equation.focus();const before=await equation.evaluate(el=>el.scrollLeft);await equation.press('ArrowRight');
    await page.waitForFunction(({el,before})=>el.scrollLeft>before,{el:await equation.elementHandle(),before},{timeout:2000,polling:40});
    check('long_formula_keyboard_scroll',await equation.evaluate(el=>el.scrollLeft)>before,true);
    await page.setViewportSize({width:320,height:1800});await settle();
    await answers.nth(2).screenshot({path:'output/playwright/resolution-v1/answer-large-font-320-v3.png'});
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    for(let i=Number(await font.inputValue());i>Number(oldFont);i--)await font.press('ArrowLeft');
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    await page.setViewportSize({width:390,height:1800});await settle();
    const images=page.locator('.resolution-lab[data-mode="images"]');await images.getByRole('combobox',{name:'切换算例',exact:true}).selectOption('prompt-H01');
    await images.screenshot({path:'output/playwright/resolution-v1/images-mobile-final.png'});
    await mapping.getByRole('button',{name:'转录与字段归属',exact:true}).click();
    await mapping.getByRole('combobox',{name:'选择字段算例',exact:true}).selectOption('C04');
    await mapping.screenshot({path:'output/playwright/resolution-v1/mapping-mobile-final.png'});
    await page.setViewportSize({width:1440,height:1800});await settle();
    await positions.screenshot({path:'output/playwright/resolution-v1/positions-desktop-final.png'});
    const labels=page.locator('.resolution-lab[data-mode="labels"]');await labels.getByRole('combobox',{name:'切换算例',exact:true}).selectOption('labels-H01');
    await labels.getByRole('combobox',{name:'监督策略',exact:true}).selectOption('all_assistants');
    await page.getByRole('switch',{name:'切换为深色',exact:true}).click();await settle();
    await labels.screenshot({path:'output/playwright/resolution-v1/labels-dark-final.png'});
    await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();await settle();
    await page.setViewportSize({width:1440,height:1000});await settle();
    await page.getByRole('button',{name:/阅读进度/}).press('Enter');await page.waitForFunction(()=>scrollY<5);
    const final=await page.evaluate(()=>({url:location.href,root:[document.documentElement.clientWidth,document.documentElement.scrollWidth],
      theme:document.documentElement.classList.contains('dark')?'dark':'light',font:getComputedStyle(document.querySelector('.vp-doc p')).fontSize,scrollY}));
    states.push({final});check('restored_default_theme_font',[final.theme,final.font],['light',oldFont+'px']);
    check('favorite_clean',await page.getByRole('button',{name:'收藏本篇',exact:true}).getAttribute('aria-pressed'),'false');
    return {status:checks.every(c=>c.passed)?'passed':'failed',checks,states,tableSize};
  } catch(error){return {status:'error',checks,states,error:String(error)}}
}
