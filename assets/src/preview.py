"""Local preview of the profile page, close to what GitHub shows.

The README goes through GitHub's own Markdown API, so what survives here is
what survives there. The sidebar and the pinned repos are a mock-up of the
proposal, not real data.

    GITHUB_TOKEN=$(gh auth token) python assets/src/preview.py
    then open preview.html (served, e.g. python -m http.server) and add
    ?theme=dark to see the dark theme. Phones: narrow the window under 640 px.
"""

import html, json, os, urllib.request
from pathlib import Path

ROOT = Path(__file__).parents[2]
readme = (ROOT / 'README.md').read_text()
req = urllib.request.Request(
    'https://api.github.com/markdown',
    json.dumps({'text': readme, 'mode': 'gfm', 'context': 'carlosdorronsoromalaga/carlosdorronsoromalaga'}).encode(),
    {'Authorization': f'bearer {os.environ["GITHUB_TOKEN"]}', 'Accept': 'application/vnd.github+json'})
body = urllib.request.urlopen(req, timeout=30).read().decode()

BIO = 'Industrial engineer in Madrid. I build software for congresses, for local businesses and for my own job search.'
STATUS = ('🔴', 'Rolling out Kenna')
PINS = [  # proposal
    ('kenna', 'Kenna: a 15-second note at a congress becomes an alert on the right phone. In production since Sept 2026.', '', 'showcase'),
    ('world-cup-game', 'A World Cup prediction game for companies, with a live leaderboard. 3 companies, 250+ players.', '', 'showcase'),
    ('applyboard', 'The AI pipeline behind my own job search: 28,000+ offers scored, 3 jobs found.', 'Python', 'showcase'),
    ('babeltrans', 'A translation agency site rebuilt from a broken 2008 Joomla into a static site.', 'HTML', ''),
]
LANG = {'JavaScript': '#f1e05a', 'Python': '#3572A5', 'HTML': '#e34c26'}

pins = '\n'.join(f'''<div class="pin"><div class="pin-h"><svg viewBox="0 0 16 16" width="16" height="16"><path fill="currentColor" d="M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"/></svg>
<a>{n}</a><span class="badge">Public</span>{f'<span class="badge alt">{k}</span>' if k else ''}</div>
<p>{html.escape(d)}</p>{f'<span class="lang"><i style="background:{LANG[l]}"></i>{l}</span>' if l else ''}</div>''' for n, d, l, k in PINS)

page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Preview · carlosdorronsoromalaga</title>
<style>
:root{{--bg:#fff;--fg:#1f2328;--muted:#59636e;--border:#d1d9e0;--link:#0969da;--canvas:#f6f8fa}}
.dark{{--bg:#0d1117;--fg:#f0f6fc;--muted:#9198a1;--border:#3d444d;--link:#4493f8;--canvas:#151b23}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}}
.top{{height:64px;background:var(--canvas);border-bottom:1px solid var(--border)}}
.wrap{{max-width:1280px;margin:0 auto;padding:24px 32px;display:grid;grid-template-columns:296px 1fr;gap:24px}}
.side img{{width:296px;height:296px;border-radius:50%;border:1px solid var(--border);display:block}}
.status{{margin:-40px 0 0 0;position:relative;display:inline-flex;gap:6px;align-items:center;background:var(--bg);border:1px solid var(--border);border-radius:2em;padding:4px 10px;font-size:12px;color:var(--muted)}}
.side h1{{margin:16px 0 0;font-size:24px;line-height:1.25;font-weight:600}}
.side .login{{font-size:20px;font-weight:300;color:var(--muted)}}
.side .bio{{font-size:16px;margin:16px 0}}
.side .follow{{border:1px solid var(--border);background:var(--canvas);border-radius:6px;padding:5px;text-align:center;font-weight:500;margin-bottom:16px}}
.side li{{list-style:none;color:var(--fg);margin:4px 0}}.side ul{{padding:0;margin:0}}
.side a{{color:var(--fg)}}
.tabs{{border-bottom:1px solid var(--border);padding:8px 0;margin-bottom:24px;color:var(--fg)}}
.tabs b{{border-bottom:2px solid #fd8c73;padding:8px 8px 9px}}
.readme{{border:1px solid var(--border);border-radius:6px;padding:24px}}
.readme .path{{font-size:12px;color:var(--muted);margin-bottom:16px}}
.markdown-body img{{max-width:100%;box-sizing:content-box}}
.markdown-body p{{margin:0 0 16px}}
.markdown-body a{{color:var(--link);text-decoration:none}}
.markdown-body sub{{font-size:85%;color:var(--fg)}}
.markdown-body samp{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:85%}}
h2.pins{{font-size:16px;font-weight:400;margin:24px 0 8px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
.pin{{border:1px solid var(--border);border-radius:6px;padding:16px}}
.pin-h{{display:flex;align-items:center;gap:8px;color:var(--muted)}}.pin-h a{{color:var(--link);font-weight:600}}
.badge{{border:1px solid var(--border);border-radius:2em;padding:0 7px;font-size:12px;color:var(--muted)}}
.badge.alt{{border-style:dashed}}
.pin p{{color:var(--muted);font-size:12px;margin:8px 0}}
.lang{{font-size:12px;color:var(--muted)}}.lang i{{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:4px;vertical-align:-1px}}
.note{{font-size:12px;color:var(--muted);margin-top:8px}}
@media (max-width: 767px){{
  .wrap{{grid-template-columns:1fr;padding:16px}}
  .side img{{width:72px;height:72px;float:left;margin-right:12px}}
  .status{{margin:8px 0 0}}
  .side h1{{margin:6px 0 0;font-size:20px}}.side .login{{font-size:16px}}
  .grid{{grid-template-columns:1fr}}
  .readme{{padding:16px}}
}}
</style></head>
<body><script>if(new URLSearchParams(location.search).get('theme')==='dark')document.documentElement.className='dark'</script>
<div class="top"></div>
<div class="wrap">
  <aside class="side">
    <img src="https://avatars.githubusercontent.com/u/287521266?v=4&s=600" alt="">
    <div class="status"><span>{STATUS[0]}</span>{STATUS[1]}</div>
    <h1>Carlos Dorronsoro Málaga</h1><div class="login">carlosdorronsoromalaga · he/him</div>
    <p class="bio">{html.escape(BIO)}</p>
    <div class="follow">Follow</div>
    <ul><li>📍 Madrid, Spain</li><li>🔗 <a>carlosdorronsoromalaga.com</a></li><li>in/carlos-dorronsoro-malaga</li></ul>
  </aside>
  <main>
    <div class="tabs"><b>Overview</b> &nbsp; Repositories &nbsp; Projects &nbsp; Stars</div>
    <div class="readme"><div class="path">carlosdorronsoromalaga / README.md</div>
      <article class="markdown-body">{body}</article></div>
    <h2 class="pins">Pinned</h2>
    <div class="grid">{pins}</div>
    <p class="note">Sidebar and pinned repos are the proposal (mock-up). The README above is rendered by GitHub's own Markdown API.</p>
  </main>
</div></body></html>'''
(ROOT / 'preview.html').write_text(page)
print('preview.html', len(page) // 1024, 'KB')
