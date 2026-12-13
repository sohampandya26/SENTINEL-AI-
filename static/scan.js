const COLOR = { Low: 'var(--ok)', Medium: 'var(--warn)', High: 'var(--bad)' };
$('#s1').onclick = () => $('#inp').value = 'URGENT: Your SBI account will be blocked today. Update KYC now at http://sbi-kyc-update.top/login and enter your OTP to avoid legal action.';
$('#s2').onclick = () => $('#inp').value = 'Your Zomato order is out for delivery. Track it in the app.';
$('#clr').onclick = () => { $('#inp').value = ''; $('#res').replaceChildren(); };
$('#go').onclick = async () => {
  const btn = $('#go'); btn.disabled = true; btn.textContent = 'Checking…';
  try {
    const r = await api('/api/scan', { method: 'POST', body: JSON.stringify({ text: $('#inp').value }) });
    const hl = el('div', { className: 'hl' }); r.segments.forEach(s => hl.append(s.k ? el('mark', { className: s.k === 2 ? 'u' : '', textContent: s.t }) : s.t));
    const score = el('p', { className: 'big', textContent: r.score }); score.style.color = COLOR[r.level];
    const flags = el('ul', { className: 'f' }); r.flags.forEach(f => flags.append(el('li', {}, el('b', { textContent: '+' + f.pts }), el('div', {}, el('strong', { textContent: f.label }), el('br'), el('span', { className: 'note', textContent: f.why })))));
    const ml = r.ml_percent === null ? 'ML model not loaded; score uses rules only.' : `Rules ${r.rules_score}, ML scam likelihood ${r.ml_percent}%.`;
    $('#res').replaceChildren(el('div', { className: 'card' },
      el('div', { className: 'score' }, score, el('div', { style: 'flex:1;min-width:180px' }, el('span', { className: 'badge ' + r.level, textContent: r.level + ' risk' }), el('progress', { max: 100, value: r.score }))),
      el('p', { className: 'note', textContent: ml }),
      el('h3', { textContent: 'What we flagged' }), hl, el('p', { className: 'note', textContent: 'Yellow marks suspicious wording. Red marks suspicious links.' }),
      r.flags.length ? flags : el('p', { textContent: 'No red flags found.' }),
      el('h3', { textContent: 'What to do next' }), el('ul', {}, ...r.next_steps.map(t => el('li', { textContent: t })))));
    toast(r.saved ? 'Scan saved to history' : 'Log in to save your scans');
  } catch (e) { $('#res').replaceChildren(el('div', { className: 'card err', role: 'alert', textContent: e.message })); }
  btn.disabled = false; btn.textContent = 'Check now →';
};
