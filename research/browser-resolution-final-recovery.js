async (page) => {
  const checks=[],states=[];
  const check=(name,actual,expected)=>checks.push({name,passed:JSON.stringify(actual)===JSON.stringify(expected),actual,expected});
  const settle=()=>page.evaluate(async()=>{await Promise.allSettled(document.getAnimations().filter(a=>a.effect?.getComputedTiming().iterations!==Infinity).map(a=>a.finished))});
  try {
    const answer=page.locator('.vp-doc details').filter({has:page.locator('summary',{hasText:/^查看解答$/})}).nth(2);
    const equation=answer.getByRole('group',{name:'公式，较宽时可左右滚动',exact:true});
    check('actual_formula_accessible_group',await equation.count(),1);
    await equation.focus();const before=await equation.evaluate(el=>el.scrollLeft);await equation.press('ArrowRight');
    await page.waitForFunction(({el,before})=>el.scrollLeft>before,{el:await equation.elementHandle(),before},{timeout:2000,polling:40});
    const size=await equation.evaluate(el=>({width:el.clientWidth,scrollWidth:el.scrollWidth,scrollLeft:el.scrollLeft}));
    check('largest_font_formula_keyboard_scroll',size.scrollLeft>before,true);
    await page.setViewportSize({width:320,height:1800});await settle();
    await answer.screenshot({path:'output/playwright/resolution-v1/answer-large-font-320-final.png'});
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    const font=page.getByRole('slider',{name:/^字号/});
    for(let i=Number(await font.inputValue());i>17;i--)await font.press('ArrowLeft');
    check('font_restored',await font.inputValue(),'17');
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    await page.setViewportSize({width:390,height:1800});await settle();
    const images=page.locator('.resolution-lab[data-mode="images"]');
    await images.getByRole('combobox',{name:'切换算例',exact:true}).selectOption('prompt-H01');
    await images.screenshot({path:'output/playwright/resolution-v1/images-mobile-final.png'});
    const mapping=page.locator('.resolution-lab[data-mode="mapping"]');
    await mapping.getByRole('button',{name:'转录与字段归属',exact:true}).click();
    await mapping.getByRole('combobox',{name:'选择字段算例',exact:true}).selectOption('C04');
    await mapping.screenshot({path:'output/playwright/resolution-v1/mapping-mobile-final.png'});
    const mobile=await page.evaluate(()=>({root:[document.documentElement.clientWidth,document.documentElement.scrollWidth],
      sidebar:{x:document.querySelector('.VPSidebar').getBoundingClientRect().x,opacity:getComputedStyle(document.querySelector('.VPSidebar')).opacity}}));
    states.push({mobile});check('settled_mobile_sidebar_not_overlaying',mobile.sidebar.x<0&&mobile.sidebar.opacity==='0',true);
    await page.setViewportSize({width:1440,height:1800});await settle();
    const positions=page.locator('.resolution-lab[data-mode="positions"]');await positions.getByRole('combobox',{name:'切换算例',exact:true}).selectOption('S02');
    await positions.screenshot({path:'output/playwright/resolution-v1/positions-desktop-final.png'});
    const labels=page.locator('.resolution-lab[data-mode="labels"]');await labels.getByRole('combobox',{name:'切换算例',exact:true}).selectOption('labels-H01');
    await labels.getByRole('combobox',{name:'监督策略',exact:true}).selectOption('all_assistants');
    await page.getByRole('switch',{name:'切换为深色',exact:true}).click();await settle();
    await labels.screenshot({path:'output/playwright/resolution-v1/labels-dark-final.png'});
    await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();await settle();
    await page.setViewportSize({width:1440,height:1000});await settle();
    await page.getByRole('button',{name:/阅读进度/}).press('Enter');await page.waitForFunction(()=>scrollY<5);
    const final=await page.evaluate(()=>({url:location.href,root:[document.documentElement.clientWidth,document.documentElement.scrollWidth],
      theme:document.documentElement.classList.contains('dark')?'dark':'light',font:getComputedStyle(document.querySelector('.vp-doc p')).fontSize,scrollY,
      widgets:document.querySelectorAll('.resolution-lab').length,formulaCount:document.querySelectorAll('.katex').length,mathErrors:document.querySelectorAll('.katex-error').length}));
    states.push({final});check('restored_default_theme_font',[final.theme,final.font],['light','17px']);
    check('final_page_content',[final.widgets,final.formulaCount,final.mathErrors],[7,59,0]);
    check('favorite_clean',await page.getByRole('button',{name:'收藏本篇',exact:true}).getAttribute('aria-pressed'),'false');
    return {status:checks.every(c=>c.passed)?'passed':'failed',checks,states,size,correction:'Display math has role=group; the failed region selector was a test assumption, not a missing scroll control.'};
  } catch(error){return {status:'error',checks,states,error:String(error)}}
}
