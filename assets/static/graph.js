// codebase-visualizer — D3 force-directed call graph
// Expects globals: FUNCTIONS, CALLS, SLUGIFY (set in the template)

(function() {
  const container = document.getElementById('call-graph');
  if (!container || typeof d3 === 'undefined') return;
  if (!FUNCTIONS || FUNCTIONS.length === 0) {
    container.innerHTML = '<div style="padding: 2rem; color: var(--text-dim); text-align: center;">No functions to graph.</div>';
    return;
  }

  const width = container.clientWidth;
  const height = container.clientHeight;

  // Color modules consistently — pick from a warm palette
  const moduleColors = {};
  const palette = ['#d4a574', '#6ba368', '#6c8eb0', '#b09565', '#b96c6c', '#9b8bb0', '#8eb0a4', '#c08e6c'];
  const uniqueModules = Array.from(new Set(FUNCTIONS.map(f => f.module_id)));
  uniqueModules.forEach((m, i) => { moduleColors[m] = palette[i % palette.length]; });

  // Build node and link sets
  const nodes = FUNCTIONS.map(f => ({
    id: f.id,
    name: f.name,
    module_id: f.module_id,
    summary: f.summary,
    complexity: f.complexity_hint,
  }));
  const nodeIds = new Set(nodes.map(n => n.id));
  const links = CALLS.filter(c => nodeIds.has(c.from_id) && nodeIds.has(c.to_id))
    .map(c => ({ source: c.from_id, target: c.to_id }));

  // Compute degrees for sizing
  const degree = {};
  links.forEach(l => {
    degree[l.source] = (degree[l.source] || 0) + 1;
    degree[l.target] = (degree[l.target] || 0) + 1;
  });
  nodes.forEach(n => { n.degree = degree[n.id] || 0; });

  const svg = d3.select('#call-graph')
    .append('svg')
    .attr('width', '100%')
    .attr('height', '100%')
    .attr('viewBox', `0 0 ${width} ${height}`);

  // Arrowhead marker
  svg.append('defs').append('marker')
    .attr('id', 'arrow')
    .attr('viewBox', '0 -5 10 10')
    .attr('refX', 18)
    .attr('refY', 0)
    .attr('markerWidth', 6)
    .attr('markerHeight', 6)
    .attr('orient', 'auto')
    .append('path')
    .attr('d', 'M0,-4L8,0L0,4')
    .attr('fill', '#5a5852');

  const g = svg.append('g');

  // Zoom and pan
  svg.call(d3.zoom().scaleExtent([0.3, 3]).on('zoom', (e) => {
    g.attr('transform', e.transform);
  }));

  const linkSel = g.append('g')
    .selectAll('line')
    .data(links)
    .join('line')
    .attr('class', 'graph-link')
    .attr('marker-end', 'url(#arrow)');

  const nodeSel = g.append('g')
    .selectAll('g')
    .data(nodes)
    .join('g')
    .attr('class', 'graph-node')
    .call(d3.drag()
      .on('start', dragStart)
      .on('drag', dragging)
      .on('end', dragEnd));

  nodeSel.append('circle')
    .attr('r', d => Math.max(5, Math.min(14, 4 + Math.sqrt(d.degree) * 2.5)))
    .attr('fill', d => moduleColors[d.module_id])
    .attr('fill-opacity', 0.85)
    .attr('stroke', '#16151200')
    .attr('stroke-width', 1.5);

  nodeSel.append('text')
    .attr('class', 'graph-label')
    .attr('dx', 10)
    .attr('dy', 4)
    .text(d => d.name);

  nodeSel.append('title')
    .text(d => `${d.id}\n${d.summary || ''}`);

  nodeSel.on('click', (event, d) => {
    // Navigate to function detail page
    window.location.href = `${SLUGIFY(d.id)}.html`;
  });

  nodeSel.on('mouseenter', (event, d) => {
    const connected = new Set([d.id]);
    links.forEach(l => {
      if (l.source.id === d.id) connected.add(l.target.id);
      if (l.target.id === d.id) connected.add(l.source.id);
    });
    nodeSel.classed('highlighted', n => n.id === d.id);
    nodeSel.classed('dimmed', n => !connected.has(n.id));
    linkSel.classed('highlighted', l => l.source.id === d.id || l.target.id === d.id);
    linkSel.classed('dimmed', l => !(l.source.id === d.id || l.target.id === d.id));
  });
  nodeSel.on('mouseleave', () => {
    nodeSel.classed('highlighted', false).classed('dimmed', false);
    linkSel.classed('highlighted', false).classed('dimmed', false);
  });

  // Force simulation
  const sim = d3.forceSimulation(nodes)
    .force('link', d3.forceLink(links).id(d => d.id).distance(70).strength(0.5))
    .force('charge', d3.forceManyBody().strength(-180))
    .force('center', d3.forceCenter(width / 2, height / 2))
    .force('collide', d3.forceCollide().radius(d => Math.max(12, 8 + Math.sqrt(d.degree) * 2.5)))
    .on('tick', () => {
      linkSel
        .attr('x1', d => d.source.x).attr('y1', d => d.source.y)
        .attr('x2', d => d.target.x).attr('y2', d => d.target.y);
      nodeSel.attr('transform', d => `translate(${d.x},${d.y})`);
    });

  function dragStart(event, d) {
    if (!event.active) sim.alphaTarget(0.3).restart();
    d.fx = d.x; d.fy = d.y;
  }
  function dragging(event, d) { d.fx = event.x; d.fy = event.y; }
  function dragEnd(event, d) {
    if (!event.active) sim.alphaTarget(0);
    d.fx = null; d.fy = null;
  }

  // Search and filter controls
  const searchInput = document.getElementById('graph-search');
  const moduleFilter = document.getElementById('graph-module-filter');

  function applyHighlight() {
    const q = (searchInput?.value || '').toLowerCase().trim();
    const mod = moduleFilter?.value || '';
    nodeSel.classed('dimmed', n => {
      if (mod && n.module_id !== mod) return true;
      if (q && !n.name.toLowerCase().includes(q) && !n.id.toLowerCase().includes(q)) return true;
      return false;
    });
    nodeSel.classed('highlighted', n => {
      if (!q && !mod) return false;
      const matchesQ = !q || n.name.toLowerCase().includes(q) || n.id.toLowerCase().includes(q);
      const matchesM = !mod || n.module_id === mod;
      return matchesQ && matchesM;
    });
  }

  searchInput?.addEventListener('input', applyHighlight);
  moduleFilter?.addEventListener('change', applyHighlight);
})();
