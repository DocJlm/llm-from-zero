async page => {
 if(page.__seedVisionDetailedAudit)throw Error('already attached');
 page.__seedVisionDetailedAudit={started:new Date().toISOString(),events:[]};
 page.on('console',m=>{if(['error','warning'].includes(m.type()))page.__seedVisionDetailedAudit.events.push({time:new Date().toISOString(),url:page.url(),type:m.type(),text:m.text(),location:m.location()})});
 return {attached:true,previousAudit:page.__seedVisionAudit};
}
