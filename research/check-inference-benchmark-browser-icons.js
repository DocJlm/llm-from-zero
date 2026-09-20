(() => ({icons: [...document.querySelectorAll('link[rel*="icon"]')].map(e => ({rel: e.rel, href: e.href})),
  iconResources: performance.getEntriesByType('resource').filter(e => /favicon|\.ico/.test(e.name))
    .map(e => ({name: e.name, status: e.responseStatus, initiatorType: e.initiatorType}))}))()
