async (page) => {
  const checks = [], measurements = [];
  const check = (name, actual, expected) => checks.push({ name, passed: JSON.stringify(actual) === JSON.stringify(expected), actual, expected });
  try {
    await page.reload();
    await page.locator('.resolution-lab').last().waitFor();
    const detail = page.locator('.resolution-lab[data-mode="detail"]');
    await detail.getByRole('combobox', { name: '处理路线', exact: true }).selectOption('original');
    await detail.getByRole('combobox', { name: '小字显示倍数', exact: true }).selectOption('12');
    const geometry = page.locator('.resolution-lab[data-mode="geometry"]');
    await geometry.getByRole('combobox', { name: '切换算例', exact: true }).selectOption('I01');
    const positions = page.locator('.resolution-lab[data-mode="positions"]');
    await positions.getByRole('combobox', { name: '切换算例', exact: true }).selectOption('S02');
    const images = page.locator('.resolution-lab[data-mode="images"]');
    await images.getByRole('combobox', { name: '切换算例', exact: true }).selectOption('prompt-H01');
    const labels = page.locator('.resolution-lab[data-mode="labels"]');
    await labels.getByRole('combobox', { name: '切换算例', exact: true }).selectOption('labels-H01');
    await labels.getByRole('combobox', { name: '监督策略', exact: true }).selectOption('all_assistants');
    const answers = page.locator('.vp-doc details').filter({ has: page.locator('summary', { hasText: /^查看解答$/ }) });
    for (let i = 0; i < await answers.count(); i++) if (await answers.nth(i).getAttribute('open') === null) await answers.nth(i).locator('summary').click();
    for (const [width, height] of [[1440,1000],[390,844],[320,844]]) {
      await page.setViewportSize({ width, height });
      const metrics = await page.evaluate(() => ({
        viewport: [innerWidth,innerHeight], root: [document.documentElement.clientWidth,document.documentElement.scrollWidth],
        widgets: [...document.querySelectorAll('.resolution-lab')].map(el => ({ mode:el.dataset.mode,client:el.clientWidth,scroll:el.scrollWidth })),
        math: [...document.querySelectorAll('.katex')].map(el => {const r=el.getBoundingClientRect();return [r.width,r.height]}),
        imageRadius: [...document.querySelectorAll('.resolution-lab img')].map(el=>getComputedStyle(el).borderRadius),
        overflow: [...document.querySelectorAll('.vp-doc [tabindex="0"]')].map((el,i)=>({i,width:el.clientWidth,scroll:el.scrollWidth,label:el.getAttribute('aria-label')})).filter(x=>x.scroll>x.width+2),
      }));
      measurements.push(metrics);
      check(width+'-root-no-horizontal-overflow',metrics.root[1]<=metrics.root[0],true);
      check(width+'-widgets-no-horizontal-overflow',metrics.widgets.every(x=>x.scroll<=x.client),true);
      check(width+'-all-math-positive',metrics.math.length===59&&metrics.math.every(([w,h])=>w>0&&h>0),true);
      check(width+'-experimental-images-square-corners',metrics.imageRadius.every(x=>x==='0px'),true);
      for (const item of metrics.overflow) {
        const region=page.locator('.vp-doc [tabindex="0"]').nth(item.i);
        await region.focus();
        const before=await region.evaluate(el=>el.scrollLeft);
        const direction=before>0?'ArrowLeft':'ArrowRight';
        await region.press(direction);
        const handle=await region.elementHandle();
        await page.waitForFunction(({el,before})=>el.scrollLeft!==before,{el:handle,before},{timeout:2000,polling:40});
        const after=await region.evaluate(el=>el.scrollLeft);
        check(width+'-keyboard-scroll-'+item.i,direction==='ArrowRight'?after>before:after<before,true);
      }
    }
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    const font=page.getByRole('slider',{name:/^字号/});
    const oldFont=await font.inputValue();
    await font.press('End');
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    const large=await page.evaluate(()=>({font:getComputedStyle(document.querySelector('.vp-doc p')).fontSize,
      root:[document.documentElement.clientWidth,document.documentElement.scrollWidth],
      offenders:[...document.querySelectorAll('.vp-doc p,.vp-doc li,.vp-doc h2,.vp-doc h3')].filter(el=>el.scrollWidth>el.clientWidth+2).map(el=>({tag:el.tagName,text:el.textContent.slice(0,90),client:el.clientWidth,scroll:el.scrollWidth}))}));
    measurements.push({largeFont:large});
    check('320-largest-font-root',large.root[1]<=large.root[0],true);
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    const now=Number(await font.inputValue());
    for(let i=now;i>Number(oldFont);i--)await font.press('ArrowLeft');
    check('font-restored-after-narrow-test',await font.inputValue(),oldFont);
    await page.getByRole('button',{name:'阅读设置',exact:true}).click();
    await page.setViewportSize({width:1440,height:1800});
    await detail.getByRole('combobox',{name:'处理路线',exact:true}).selectOption('dynamic-budget');
    await detail.getByRole('combobox',{name:'小字显示倍数',exact:true}).selectOption('6');
    for(const mode of ['detail','mapping','labels'])await page.locator(`.resolution-lab[data-mode="${mode}"]`).screenshot({path:`output/playwright/resolution-v1/${mode}-desktop-v2.png`});
    await page.setViewportSize({width:390,height:1800});
    await images.screenshot({path:'output/playwright/resolution-v1/images-mobile-390.png'});
    await detail.screenshot({path:'output/playwright/resolution-v1/detail-mobile-390.png'});
    await page.setViewportSize({width:1440,height:1800});
    await page.getByRole('switch',{name:'切换为深色',exact:true}).click();
    await labels.screenshot({path:'output/playwright/resolution-v1/labels-dark-v2.png'});
    await page.getByRole('switch',{name:'切换为浅色',exact:true}).click();
    await page.setViewportSize({width:1440,height:1000});
    check('light-mode-restored',await page.locator('html').evaluate(el=>el.classList.contains('dark')),false);
    return {status:checks.every(c=>c.passed)?'passed':'failed',checks,measurements,
      screenshotNote:'Component captures use a taller viewport at the same width so the sticky site header does not obscure a stitched component screenshot.'};
  } catch(error){return {status:'error',checks,measurements,error:String(error)}}
}
