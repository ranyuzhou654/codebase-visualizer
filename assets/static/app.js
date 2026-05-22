// codebase-visualizer — site-wide search and interactions

(function() {
  // Detect path prefix from current URL depth
  const path = window.location.pathname;
  const segments = path.split('/').filter(s => s && !s.endsWith('.html'));
  // If we're under /modules/, /apis/, /flows/, /functions/, we're one level deep
  const depth = segments.some(s => ['modules', 'apis', 'flows', 'functions'].includes(s)) ? 1 : 0;
  const prefix = depth === 1 ? '../' : './';

  const searchInput = document.getElementById('search-input');
  const resultsBox = document.getElementById('search-results');
  if (!searchInput || !resultsBox) return;

  let index = null;
  let docs = null;
  let loaded = false;
  let loading = false;

  async function loadIndex() {
    if (loaded || loading) return;
    loading = true;
    try {
      const res = await fetch(prefix + 'search-index.json');
      docs = await res.json();
      index = lunr(function() {
        this.ref('id');
        this.field('title', { boost: 3 });
        this.field('kind', { boost: 2 });
        this.field('body');
        docs.forEach(d => this.add(d));
      });
      loaded = true;
    } catch (err) {
      console.error('Failed to load search index:', err);
    } finally {
      loading = false;
    }
  }

  searchInput.addEventListener('focus', loadIndex);

  searchInput.addEventListener('input', async () => {
    const q = searchInput.value.trim();
    if (!q) {
      resultsBox.classList.remove('visible');
      resultsBox.innerHTML = '';
      return;
    }
    await loadIndex();
    if (!index) return;

    let hits = [];
    try {
      hits = index.search(q + (q.length >= 2 ? '*' : ''));
    } catch (err) {
      // Lunr throws on certain syntactic queries; try escaped fallback
      try {
        hits = index.search(q.replace(/[^a-z0-9 ]/gi, ' '));
      } catch (e2) {
        hits = [];
      }
    }

    const top = hits.slice(0, 12);
    if (top.length === 0) {
      resultsBox.innerHTML = '<div class="search-result"><span class="search-result-kind">no results</span></div>';
    } else {
      resultsBox.innerHTML = top.map(h => {
        const doc = docs.find(d => d.id === h.ref);
        return `<a class="search-result" href="${prefix}${doc.url}">
          <div class="search-result-kind">${doc.kind}</div>
          <div class="search-result-title">${escapeHtml(doc.title)}</div>
        </a>`;
      }).join('');
    }
    resultsBox.classList.add('visible');
  });

  // Click outside to close
  document.addEventListener('click', (e) => {
    if (!e.target.closest('.search-wrapper')) {
      resultsBox.classList.remove('visible');
    }
  });

  // Escape to clear
  searchInput.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      searchInput.value = '';
      resultsBox.classList.remove('visible');
      searchInput.blur();
    }
  });

  // Keyboard shortcut: '/' to focus search
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && !['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)) {
      e.preventDefault();
      searchInput.focus();
    }
  });

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, c => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));
  }
})();
