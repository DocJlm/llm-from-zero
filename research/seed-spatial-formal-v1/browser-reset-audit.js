async page => {
 const previous=page.__seedSpatialAudit;
 page.__seedSpatialAudit={errors:[],consoleErrors:[],consoleWarnings:[],failedRequests:[]};
 return {previous,reason:'Exclude overlapping reader-v1 and detail-shots-v1 attempts; their terminal outcomes are preserved. Existing event listeners retained once.'};
}
