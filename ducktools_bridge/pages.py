"""HTML-Seiten im DuckTools-Look (offline, ohne externe Schriften/Skripte)."""

from html import escape

from . import APP_NAME, APP_VERSION

CSS = """
:root {
  --bg: #121821; --surface: #1d2633; --surface-2: #18202b; --border: #2c3747;
  --line: #05080c; --ink: #eef2f8; --ink-soft: #a9b5c6; --muted: #7d8a9c;
  --accent: #ffc83d; --accent-ink: #1e2a3a; --link: #62d8ee; --ok: #8bd346; --warn: #ffb547; --danger: #ff6b6b;
  --radius: 16px; --radius-sm: 10px;
  --font: "Nunito", "Segoe UI", system-ui, sans-serif;
  --font-head: "Fredoka", "Segoe UI Semibold", "Trebuchet MS", system-ui, sans-serif;
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 15px/1.6 var(--font); -webkit-font-smoothing: antialiased; }
a { color: var(--link); }
main { max-width: 760px; margin: 0 auto; padding: 32px 16px 48px; }
header { display: flex; align-items: center; gap: 14px; margin-bottom: 24px; }
header img { width: 56px; height: 56px; }
h1, h2 { font-family: var(--font-head); font-weight: 600; line-height: 1.2; margin: 0; }
h1 { font-size: 26px; } h1 span { color: var(--accent); }
h2 { font-size: 17px; margin-bottom: 12px; }
.sub { color: var(--ink-soft); font-size: 14px; }
.card { background: var(--surface); border: 2px solid var(--line); border-radius: var(--radius); box-shadow: 3px 3px 0 var(--line); padding: 18px; margin-bottom: 18px; }
.np { display: flex; gap: 16px; align-items: center; min-height: 96px; }
.np .art { width: 96px; height: 96px; flex: none; border-radius: var(--radius-sm); border: 2px solid var(--line); background: var(--surface-2) center/cover no-repeat; display: grid; place-items: center; color: var(--muted); font-size: 34px; }
.np .meta { min-width: 0; flex: 1; }
.np .title { font-family: var(--font-head); font-size: 20px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.np .artist { color: var(--ink-soft); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.bar { height: 6px; border-radius: 99px; background: rgba(255,255,255,.12); margin-top: 10px; overflow: hidden; }
.bar > i { display: block; height: 100%; width: 0; background: var(--accent); border-radius: 99px; transition: width .4s linear; }
.times { display: flex; justify-content: space-between; color: var(--muted); font-size: 12px; margin-top: 4px; font-variant-numeric: tabular-nums; }
.pill { display: inline-block; font-size: 12px; font-weight: 700; padding: 1px 10px; border-radius: 99px; border: 2px solid var(--line); background: var(--surface-2); color: var(--ink-soft); }
.pill.ok { background: var(--ok); color: var(--accent-ink); }
.pill.warn { background: var(--warn); color: var(--accent-ink); }
.pill.err { background: var(--danger); color: var(--accent-ink); }
.row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-top: 8px; }
.btn { display: inline-block; text-decoration: none; font-weight: 700; padding: 8px 16px; border-radius: var(--radius-sm); border: 2px solid var(--line); box-shadow: 2px 2px 0 var(--line); background: var(--surface-2); color: var(--ink); }
.btn.primary { background: var(--accent); color: var(--accent-ink); }
.btn:hover { transform: translate(-1px, -1px); box-shadow: 3px 3px 0 var(--line); }
code { background: var(--surface-2); border: 1px solid var(--border); border-radius: 6px; padding: 1px 6px; font-size: 13px; }
ul.apps { list-style: none; margin: 0; padding: 0; }
ul.apps li { padding: 8px 0; border-top: 1px solid var(--border); display: flex; justify-content: space-between; gap: 12px; }
ul.apps li:first-child { border-top: 0; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
td { padding: 6px 0; border-top: 1px solid var(--border); vertical-align: top; }
td:first-child { color: var(--ink-soft); width: 38%; }
footer { color: var(--muted); font-size: 12px; text-align: center; margin-top: 24px; }
"""


def _layout(title: str, body: str, script: str = "") -> str:
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><link rel="icon" href="/favicon.ico"><style>{CSS}</style></head>
<body><main>
<header><img src="/logo.png" alt=""><div><h1>DuckTools <span>SMTC-Bridge</span></h1>
<div class="sub">v{APP_VERSION} · Windows-Mediensteuerung als lokale API</div></div></header>
{body}
<footer>{escape(APP_NAME)} v{APP_VERSION} · Teil von DuckTools ·
<a href="/license">Lizenz (MIT)</a> · <a href="/third-party-notices">Drittanbieter</a><br>
Idee &amp; API-Format nach der SMTC-Bridge von <a href="https://nutty.gg/" target="_blank" rel="noopener">nutty</a></footer>
</main>{script}</body></html>"""


def status_page(base_url: str, ducktools_url: str, listen: str) -> str:
    np_url = f"{base_url}/now-playing"
    body = f"""
<section class="card">
  <h2>Läuft gerade <span id="state" class="pill">verbinde…</span></h2>
  <div class="np">
    <div class="art" id="art">♪</div>
    <div class="meta">
      <div class="title" id="title">–</div>
      <div class="artist" id="artist">&nbsp;</div>
      <div class="bar"><i id="prog"></i></div>
      <div class="times"><span id="pos">0:00</span><span id="app"></span><span id="dur">0:00</span></div>
    </div>
  </div>
