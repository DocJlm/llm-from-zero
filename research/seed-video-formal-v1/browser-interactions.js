async page => {
 const assert=(v,m)=>{if(!v)throw Error(m)},base='http://127.0.0.1:4227/llm-from-zero/zh-cn/',rows=[];
 const txt=async s=>(await page.locator(s).innerText()).trim();
 const range=async(s,n)=>{await page.locator(s).evaluate((e,v)=>{e.value=String(v);e.dispatchEvent(new Event('input',{bubbles:true}));},n);};
 let shapes=0,costs=0,timeline=0,ratings=0,overlaps=0;
 await page.goto(base+'papers/seedance');await page.locator('[data-causal-video]').waitFor();
 for(const f of [1,5,13,49,121,241])for(const shape of ['256x256','720x1280','1024x1024'])for(const bytes of [2,4]){
  await page.locator('[data-video-frames]').selectOption(String(f));await page.locator('[data-video-shape]').selectOption(shape);await page.locator('[data-video-bytes]').selectOption(String(bytes));
  const [h,w]=shape.split('x').map(Number),t=(f-1)/4+1,n=t*h*w/256;
  assert(await txt('[data-video-latent-frames]')===String(t),'latent time');assert(await txt('[data-video-tokens]')===n.toLocaleString('en-US'),'latent positions');
  assert(await txt('[data-video-mib]')===(n*48*bytes/2**20).toFixed(2)+' MiB','storage');shapes++;
 }
 for(const d of [1,2,4,8])for(const v of [1,2,4])for(const fixed of [0,20,100]){
  await page.locator('[data-video-dit]').selectOption(String(d));await page.locator('[data-video-vae]').selectOption(String(v));await range('[data-video-fixed]',fixed);
  const after=100/d+20/v+fixed,speed=(120+fixed)/after;
  assert((await txt('[data-video-speed]')).includes(speed.toFixed(2)),'whole cost');costs++;
 }
 await page.locator('[data-video-budget-reset]').click();assert(await page.locator('[data-video-frames]').inputValue()==='121','budget reset');
 await page.locator('[data-video-frames]').focus();await page.keyboard.press('Home');assert(await page.locator('[data-video-frames]').inputValue()==='1','select keyboard');
 await page.goto(base+'papers/seedance-audio-video');await page.locator('[data-av-timeline]').waitFor();
 for(const delay of [-400,0,250,400])for(let bits=0;bits<16;bits++){
  const swap=!!(bits&1),reverse=!!(bits&2),omit=!!(bits&4),correct=!!(bits&8);
  await range('[data-av-delay]',delay);
  for(const [selector,value] of [['swap',swap],['reverse',reverse],['omit',omit],['correct',correct]])await page.locator('[data-av-'+selector+']').setChecked(value);
  let timing=0,identity=0,joint=0;
  for(let i=0;i<3;i++){
   if(omit&&i===1)continue;
   const goodTime=Math.abs((reverse?2000-2000*i:0)+(correct?0:delay))<=80,goodID=!(swap&&i<2);
   timing+=Number(goodTime);identity+=Number(goodID);joint+=Number(goodTime&&goodID);
  }
  assert(await txt('[data-av-timing]')===timing+' / 3','timing '+bits);assert(await txt('[data-av-identity]')===identity+' / 3','identity '+bits);assert(await txt('[data-av-joint]')===joint+' / 3','joint '+bits);timeline++;
 }
 await page.locator('[data-av-reset]').click();await page.locator('[data-av-correct]').focus();await page.keyboard.press('Space');assert(await txt('[data-av-joint]')==='3 / 3','checkbox keyboard');
 await page.goto(base+'papers/seedance-evaluation');await page.locator('[data-video-evidence]').waitFor();
 for(const [value,mean,rates] of [['originalA','3.40',['100.00%','20.00%','20.00%']],['originalB','3.40',['70.00%','70.00%','0.00%']],['empty','无定义',['无定义','无定义','无定义']],['aesthetic15','3.19',['96.93%','21.78%','0.00%']],['aesthetic20','3.67',['96.32%','61.66%','9.20%']]]){
  await page.locator('[data-evidence-example]').selectOption(value);assert((await txt('[data-evidence-mean]')).includes(mean),'mean '+value);
  for(let i=0;i<3;i++)assert(await txt('[data-evidence-rate="'+i+'"]')===rates[i],'threshold '+value);ratings++;
 }
 for(let s=0;s<=10;s++){await range('[data-evidence-shift]',s);assert((await txt('[data-evidence-actual]')).includes((90-5*s).toFixed(2)+'%'),'overlap');overlaps++;}
 for(const profile of ['t2v','i2v']){
  await page.locator('[data-evidence-profile]').selectOption(profile);await page.locator('[data-evidence-population]').check();assert((await txt('[data-evidence-bounds]')).includes('条件界'),'conditional');await page.locator('[data-evidence-population]').uncheck();assert((await txt('[data-evidence-bounds]')).includes('不能计算'),'unknown denominator');
 }
 for(const n of [20,22]){await page.locator('[data-evidence-denominator]').selectOption(String(n));for(const [i,v] of [20,9,13,10].entries())assert(await txt('[data-evidence-support="'+i+'"]')===v+' / '+n,'support');}
 await page.locator('[data-evidence-reset]').focus();await page.keyboard.press('Enter');assert(await page.locator('[data-evidence-example]').inputValue()==='originalA'&&await page.locator('[data-evidence-profile]').inputValue()==='original','reset keyboard');
 return {passed:true,shape_cases:shapes,cost_cases:costs,timeline_cases:timeline,rating_examples:ratings,overlap_cases:overlaps,support_cells:8,keyboard_controls:3,audit:page.__seedVideoAudit};
}
