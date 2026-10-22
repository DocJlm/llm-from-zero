async page => {
 const reference={
  "distributions": [
    {
      "id": "overlap",
      "pText": "0.5, 0.3, 0.2",
      "qText": "0.2, 0.5, 0.3",
      "p": [
        0.5,
        0.3,
        0.2
      ],
      "q": [
        0.2,
        0.5,
        0.3
      ],
      "joint": [
        0.2,
        0.3,
        0.2
      ],
      "residualMass": [
        0.3,
        0.0,
        0.0
      ],
      "residual": [
        1.0,
        0.0,
        0.0
      ],
      "output": [
        0.5,
        0.3,
        0.2
      ],
      "rs": 0.7,
      "to": 0.3,
      "tv": 0.3,
      "entropy": 1.0296530140645737
    },
    {
      "id": "uniform",
      "pText": "0.333333333333, 0.333333333333, 0.333333333334",
      "qText": "0.333333333333, 0.333333333333, 0.333333333334",
      "p": [
        0.333333333333,
        0.333333333333,
        0.333333333334
      ],
      "q": [
        0.333333333333,
        0.333333333333,
        0.333333333334
      ],
      "joint": [
        0.333333333333,
        0.333333333333,
        0.333333333334
      ],
      "residualMass": [
        0.0,
        0.0,
        0.0
      ],
      "residual": null,
      "output": [
        0.333333333333,
        0.333333333333,
        0.333333333334
      ],
      "rs": 1.0,
      "to": 0.333333333334,
      "tv": 0.0,
      "entropy": 1.0986122886681096
    },
    {
      "id": "worse",
      "pText": "0.9, 0.05, 0.05",
      "qText": "0.34, 0.33, 0.33",
      "p": [
        0.9,
        0.05,
        0.05
      ],
      "q": [
        0.34,
        0.33,
        0.33
      ],
      "joint": [
        0.34,
        0.05,
        0.05
      ],
      "residualMass": [
        0.56,
        0.0,
        0.0
      ],
      "residual": [
        1.0,
        0.0,
        0.0
      ],
      "output": [
        0.9,
        0.05,
        0.05
      ],
      "rs": 0.44,
      "to": 0.9,
      "tv": 0.56,
      "entropy": 0.39439769144744274
    },
    {
      "id": "zero",
      "pText": "0.5, 0.5, 0",
      "qText": "0, 0, 1",
      "p": [
        0.5,
        0.5,
        0.0
      ],
      "q": [
        0.0,
        0.0,
        1.0
      ],
      "joint": [
        0.0,
        0.0,
        0.0
      ],
      "residualMass": [
        0.5,
        0.5,
        0.0
      ],
      "residual": [
        0.5,
        0.5,
        0.0
      ],
      "output": [
        0.5,
        0.5,
        0.0
      ],
      "rs": 0.0,
      "to": 0.0,
      "tv": 1.0,
      "entropy": 0.6931471805599453
    },
    {
      "id": "certain",
      "pText": "1, 0, 0",
      "qText": "1, 0, 0",
      "p": [
        1.0,
        0.0,
        0.0
      ],
      "q": [
        1.0,
        0.0,
        0.0
      ],
      "joint": [
        1.0,
        0.0,
        0.0
      ],
      "residualMass": [
        0.0,
        0.0,
        0.0
      ],
      "residual": null,
      "output": [
        1.0,
        0.0,
        0.0
      ],
      "rs": 1.0,
      "to": 1.0,
      "tv": 0.0,
      "entropy": -0.0
    },
    {
      "id": "tiny",
      "pText": "0.5000000000001,0.4999999999999,0",
      "qText": "0.5,0.5,0",
      "p": [
        0.5000000000001,
        0.4999999999999,
        0.0
      ],
      "q": [
        0.5,
        0.5,
        0.0
      ],
      "joint": [
        0.5,
        0.4999999999999,
        0.0
      ],
      "residualMass": [
        1e-13,
        0.0,
        0.0
      ],
      "residual": [
        1.0,
        0.0,
        0.0
      ],
      "output": [
        0.5000000000001,
        0.4999999999999,
        0.0
      ],
      "rs": 0.9999999999999,
      "to": 0.5000000000001,
      "tv": 1e-13,
      "entropy": 0.6931471805599453
    }
  ],
  "chains": [
    {
      "oldBonus": false,
      "actual": [
        0.135,
        0.54,
        0.09,
        0.135,
        0.054,
        0.036,
        0.008,
        0.002
      ],
      "expected": [
        0.135,
        0.54,
        0.09,
        0.135,
        0.054,
        0.036,
        0.008,
        0.002
      ],
      "maxError": 0.0
    },
    {
      "oldBonus": true,
      "actual": [
        0.34125,
        0.33375,
        0.13375,
        0.09125,
        0.057,
        0.033,
        0.009,
        0.001
      ],
      "expected": [
        0.135,
        0.54,
        0.09,
        0.135,
        0.054,
        0.036,
        0.008,
        0.002
      ],
      "maxError": 0.20625
    }
  ],
  "index": [
    {
      "pattern": "FFFFFFFF",
      "rows": [
        {
          "layer": 0,
          "anchor": 0,
          "indices": [
            0,
            1
          ],
          "own": [
            0,
            1
          ],
          "baseline": 0.401312339887548,
          "actual": 0.401312339887548
        },
        {
          "layer": 1,
          "anchor": 1,
          "indices": [
            0,
            1
          ],
          "own": [
            0,
            1
          ],
          "baseline": 0.425557483188341,
          "actual": 0.425557483188341
        },
        {
          "layer": 2,
          "anchor": 2,
          "indices": [
            2,
            3
          ],
          "own": [
            2,
            3
          ],
          "baseline": 0.9369689186773865,
          "actual": 0.9369689186773865
        },
        {
          "layer": 3,
          "anchor": 3,
          "indices": [
            2,
            3
          ],
          "own": [
            2,
            3
          ],
          "baseline": 1.1328485078750121,
          "actual": 1.1328485078750121
        },
        {
          "layer": 4,
          "anchor": 4,
          "indices": [
            0,
            3
          ],
          "own": [
            0,
            3
          ],
          "baseline": 1.598687660112452,
          "actual": 1.598687660112452
        },
        {
          "layer": 5,
          "anchor": 5,
          "indices": [
            0,
            3
          ],
          "own": [
            0,
            3
          ],
          "baseline": 1.6224593312018545,
          "actual": 1.6224593312018545
        },
        {
          "layer": 6,
          "anchor": 6,
          "indices": [
            1,
            2
          ],
          "own": [
            1,
            2
          ],
          "baseline": -0.2689414213699951,
          "actual": -0.2689414213699951
        },
        {
          "layer": 7,
          "anchor": 7,
          "indices": [
            1,
            2
          ],
          "own": [
            1,
            2
          ],
          "baseline": -0.2497398944048824,
          "actual": -0.2497398944048824
        }
      ]
    },
    {
      "pattern": "FFSSFSFS",
      "rows": [
        {
          "layer": 0,
          "anchor": 0,
          "indices": [
            0,
            1
          ],
          "own": [
            0,
            1
          ],
          "baseline": 0.401312339887548,
          "actual": 0.401312339887548
        },
        {
          "layer": 1,
          "anchor": 1,
          "indices": [
            0,
            1
          ],
          "own": [
            0,
            1
          ],
          "baseline": 0.425557483188341,
          "actual": 0.425557483188341
        },
        {
          "layer": 2,
          "anchor": 1,
          "indices": [
            0,
            1
          ],
          "own": [
            2,
            3
          ],
          "baseline": 0.9369689186773865,
          "actual": 0.4501660026875221
        },
        {
          "layer": 3,
          "anchor": 1,
          "indices": [
            0,
            1
          ],
          "own": [
            2,
            3
          ],
          "baseline": 1.1328485078750121,
          "actual": 0.47502081252106004
        },
        {
          "layer": 4,
          "anchor": 4,
          "indices": [
            0,
            3
          ],
          "own": [
            0,
            3
          ],
          "baseline": 1.598687660112452,
          "actual": 1.598687660112452
        },
        {
          "layer": 5,
          "anchor": 4,
          "indices": [
            0,
            3
          ],
          "own": [
            0,
            3
          ],
          "baseline": 1.6224593312018545,
          "actual": 1.6224593312018545
        },
        {
          "layer": 6,
          "anchor": 6,
          "indices": [
            1,
            2
          ],
          "own": [
            1,
            2
          ],
          "baseline": -0.2689414213699951,
          "actual": -0.2689414213699951
        },
        {
          "layer": 7,
          "anchor": 6,
          "indices": [
            1,
            2
          ],
          "own": [
            1,
            2
          ],
          "baseline": -0.2497398944048824,
          "actual": -0.2497398944048824
        }
      ]
    },
    {
      "pattern": "FSFSFSFS",
      "rows": [
        {
          "layer": 0,
          "anchor": 0,
          "indices": [
            0,
            1
          ],
          "own": [
            0,
            1
          ],
          "baseline": 0.401312339887548,
          "actual": 0.401312339887548
        },
        {
          "layer": 1,
          "anchor": 0,
          "indices": [
            0,
            1
          ],
          "own": [
            0,
            1
          ],
          "baseline": 0.425557483188341,
          "actual": 0.425557483188341
        },
        {
          "layer": 2,
          "anchor": 2,
          "indices": [
            2,
            3
          ],
          "own": [
            2,
            3
          ],
          "baseline": 0.9369689186773865,
          "actual": 0.9369689186773865
        },
        {
          "layer": 3,
          "anchor": 2,
          "indices": [
            2,
            3
          ],
          "own": [
            2,
            3
          ],
          "baseline": 1.1328485078750121,
          "actual": 1.1328485078750121
        },
        {
          "layer": 4,
          "anchor": 4,
          "indices": [
            0,
            3
          ],
          "own": [
            0,
            3
          ],
          "baseline": 1.598687660112452,
          "actual": 1.598687660112452
        },
        {
          "layer": 5,
          "anchor": 4,
          "indices": [
            0,
            3
          ],
          "own": [
            0,
            3
          ],
          "baseline": 1.6224593312018545,
          "actual": 1.6224593312018545
        },
        {
          "layer": 6,
          "anchor": 6,
          "indices": [
            1,
            2
          ],
          "own": [
            1,
            2
          ],
          "baseline": -0.2689414213699951,
          "actual": -0.2689414213699951
        },
        {
          "layer": 7,
          "anchor": 6,
          "indices": [
            1,
            2
          ],
          "own": [
            1,
            2
          ],
          "baseline": -0.2497398944048824,
          "actual": -0.2497398944048824
        }
      ]
    },
    {
      "pattern": "FSSSFSSS",
      "rows": [
        {
          "layer": 0,
          "anchor": 0,
          "indices": [
            0,
            1
          ],
          "own": [
            0,
            1
          ],
          "baseline": 0.401312339887548,
          "actual": 0.401312339887548
        },
        {
          "layer": 1,
          "anchor": 0,
          "indices": [
            0,
            1
          ],
          "own": [
            0,
            1
          ],
          "baseline": 0.425557483188341,
          "actual": 0.425557483188341
        },
        {
          "layer": 2,
          "anchor": 0,
          "indices": [
            0,
            1
          ],
          "own": [
            2,
            3
          ],
          "baseline": 0.9369689186773865,
          "actual": 0.4501660026875221
        },
        {
          "layer": 3,
          "anchor": 0,
          "indices": [
            0,
            1
          ],
          "own": [
            2,
            3
          ],
          "baseline": 1.1328485078750121,
          "actual": 0.47502081252106004
        },
        {
          "layer": 4,
          "anchor": 4,
          "indices": [
            0,
            3
          ],
          "own": [
            0,
            3
          ],
          "baseline": 1.598687660112452,
          "actual": 1.598687660112452
        },
        {
          "layer": 5,
          "anchor": 4,
          "indices": [
            0,
            3
          ],
          "own": [
            0,
            3
          ],
          "baseline": 1.6224593312018545,
          "actual": 1.6224593312018545
        },
        {
          "layer": 6,
          "anchor": 4,
          "indices": [
            0,
            3
          ],
          "own": [
            1,
            2
          ],
          "baseline": -0.2689414213699951,
          "actual": 1.6456563062257954
        },
        {
          "layer": 7,
          "anchor": 4,
          "indices": [
            0,
            3
          ],
          "own": [
            1,
            2
          ],
          "baseline": -0.2497398944048824,
          "actual": 1.6681877721681662
        }
      ]
    }
  ],
  "reference_method": "Fraction mass enumeration from original Lab132 and independent CPU scalar attention; no new backward or model run"
},screenshots=[],states=[];let numbers=0,conditions=0
 const base='http://127.0.0.1:4198/llm-from-zero'
 async function num(locator,want){const value=Number(await locator.innerText());if(!Number.isFinite(value)||Math.abs(value-want)>0.00000051)throw new Error('numeric '+value+' != '+want);numbers++}
 async function text(locator,want){if((await locator.innerText())!==want)throw new Error('text mismatch '+want);conditions++}
 async function layout(width,height,dark=false){await page.setViewportSize({width,height});await page.emulateMedia({colorScheme:dark?'dark':'light'});await page.waitForFunction(d=>document.documentElement.classList.contains('dark')===d,dark)}
 async function shot(name,target){await page.mouse.move(1,1);await target.evaluate(el=>scrollTo({top:el.getBoundingClientRect().top+scrollY-100,behavior:'instant'}));await page.waitForFunction(()=>document.getAnimations().filter(a=>Number.isFinite(a.effect?.getTiming().iterations)).every(a=>a.playState!=='running'));const path='output/playwright/glm-next-formal/final-v2/'+name+'.png';await page.screenshot({path});screenshots.push(path);if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+1))throw new Error('document overflow '+name)}
 await page.goto(base+'/zh-cn/models/glm51-glm52');await layout(1365,1000)
 const index=page.locator('[data-index-reuse]')
 for(const s of reference.index){
  await index.locator('[data-pattern="full"]').click()
  for(let i=1;i<8;i++)if(s.pattern[i]==='S')await index.getByRole('button',{name:'第'+(i+1)+'层：计算索引',exact:true}).click()
  await num(index.locator('[data-value="full"]'),[...s.pattern].filter(x=>x==='F').length)
  await num(index.locator('[data-value="changed"]'),s.rows.filter(r=>Math.abs(r.actual-r.baseline)>1e-12).length)
  await num(index.locator('[data-value="max-error"]'),Math.max(...s.rows.map(r=>Math.abs(r.actual-r.baseline))))
  for(const r of s.rows){const row=index.locator('[data-layer="'+r.layer+'"]');await text(row.locator('[data-col="anchor"]'),'第'+(r.anchor+1)+'层');await text(row.locator('[data-col="indices"]'),'['+r.indices.join(', ')+']');await num(row.locator('[data-col="baseline"]'),r.baseline);await num(row.locator('[data-col="actual"]'),r.actual)}
  states.push({mode:'index',pattern:s.pattern})
 }
 if(!await index.getByRole('button',{name:'第1层：计算索引',exact:true}).isDisabled())throw new Error('first layer editable')
 if(!await index.locator('.index-scroll').evaluate(el=>el.scrollWidth<=el.clientWidth+1))throw new Error('desktop index table overflow');conditions++;
 await index.locator('[data-pattern="half"]').click();await shot('index-desktop-paired',index)
 await index.locator('[data-pattern="quarter"]').click();await layout(390,844);await shot('index-390-quarter',index)
 const region=index.getByRole('region');await region.evaluate(el=>el.scrollLeft=0);await region.focus();await region.press('ArrowRight');await page.waitForFunction(()=>document.querySelector('.index-scroll').scrollLeft>0);conditions++
 await region.evaluate(el=>el.scrollLeft=el.scrollWidth);await shot('index-390-table-right',region)
 await layout(320,780,true);await shot('index-320-dark',index.locator('.index-condition'));await layout(1365,1000)
 for(const [kind,path] of [['paper','/zh-cn/papers/bebop'],['lab','/zh-cn/labs/bebop-rejection']]){
  await page.goto(base+path);await layout(1365,1000)
  const root=page.locator('[data-rs-mode="distribution"]')
  for(const s of reference.distributions){
   if(s.id!=='tiny')await root.locator('[data-preset="'+s.id+'"]').click()
   else{await root.getByLabel('目标分布 p',{exact:true}).fill(s.pText);await root.getByLabel('草稿分布 q',{exact:true}).fill(s.qText)}
   if(await root.getByRole('alert').count())throw new Error('valid rejected '+s.id)
   for(const k of ['rs','to','tv','entropy'])await num(root.locator('[data-value="'+k+'"]'),s[k])
   for(let i=0;i<3;i++){const row=root.locator('[data-symbol="'+['A','B','C'][i]+'"]');for(const k of ['p','q','joint','residualMass','output'])await num(row.locator('[data-col="'+k+'"]'),s[k][i])}
   const message=await root.locator('[data-value="residual"]').innerText()
   if(s.residual? !message.includes('条件分布'):!message.includes('没有拒绝分支'))throw new Error('residual branch '+s.id)
   conditions++;states.push({page:kind,mode:'distribution',preset:s.id})
  }
  for(const bad of ['0.2,0.2,0.2','NaN,0,1','0.5,,0.5']){
   await root.getByLabel('目标分布 p',{exact:true}).fill(bad);await root.getByRole('alert').waitFor()
   if(await root.getByLabel('目标分布 p',{exact:true}).getAttribute('aria-invalid')!=='true'||await root.getByLabel('草稿分布 q',{exact:true}).getAttribute('aria-invalid')!=='false')throw new Error('per-field invalid state');conditions++;
   if(await root.locator('[data-value="rs"]').count())throw new Error('stale result visible')
   conditions++;states.push({page:kind,mode:'invalid',input:bad})
  }
  await shot(kind+'-distribution-invalid',root)
  await root.getByRole('button',{name:'恢复初始例子',exact:true}).click();if(!await root.locator('.rs-scroll').evaluate(el=>el.scrollWidth<=el.clientWidth+1))throw new Error('desktop probability table overflow');conditions++;await shot(kind+'-distribution-desktop',root)
  await layout(390,844);await shot(kind+'-distribution-390',root)
  const region=root.getByRole('region');await region.evaluate(el=>el.scrollLeft=el.scrollWidth);await shot(kind+'-distribution-390-right',region)
  await layout(320,780,true);await shot(kind+'-distribution-320-dark',root.locator('[data-value="residual"]'))
  await layout(1365,1000)
  const chain=page.locator('[data-rs-mode="chain"]')
  for(const s of reference.chains)for(const wrongAverage of [false,true]){
   await chain.getByLabel('故意使用未筛选前缀的平均接受率',{exact:true}).setChecked(wrongAverage)
   await chain.getByLabel('故意把额外token移回前一位置',{exact:true}).setChecked(s.oldBonus)
   await num(chain.locator('[data-value="second"]'),wrongAverage?.6:13/15);await num(chain.locator('[data-value="mean"]'),wrongAverage?.96:1.12);await num(chain.locator('[data-value="block"]'),2.12)
   for(let i=0;i<8;i++){const row=chain.locator('[data-sequence="'+i.toString(2).padStart(3,'0')+'"]');await num(row.locator('[data-col="expected"]'),s.expected[i]);await num(row.locator('[data-col="actual"]'),s.actual[i]);await num(row.locator('[data-col="error"]'),Math.abs(s.actual[i]-s.expected[i]))}
   await num(chain.locator('[data-value="max-error"]'),s.maxError)
   if(!(await chain.locator('[data-value="average-condition"]').innerText()).includes(wrongAverage?'忽略了前缀':'两步一起通过'))throw new Error('average message')
   if(!(await chain.locator('[data-value="bonus-condition"]').innerText()).includes(s.oldBonus?'不再是目标分布':'恢复目标概率'))throw new Error('bonus message')
   conditions+=2;states.push({page:kind,mode:'chain',oldBonus:s.oldBonus,wrongAverage})
  }
  await shot(kind+'-chain-wrong-desktop',chain)
  await layout(390,844);await shot(kind+'-chain-390',chain)
  await layout(320,780,true);await shot(kind+'-chain-320-dark',chain.locator('[data-value="bonus-condition"]'))
  await layout(1365,1000);await chain.getByRole('button',{name:'恢复初始例子',exact:true}).click()
  await num(chain.locator('[data-value="mean"]'),1.12);await num(chain.locator('[data-value="max-error"]'),0)
 }
 return {passed:true,states,numeric_checks:numbers,condition_checks:conditions,screenshots,scope:'three components across model/paper/lab; invalid inputs, reset and mobile table keyboard scroll'}
}
