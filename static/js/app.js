const content = document.getElementById('content');
const form = document.getElementById('search-form');
const input = document.getElementById('domain-input');
const tabs = document.getElementById('tabs');

let currentDomain = null;
let currentTab = 'archaeology';
let activeRequests = 0;

const escapeHtml = (str) =>
  String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');

const formatDate = (value) => {
  if (!value) return 'n/a';
  try {
    return new Date(value).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
  } catch (_) {
    return value;
  }
};

function setActiveTab(tab) {
  tabs.querySelectorAll('.tab').forEach((t) => t.classList.toggle('active', t.dataset.tab === tab));
  currentTab = tab;
}

function loading(message) {
  content.innerHTML = `<div class="loading">${escapeHtml(message)}</div>`;
}

async function fetchJson(url) {
  const resp = await fetch(url);
  const data = await resp.json();
  if (!resp.ok) throw new Error(data.error || 'Request failed');
  return data;
}

function renderArchaeology(data) {
  const earliest = data.earliest;
  const latest = data.latest;
  const statusRows = Object.entries(data.status_codes || {})
    .map(([code, count]) => `<span class="pill">HTTP ${escapeHtml(code)} · ${count}</span>`)
    .join('');
  const timeline = (data.timeline || []).slice(-25).reverse().map((t) => `
      <div class="timeline-item">
        <strong>${formatDate(t.date)}</strong>
        <span class="when">${escapeHtml(t.statuscode || '?')} · ${escapeHtml(t.original || '')}</span>
      </div>
    `).join('');
  content.innerHTML = `
    <div class="panel">
      <h2>Archaeology — ${escapeHtml(data.domain)}</h2>
      <div class="stat-row">
        <div class="stat"><span class="label">Snapshots</span><span class="value">${data.total ?? 0}</span></div>
        <div class="stat"><span class="label">Earliest</span><span class="value" style="font-size:1rem">${formatDate(earliest && earliest.date)}</span></div>
        <div class="stat"><span class="label">Latest</span><span class="value" style="font-size:1rem">${formatDate(latest && latest.date)}</span></div>
      </div>
      <p class="muted">${escapeHtml(data.note || 'Data complete where available.')}</p>
      <div style="margin: 0.6rem 0 1.2rem">${statusRows || '<span class="muted">No status codes recorded.</span>'}</div>
      <h3>Recent timeline</h3>
      <div class="timeline">${timeline || '<p class="muted">No timeline available.</p>'}</div>
    </div>
  `;
}

function renderEvolution(data) {
  const rows = (data.years || []).map((y) => `
    <tr>
      <td>${y.year ?? 'n/a'}</td>
      <td>${y.samples}</td>
      <td>${y.unique_links}</td>
      <td>${y.available}</td>
    </tr>
  `).join('');
  const titles = (data.pages || [])
    .filter((p) => p.title)
    .slice(0, 6)
    .map((p) => `<span class="pill">${escapeHtml(p.title)}</span>`)
    .join('');
  content.innerHTML = `
    <div class="panel">
      <h2>Evolution — ${escapeHtml(data.domain)}</h2>
      <p class="muted">${escapeHtml(data.note || '')}</p>
      <div class="stat-row">
        <div class="stat"><span class="label">Total snapshots</span><span class="value">${data.total_snapshots}</span></div>
        <div class="stat"><span class="label">Years sampled</span><span class="value">${(data.years || []).length}</span></div>
      </div>
      <h3>Year-by-year evolution</h3>
      <table>
        <thead><tr><th>Year</th><th>Samples</th><th>Links</th><th>Available</th></tr></thead>
        <tbody>${rows || '<tr><td colspan="4" class="muted">No evolution data available.</td></tr>'}</tbody>
      </table>
      <h3>Observed titles</h3>
      <div>${titles || '<span class="muted">No titles recorded.</span>'}</div>
    </div>
  `;
}

