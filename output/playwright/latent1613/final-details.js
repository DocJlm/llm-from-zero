async page => {
  const checks=[],pixels=[],w=m=>page.locator('[data-latent-mode="'+m+'"]');
  const assert=(ok,message)=>{if(!ok)throw Error(message)};
  const lum=rgb=>rgb.map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0);
  const parse=s=>s.match(/[\d.]+/g).slice(0,3).map(Number);
  const ratio=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
  try{
    await page.reload();await w('collision').waitFor();
    const slider=w('collision').getByRole('slider',{name:/解码输出/});await slider.press('Home');
    for(let i=0;i<=10;i++){
      const colors=await w('collision').locator('.pixels span').evaluateAll(nodes=>nodes.map(e=>({text:e.textContent,color:getComputedStyle(e).color,bg:getComputedStyle(e).backgroundColor})));
      for(const c of colors){c.contrast=ratio(parse(c.color),parse(c.bg));assert(c.contrast>=4.5,'pixel contrast '+JSON.stringify(c))}
      pixels.push({value:await slider.inputValue(),colors});
      for(let j=0;j<10&&i<10;j++)await slider.press('ArrowRight');
    }
    checks.push('pixel labels meet 4.5 contrast at eleven real slider positions and fixed input tiles');
    const light=await w('size').evaluate(e=>({ink:getComputedStyle(e).getPropertyValue('--ink').trim(),bg:getComputedStyle(e).backgroundColor}));
    const hex=s=>s.slice(1).match(/../g).map(x=>parseInt(x,16));
    const lightContrast=ratio(hex(light.ink),parse(light.bg));assert(lightContrast>=4.5,'small blue label contrast');checks.push('small blue labels contrast');
    await w('scale').getByRole('button',{name:'恢复本例',exact:true}).click();assert((await w('scale').locator('.note').textContent()).includes('恰好相同'),'unit scale explanation');
    await w('scale').getByRole('slider',{name:/潜尺度/}).press('End');assert((await w('scale').locator('.note').textContent()).includes('8'),'nonunit inverse explanation');checks.push('scale1 and scale4 explanations');
    await w('cost').getByRole('combobox',{name:'采样引导s',exact:true}).selectOption('1');assert((await w('cost').textContent()).includes('每步1路分支'),'single-branch explanation');
    await w('cost').getByRole('combobox',{name:'采样引导s',exact:true}).selectOption('3');assert((await w('cost').textContent()).includes('每步2路分支'),'two-branch explanation');checks.push('branch-dependent cost explanation');
    for(const m of ['collision','scale','cost'])await w(m).getByRole('button',{name:'恢复本例',exact:true}).click();
    assert(!page.latentQA.errors.length&&!page.latentQA.warnings.length&&!page.latentQA.failed.length,'runtime diagnostics');
    return {passed:true,checks,pixels,light,lightContrast,diagnostics:page.latentQA};
  }catch(error){return {passed:false,checks,pixels,error:String(error),diagnostics:page.latentQA};}
}
