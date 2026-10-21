async page => await page.getByRole('option').getByRole('link').evaluateAll(links=>links.map(a=>a.getAttribute('href')))
