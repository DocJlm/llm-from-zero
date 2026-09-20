(() => ({
  readyState:document.readyState,
  scripts:[...document.querySelectorAll('script[src]')].map(e=>e.src),
  resources:performance.getEntriesByType('resource').filter(e=>e.name.startsWith('http')).map(e=>({name:e.name,type:e.initiatorType,status:e.responseStatus,transfer:e.transferSize})),
}))()
