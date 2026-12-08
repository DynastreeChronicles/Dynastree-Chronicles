/* Head-to-head panel on the manager pages. Reads the JSON the build embeds (#h2h-data) and fills #h2h-out when a rival is picked. */
(function () {
  var el = document.getElementById('h2h-data'); if (!el) return;
  var D; try { D = JSON.parse(el.textContent); } catch (e) { return; }
  var sel = document.getElementById('h2h-sel'), out = document.getElementById('h2h-out');
  if (!sel || !out) return;
  var ME = D.me;
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function n2(v) { return (Math.round(v * 100) / 100).toFixed(2); }
  function sg(v) { return v == null ? 'n/a' : (v > 0 ? '+' : v < 0 ? '-' : '') + n2(Math.abs(v)); }
  function ok(v) { return v == null ? 'n/a' : n2(v); }
  function tile(label, val, cls, sub) {
    return '<div class="h2h-t ' + (cls || '') + '"><small>' + label + '</small><b>' + val + '</b>' + (sub ? '<span>' + sub + '</span>' : '') + '</div>';
  }
  function list(a) { return a && a.length ? '<ul class="assets">' + a.map(function (x) { return '<li class="bd">' + esc(x) + '</li>'; }).join('') + '</ul>' : '<p class="key">Nothing</p>'; }
  function render(o) {
    var d = D.opps[o]; if (!d) { out.innerHTML = ''; return; }
    var g = d.games.length, rec = d.w + '-' + d.l + (d.t ? '-' + d.t : '');
    var pct = g ? Math.round(((d.w + d.t / 2) / g) * 100) : null;
    var lead = !g ? 'Never met in the regular season' : d.w > d.l ? ME + ' leads the series' : d.w < d.l ? esc(o) + ' leads the series' : 'The series is level';
    var h = '<div class="h2h-head"><div class="h2h-who">' + D.meav + '<span>' + esc(ME) + '</span></div><div class="h2h-vs">vs</div><div class="h2h-who">' + d.av + '<span>' + esc(o) + '</span></div></div>';
    h += '<div class="h2h-rec ' + (d.w > d.l ? 'w' : d.w < d.l ? 'l' : 'e') + '"><b>' + rec + '</b><span>' + lead + (pct == null ? '' : ' &middot; ' + pct + '% over ' + g + ' game' + (g === 1 ? '' : 's')) + '</span></div>';
    h += '<div class="h2h-tiles">' +
      tile('Avg margin in ' + esc(ME) + ' wins', d.avg_w == null ? 'n/a' : '+' + n2(d.avg_w), d.avg_w == null ? '' : 'pos') +
      tile('Avg margin in ' + esc(o) + ' wins', d.avg_l == null ? 'n/a' : '-' + n2(d.avg_l), d.avg_l == null ? '' : 'neg') +
      tile('Avg margin per game', sg(d.avg), d.avg == null ? '' : d.avg > 0 ? 'pos' : d.avg < 0 ? 'neg' : '', g ? ok(d.pf / g) + ' to ' + ok(d.pa / g) + ' points' : '') + '</div>';
    var s = d.shootout;
    h += '<h3 class="h2h-sub">Highest-scoring shootout</h3>';
    h += s ? '<p class="h2h-shoot"><b>' + n2(s.me + s.opp) + ' combined</b> in ' + s.y + ' Week ' + s.w + ': ' + esc(ME) + ' ' + n2(s.me) + ', ' + esc(o) + ' ' + n2(s.opp) +
      ' <span class="' + (s.me > s.opp ? 'w' : s.me < s.opp ? 'l' : 'e') + '">(' + (s.me > s.opp ? esc(ME) + ' won' : s.me < s.opp ? esc(o) + ' won' : 'tie') + ' by ' + n2(Math.abs(s.me - s.opp)) + ')</span></p>' : '<p class="key">No games yet, so no shootout.</p>';
    h += '<h3 class="h2h-sub">Trade history together</h3>';
    if (!d.tr.length) h += '<p class="key">No trades together. The desk is suspicious of this much patience.</p>';
    else h += '<div class="h2h-trades">' + d.tr.map(function (t) {
      var note = t.gain == null || Math.abs(t.gain) < 1 ? '' : '<p class="key">FantasyCalc on the day: ' + esc(t.gain > 0 ? ME : o) + ' won it by ' + Math.abs(Math.round(t.gain)).toLocaleString('en-US') + '.</p>';
      return '<div class="h2h-trade"><h4>' + t.y + ' Week ' + t.w + '</h4><div class="mtr"><div><small>' + esc(ME) + ' got</small>' + list(t.got) + '</div><div><small>' + esc(o) + ' got</small>' + list(t.sent) + '</div></div>' + note + '</div>';
    }).join('') + '</div>';
    if (g) {
      h += '<details class="h2h-games"><summary>Every game (' + g + ')</summary><div class="sc"><table><thead><tr><th>Year</th><th class="n">Wk</th><th class="n">' + esc(ME) + '</th><th class="n">' + esc(o) + '</th><th class="n">Res</th></tr></thead><tbody>' +
        d.games.slice().reverse().map(function (x) { var r = x[2] > x[3] ? 'W' : x[2] < x[3] ? 'L' : 'T'; return '<tr><td>' + x[0] + '</td><td class="n">' + x[1] + '</td><td class="n">' + n2(x[2]) + '</td><td class="n">' + n2(x[3]) + '</td><td class="n res ' + r.toLowerCase() + '">' + r + '</td></tr>'; }).join('') +
        '</tbody></table></div></details>';
    }
    out.innerHTML = h;
  }
  function pick(o) { sel.value = o || ''; render(o); }
  sel.addEventListener('change', function () { render(sel.value); });
  var rows = document.querySelectorAll('.h2h-row');
  Array.prototype.forEach.call(rows, function (b) {
    b.addEventListener('click', function () { pick(b.getAttribute('data-opp')); out.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  });
  out.innerHTML = '<p class="key h2h-empty">Pick a rival to see the record, the margins, the biggest shootout and every trade you two have made.</p>';
})();