function renderFossils(data) {
  const techs = Object.entries(data.technologies || {})
    .map(([k, v]) => `<span class="pill">${escapeHtml(k)} × ${v}</span>`).join('');
  const formats = Object.entries(data.file_formats || {})
    .slice(0, 12)
    .map(([k, v]) => `<span class="pill">.${escapeHtml(k)} × ${v}</span>`).join('');
  const disappeared = (data.disappeared_links || []).slice(0, 10)
    .map((l) => `<li class="muted">${escapeHtml(l)}</li>`).join('');
  content.innerHTML = `
    <div class="panel">
      <h2>Fossils — ${escapeHtml(data.domain)}</h2>
      <div class="stat-row">
        <div class="stat"><span class="label">Checked</span><span class="value">${data.snapshots_checked}</span></div>
        <div class="stat"><span class="label">Missing</span><span class="value">${data.missing_snapshots}</span></div>
      </div>
      <h3>Technologies detected</h3>
      <div>${techs || '<span class="muted">No technologies detected.</span>'}</div>
      <h3>File formats</h3>
      <div>${formats || '<span class="muted">No formats detected.</span>'}</div>
      <h3>Disappeared links (earliest → latest)</h3>
      <ul class="muted">${disappeared || '<li>None detected.</li>'}</ul>
    </div>
  `;
}

function renderRelationships(data) {
  const rows = (data.external_domains || []).map((r) => `
    <div class="graph-row">
      <span class="graph-domain">${escapeHtml(r.domain)}</span>
      <div class="graph-bar"><div style="width:${Math.min(100, (r.links / Math.max(1, data.total_external_links)) * 100 * 5)}%"></div></div>
      <span class="graph-count">${r.links}</span>
    </div>
  `).join('');
  content.innerHTML = `
    <div class="panel">
      <h2>Relationships — ${escapeHtml(data.domain)}</h2>
      <p class="muted">${escapeHtml(data.note || '')}</p>
      <div class="stat-row">
        <div class="stat"><span class="label">Pages checked</span><span class="value">${data.pages_checked}</span></div>
        <div class="stat"><span class="label">External links</span><span class="value">${data.total_external_links}</span></div>
      </div>
      <h3>Connected domains</h3>
      <div class="graph-wrap">
        <div class="graph-rows">${rows || '<p class="muted">No external links detected.</p>'}</div>
      </div>
    </div>
  `;
}

function renderReport(data) {
  content.innerHTML = `
    <div class="panel">
      <h2>Archaeology report — ${escapeHtml(data.domain)}</h2>
      <div class="stat-row">
        <div class="stat"><span class="label">Snapshots</span><span class="value">${data.archaeology?.total ?? 0}</span></div>
        <div class="stat"><span class="label">Fossils</span><span class="value">${Object.keys(data.fossils?.technologies || {}).length}</span></div>
        <div class="stat"><span class="label">External domains</span><span class="value">${(data.relationships?.external_domains || []).length}</span></div>
      </div>
      <p><strong>JSON:</strong> <code>${escapeHtml(data.json || '')}</code></p>
      <p><strong>HTML:</strong> <code>${escapeHtml(data.html || '')}</code></p>
    </div>
  `;
}

const renderers = {
  archaeology: renderArchaeology,
  evolution: renderEvolution,
  fossils: renderFossils,
  relationships: renderRelationships,
  report: renderReport,
};

async function load() {
  if (!currentDomain) return;
  const domain = encodeURIComponent(currentDomain);
  loading(`Excavating ${currentDomain}…`);
  try {
    let data;
    if (currentTab === 'report') {
      data = await fetchJson(`/api/report/${domain}?format=both`);
    } else {
      data = await fetchJson(`/api/${currentTab}/${domain}`);
    }
    renderers[currentTab](data);
  } catch (error) {
    content.innerHTML = `<div class="error-box">${escapeHtml(error.message)}</div>`;
  }
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  currentDomain = input.value.trim();
  if (currentDomain) load();
});

tabs.addEventListener('click', (event) => {
  const tab = event.target.dataset.tab;
  if (tab) {
    setActiveTab(tab);
    load();
  }
});

// Load default demo domain if none provided yet
const params = new URLSearchParams(window.location.search);
if (params.get('domain')) {
  currentDomain = params.get('domain');
  input.value = currentDomain;
  load();
}
