(() => ({
  url: location.href, hash: location.hash, scrollY: window.scrollY,
  favoriteButtons: [...document.querySelectorAll('button')].map(b => b.textContent.trim()).filter(t => t.includes('收藏')),
  favorites: JSON.parse(localStorage.getItem('llm0-favorites-v1') || '[]'),
  bookmark: JSON.parse(localStorage.getItem('llm0-reading-bookmark:' + location.pathname + location.search) || 'null'),
}))()
