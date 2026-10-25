async page => {
 const assert=(ok,m)=>{if(!ok)throw Error(m)},base='http://127.0.0.1:4215/llm-from-zero',root=page.locator('[data-persistent-world]'),states=[];
 await page.goto(base+'/zh-cn/labs/doorway-world');await root.locator('[data-control="world-variant"]').waitFor();
 const data=await (await page.request.get(base+'/labs/155-doorway-world/interactive/index.json')).json();
 for(const v of data.variants){
  await root.locator('[data-control="world-variant"]').selectOption(v.id);
  for(const view of data.views){
   await root.locator('[data-control="world-camera"]').selectOption(view.id);
   const urls=[data.truths[v.truth_branch].frames[view.id],v.frames[view.id]].map(p=>'/llm-from-zero'+p);
   await page.waitForFunction(urls=>{const imgs=[...document.querySelectorAll('[data-persistent-world] img')];return imgs.length===2&&imgs.every((im,i)=>im.getAttribute('src')===urls[i]&&im.complete&&im.naturalWidth===96&&!im.classList.contains('pending'))},urls);
   const current=v.score.images.views.find(x=>x.id===view.id).all.rgb_MAE.toFixed(4);
   assert((await root.locator('[data-value="world-current-rgb"]').innerText())===current,'current camera metric');
   assert((await root.locator('[data-value="world-joint"]').innerText())===(v.score.joint_success?'通过':'未通过'),'joint independent of selected camera');
   assert((await root.locator('[data-value="world-revisit"]').innerText())==='0','stored actual revisit');
   assert((await root.locator('[data-value="world-f1"]').innerText())===v.score.geometry_targets.F1.toFixed(4),'geometry');
   states.push({variant:v.id,camera:view.id,current_rgb:current,joint:v.score.joint_success,images:urls});
  }
 }
 await root.getByRole('button',{name:'恢复漏书架的入口例子',exact:true}).click();await root.getByRole('button',{name:'去侧面 C1',exact:true}).click();await root.getByRole('button',{name:'回到入口 C0',exact:true}).click();
 assert((await root.locator('[data-value="world-history"]').innerText())==='C0 → C1 → C0','revisit navigation');
 await root.locator('details summary').click();for(const [gate,value] of Object.entries(data.variants[2].score.gates))assert((await root.locator('[data-gate="'+gate+'"]').innerText())===(value?'通过':'未通过'),'gate '+gate);
 return {passed:true,asset_camera_states:states.length,all_gate_labels_checked:true,stable_wrong_world_revisit:true,states,errors:page.__worldAudit||null};
}
