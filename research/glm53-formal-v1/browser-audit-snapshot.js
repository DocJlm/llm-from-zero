async page => ({started:page.__glm53Audit.started,errors:page.__glm53Audit.errors,console:page.__glm53Audit.console,
 responseCount:page.__glm53Audit.responses.length,badResponses:page.__glm53Audit.responses.filter(r=>r.status>=400),
 failedRequests:page.__glm53Audit.failedRequests,interactionRuns:page.__glm53Audit.interactions.map(x=>({kind:x.kind,states:x.states,numeric_values_checked:x.numeric_values_checked}))})
