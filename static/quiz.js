let Q = [], i = 0, score = 0, done = false;
function show() {
  $('#qf').replaceChildren(); done = false; $('#qb').hidden = false;
  if (i >= Q.length) { $('#qp').textContent = 'Finished'; $('#qt').textContent = `You scored ${score} out of ${Q.length}. ${score >= 7 ? 'Sharp eyes.' : 'Keep practising, and use Scan whenever you’re unsure.'}`; $('#qb').hidden = true; $('#qf').append(el('button', { className: 'p', textContent: 'Play again', onclick: () => { i = 0; score = 0; show(); } })); return; }
  $('#qp').textContent = `Message ${i + 1} of ${Q.length}`; $('#qt').textContent = Q[i].t;
}
function answer(a) {
  if (done || i >= Q.length) return; done = true; const ok = a === Q[i].scam; if (ok) score++;
  $('#qf').replaceChildren(el('p', {}, el('span', { className: 'badge ' + (ok ? 'Low' : 'High'), textContent: ok ? 'Correct' : 'Not quite' }), ` ${Q[i].scam ? 'This is a scam.' : 'This looks genuine.'} ${Q[i].why}`),
    el('button', { className: 'p', textContent: i === Q.length - 1 ? 'See score' : 'Next message', onclick: () => { i++; show(); } }));
}
$('#bs').onclick = () => answer(true); $('#bg').onclick = () => answer(false);
fetch('/static/quiz.json').then(r => r.json()).then(d => { Q = d; show(); }).catch(() => toast('Could not load the quiz. Refresh the page.'));
