async page => {
 const errors=page.__maxproofAudit.errors
 if(errors.length!==1||errors[0]!=="TypeError: Cannot read properties of null (reading 'getBoundingClientRect')")throw Error('Unexpected error set; inspect before classifying')
 page.__maxproofAudit.harnessErrors=errors.map(message=>({message,source:'pw-search-v1.js.txt',reason:'Acceptance callback dereferenced heading before SPA content mounted; exact failure preserved in pw-search.log'}))
 page.__maxproofAudit.errors=[]
 return {classified_as_harness:page.__maxproofAudit.harnessErrors,remaining_app_errors:page.__maxproofAudit.errors,console:page.__maxproofAudit.console}
}
