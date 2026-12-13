let page = 1, timer;
async function load() {
  const p = new URLSearchParams({ q: $('#q').value, level: $('#lv').value, page });
  $('#exp').href = '/api/history.csv?' + p;
  try {
    const d = await api('/api/history?' + p); page = d.page;
    $('#hb').replaceChildren(...d.items.map(i => el('tr', {}, el('td', { textContent: new Date(i.created * 1000).toLocaleString() }), el('td', { textContent: i.score }),
      el('td', {}, el('span', { className: 'badge ' + i.level, textContent: i.level })), el('td', { textContent: i.text }),
      el('td', {}, el('button', { textContent: 'Delete', ariaLabel: 'Delete this scan', onclick: async () => { try { await api('/api/history/' + i.id, { method: 'DELETE' }); toast('Scan deleted'); load(); } catch (e) { toast(e.message); } } })))));
    $('#he').hidden = d.items.length > 0; $('#he').textContent = $('#q').value || $('#lv').value ? 'No scans match your filters.' : 'No scans yet. Scan a message and it will appear here.';
    $('#pg').textContent = `Page ${d.page} of ${d.pages}`; $('#pv').disabled = d.page <= 1; $('#nx').disabled = d.page >= d.pages;
    const mx = Math.max(1, ...Object.values(d.stats));
    $('#stats').replaceChildren(...['High', 'Medium', 'Low'].map(k => el('div', { className: 'sbar' }, el('label', { textContent: k }), el('progress', { max: mx, value: d.stats[k] || 0 }), el('span', { textContent: d.stats[k] || 0 }))));
  } catch (e) { toast(e.message); }
}
$('#q').oninput = () => { clearTimeout(timer); timer = setTimeout(() => { page = 1; load(); }, 250); };
$('#lv').onchange = () => { page = 1; load(); };
$('#pv').onclick = () => { page--; load(); }; $('#nx').onclick = () => { page++; load(); };
load();
