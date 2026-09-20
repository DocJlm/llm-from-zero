(() => ({
  url: location.href, heading: document.querySelector('.vp-doc h1')?.textContent,
  searchOpen: !!document.querySelector('.VPLocalSearchBox'),
  overlay: !!document.querySelector('vite-error-overlay, .vite-error-overlay'),
  failedResourceStatuses: performance.getEntriesByType('resource').filter(e => e.responseStatus >= 400)
    .map(e => ({name: e.name, responseStatus: e.responseStatus})),
  resourceCount: performance.getEntriesByType('resource').length,
}))()