</section>
<section class="card">
  <h2>Now-Playing-Overlay</h2>
  <p class="sub" style="margin-top:0">Die Bridge läuft. Das Overlay stellst du in DuckTools ein und fügst es in OBS als <strong>Browser-Quelle</strong> ein.</p>
  <div class="row">
    <a class="btn primary" href="{escape(ducktools_url)}/now-playing" target="_blank" rel="noopener">Overlay in DuckTools einrichten</a>
    <a class="btn" href="/sessions">Aktive Quellen</a>
    <a class="btn" href="/now-playing" target="_blank">JSON ansehen</a>
  </div>
</section>
<section class="card">
  <h2>Technik</h2>
  <table>
    <tr><td>Lauscht auf</td><td><code>{escape(listen)}</code></td></tr>
    <tr><td>Now Playing</td><td><code>GET {escape(np_url)}</code></td></tr>
    <tr><td>Quellen</td><td><code>GET {escape(base_url)}/sessions</code> (HTML, <code>?format=json</code> für JSON)</td></tr>
    <tr><td>Format</td><td>kompatibel zur SMTC-Bridge von nutty</td></tr>
  </table>
</section>"""
    script = """<script>
(() => {
  const $ = (id) => document.getElementById(id);
  const fmt = (ms) => { const s = Math.max(0, Math.floor(ms / 1000)); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
  const clean = (v) => (v && v !== 'Unknown' ? String(v) : '');
  const LABEL = { 0: 'geschlossen', 1: 'geöffnet', 2: 'wechselt', 3: 'gestoppt', 4: 'spielt', 5: 'pausiert' };
  let lastArt = null;
  function pick(d) {
    const ss = Array.isArray(d.sessions) ? d.sessions : [];
    const playing = (s) => s && s.playback_info && s.playback_info.PlaybackStatus === 4;
    const cur = ss.find((s) => s.source_app_id === d.current_session_id);
    return (playing(cur) && cur) || ss.find(playing) || cur || ss[0] || null;
  }
  function setState(text, cls) { const el = $('state'); el.textContent = text; el.className = 'pill ' + (cls || ''); }
  async function tick() {
    try {
      const d = await (await fetch('/now-playing', { cache: 'no-store' })).json();
      const s = pick(d);
      if (!s) { setState(d.error ? 'Fehler' : 'nichts aktiv', d.error ? 'err' : ''); $('title').textContent = 'Keine Wiedergabe gefunden'; $('artist').textContent = 'Starte Spotify, YouTube Music o.ä.'; $('app').textContent = ''; $('prog').style.width = '0'; return; }
      const m = s.media_properties || {}, pb = s.playback_info || {}, tl = s.timeline_properties || {};
      const st = pb.PlaybackStatus;
      setState(LABEL[st] || 'unbekannt', st === 4 ? 'ok' : st === 5 ? 'warn' : '');
      $('title').textContent = clean(m.Title) || '–';
      $('artist').textContent = clean(m.Artist) || clean(m.AlbumArtist) || ' ';
      $('app').textContent = s.source_app_id || '';
      const start = Number(tl.StartTime) || 0, dur = Math.max(0, (Number(tl.EndTime) || 0) - start);
      let pos = (Number(tl.Position) || 0) - start;
      const lu = Date.parse(tl.LastUpdatedTime || '');
      if (st === 4 && Number.isFinite(lu)) { const age = Date.now() - lu; if (age > 0 && age < 6 * 3600e3) pos += age * (pb.PlaybackRate || 1); }
      pos = dur ? Math.min(pos, dur) : pos;
      $('pos').textContent = fmt(pos); $('dur').textContent = fmt(dur);
      $('prog').style.width = dur ? (pos / dur * 100).toFixed(2) + '%' : '0';
      const art = typeof m.Thumbnail === 'string' && m.Thumbnail.startsWith('data:image/') ? m.Thumbnail : null;
      if (art !== lastArt) { lastArt = art; $('art').style.backgroundImage = art ? 'url("' + art + '")' : ''; $('art').textContent = art ? '' : '♪'; }
    } catch (e) { setState('keine Verbindung', 'err'); }
  }
  tick(); setInterval(tick, 1000);
})();
</script>"""
    return _layout(APP_NAME, body, script)


def sessions_page(apps: list[str], current: str | None, error: str | None) -> str:
    if error:
        items = f'<li><span style="color:var(--danger)">Fehler: {escape(error)}</span></li>'
    elif not apps:
        items = '<li><span class="sub">Keine aktiven Medienquellen gefunden.</span></li>'
    else:
        focus = ' <span class="pill ok">im Fokus</span>'
        items = "".join(
            f"<li><code>{escape(a)}</code>{focus if a == current else ''}</li>" for a in apps
        )
    body = f"""
<section class="card">
  <h2>Aktive Medienquellen</h2>
  <p class="sub" style="margin-top:0">Diese Namen kannst du im Overlay unter <em>Nur diese App</em> als Filter eintragen
  (ein Teil des Namens reicht, z.B. <code>spotify</code>).</p>
  <ul class="apps">{items}</ul>
  <div class="row"><a class="btn" href="/">Zurück</a><a class="btn" href="/sessions">Aktualisieren</a></div>
</section>"""
    return _layout(f"Aktive Quellen – {APP_NAME}", body)
