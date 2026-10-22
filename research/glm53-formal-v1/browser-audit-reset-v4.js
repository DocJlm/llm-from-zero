async page => {
 if(!page.__glm53Audit?.started)throw new Error('Original audit handlers are not confirmed on this page')
 page.__glm53Audit={started:new Date().toISOString(),phase:'final build-v4 targeted corrections',errors:[],console:[],responses:[],failedRequests:[],interactions:[],articles:[],downloads:[]}
 return {started:page.__glm53Audit.started,phase:page.__glm53Audit.phase,reuses_existing_event_handlers:true}
}
