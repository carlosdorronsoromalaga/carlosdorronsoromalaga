"""Builds the SVG cards of the profile README.

Same look as carlosdorronsoromalaga.com: a walnut desk, ivory paper, one
burgundy accent, Fraunces for display and Instrument Sans for text. The fonts
are small subsets embedded in each SVG, because GitHub shows SVGs as images
and they can't load anything from outside.

Every card comes in two sizes: a wide one for desktop (880 px) and a narrow
one for phones (440 px, file name ending in -m). The README swaps them with
<picture> and a max-width media query, so the text stays readable on a phone.

    python assets/src/make.py            all cards
    python assets/src/make.py activity   only the activity card (the daily Action)

The activity card reads GitHub's public contribution calendar (needs GITHUB_TOKEN in the
environment, or --calendar file.json with a saved GraphQL answer).
Needs fonttools and brotli.
"""

import base64, datetime as dt, json, os, re, sys, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape
from fontTools.ttLib import TTFont

SRC = Path(__file__).parent
OUT = SRC.parent
USER = 'carlosdorronsoromalaga'

# the website's palette (src/styles/notebook.css)
DESK, DESK_2 = '#2b1e15', '#3a281c'
PAPER, INK, INK_2, RULE = '#f7f3ea', '#1d1c1a', '#5e5a53', '#1d1c1a24'
ACCENT, LIGHT, FOIL = '#6b2131', '#ebe5d9', '#c2a878'
ALL = ('Fr', 'FrI', 'Is4', 'Is5', 'Is6')

FONTS = {  # css family -> file
    'Fr': 'fr380.woff2', 'FrI': 'fr380i.woff2',
    'Is4': 'is400.woff2', 'Is5': 'is500.woff2', 'Is6': 'is600.woff2',
}
_ttf = {k: TTFont(SRC / 'fonts' / f) for k, f in FONTS.items()}


def width(text, fam, size, track=0):
    """Advance width of a line, to wrap and right-align without guessing."""
    f = _ttf[fam]
    cmap, hmtx, upm = f.getBestCmap(), f['hmtx'], f['head'].unitsPerEm
    w = sum(hmtx[cmap.get(ord(c), cmap[32])][0] for c in text)
    return w * size / upm + track * size * max(len(text) - 1, 0)


def wrap(text, fam, size, maxw):
    lines, cur = [], ''
    for word in text.split():
        nxt = f'{cur} {word}'.strip()
        if cur and width(nxt, fam, size) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = nxt
    return lines + [cur]


def t(x, y, text, fam, size, fill, anchor='start', track=0, extra=''):
    ls = f' letter-spacing="{track * size:.2f}"' if track else ''
    return (f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" fill="{fill}"'
            f' text-anchor="{anchor}"{ls} {extra}>{escape(text)}</text>')


def para(x, y, text, fam, size, fill, maxw, lh=1.45, track=0):
    """A wrapped paragraph. Returns (svg, y of the last baseline)."""
    lines = wrap(text, fam, size, maxw)
    out = '\n'.join(t(x, f'{y + i * size * lh:.1f}', ln, fam, size, fill, track=track) for i, ln in enumerate(lines))
    return out, y + (len(lines) - 1) * size * lh


def svg(name, w, h, body, title, css='', fams=ALL):
    faces = ''.join(
        f"@font-face{{font-family:{k};src:url(data:font/woff2;base64,"
        f"{base64.b64encode((SRC / 'fonts' / FONTS[k]).read_bytes()).decode()}) format('woff2')}}"
        for k in fams)
    doc = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">
<title>{escape(title)}</title>
<style>{faces}
{css}
@media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
</style>
<defs>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/>
    <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .10 0"/>
    <feComposite in2="SourceGraphic" operator="in"/>
  </filter>
  <filter id="wood" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".004 .22" numOctaves="3" seed="7"/>
    <feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .22 0"/>
    <feComposite in2="SourceGraphic" operator="in"/>
  </filter>
  <radialGradient id="lamp" cx="38%" cy="30%" r="80%">
    <stop offset="0" stop-color="#fff" stop-opacity=".07"/>
    <stop offset=".6" stop-color="#fff" stop-opacity="0"/>
    <stop offset="1" stop-color="#000" stop-opacity=".35"/>
  </radialGradient>
  <filter id="lift" x="-10%" y="-10%" width="120%" height="130%">
    <feDropShadow dx="0" dy="6" stdDeviation="9" flood-color="#000" flood-opacity=".35"/>
  </filter>
</defs>
{body}
</svg>
'''
    (OUT / f'{name}.svg').write_text(doc)
    print(f'{name}.svg  {w}x{h}  {len(doc) // 1024} KB')


def desk(w, h, r=14):
    """The walnut desk: a base colour, long wood grain, fine grain and a lamp."""
    return f'''<clipPath id="round"><rect width="{w}" height="{h}" rx="{r}"/></clipPath>
<g clip-path="url(#round)">
  <rect width="{w}" height="{h}" fill="{DESK_2}"/>
  <rect width="{w}" height="{h}" fill="{DESK}" filter="url(#wood)"/>
  <rect width="{w}" height="{h}" fill="#fff" filter="url(#grain)"/>
  <rect width="{w}" height="{h}" fill="url(#lamp)"/>
</g>'''


def paper(x, y, w, h):
    return (f'<g filter="url(#lift)"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{PAPER}"/></g>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="#fff" filter="url(#grain)" opacity=".7"/>')


def kicker(x, y, text, fill, dot=False, dotc=ACCENT, size=11):
    out = t(x + (16 if dot else 0), y, text.upper(), 'Is6', size, fill, track=.16)
    if dot:
        out = (f'<circle cx="{x + 4}" cy="{y - 4}" r="4" fill="{dotc}"/>'
               f'<circle class="ping" cx="{x + 4}" cy="{y - 4}" r="4" fill="none" stroke="{dotc}" stroke-width="2"/>') + out
    return out


def stats(x, y, items, colw, num=34, fill=INK, sub=INK_2, lab=12):
    out, cx = [], x
    for n, label in items:
        out.append(t(f'{cx:.1f}', y, n, 'Fr', num, fill, track=-.02))
        out.append(t(f'{cx:.1f}', y + lab + 10, label, 'Is5', lab, sub))
        cx += max(colw, width(n, 'Fr', num) + 34, width(label, 'Is5', lab) + 26)
    return '\n'.join(out)


def chips(x, y, names, maxw=10_000, fill=INK_2, stroke=RULE, size=11.5):
    """Rounded tags, wrapping to a new row when they don't fit."""
    out, cx, cy = [], x, y
    for n in names:
        w = width(n, 'Is5', size) + 18
        if cx + w > x + maxw:
            cx, cy = x, cy + 30
        out.append(f'<rect x="{cx:.1f}" y="{cy - 15:.1f}" width="{w:.1f}" height="22" rx="11" fill="none" stroke="{stroke}"/>')
        out.append(t(f'{cx + w / 2:.1f}', f'{cy:.1f}', n, 'Is5', size, fill, anchor='middle'))
        cx += w + 6
    return '\n'.join(out)


PING = '''.ping { transform-box: fill-box; transform-origin: center; animation: ping 2.4s ease-out infinite; }
@keyframes ping { 0% { transform: scale(1); opacity: .8; } 80%, 100% { transform: scale(3.4); opacity: 0; } }'''


# ── 1. Header ────────────────────────────────────────────────
NAME = 'Carlos Dorronsoro Málaga'
WORDS = 'Business. Problem. Software.'
LOOP = ['Build', 'Learn', 'Iterate', 'Build']
HEAD_ALT = f'{NAME}. {WORDS} Build, learn, iterate, build.'


def loop(x, y, words, size, fill, arrow):
    """Words joined by drawn arrows (the font subsets have no arrow glyph)."""
    out, cx, aw = [], x, size * 1.15
    for i, w in enumerate(words):
        out.append(t(f'{cx:.1f}', y, w, 'Is5', size, fill))
        cx += width(w, 'Is5', size)
        if i < len(words) - 1:
            ax, ay = cx + size * .45, y - size * .33
            out.append(f'<path d="M{ax:.1f} {ay:.1f} h{aw:.1f} m-{size * .3:.1f} -{size * .26:.1f} '
                       f'l{size * .3:.1f} {size * .26:.1f} l-{size * .3:.1f} {size * .26:.1f}" fill="none" '
                       f'stroke="{arrow}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>')
            cx += aw + size * .9
    return '\n'.join(out)


def header():
    W, H = 880, 300
    b = [desk(W, H)]
    b.append(kicker(48, 62, 'Builder', FOIL))
    b.append(f'<rect x="48" y="76" width="36" height="1.5" fill="{FOIL}" opacity=".7"/>')
    b.append(t(45, 140, NAME, 'Fr', 50, LIGHT, track=-.02))
    b.append(t(47, 184, WORDS, 'FrI', 26, FOIL, track=-.005))
    b.append(loop(48, 224, LOOP, 17, '#ebe5d9cc', FOIL))
    b.append(f'<rect x="48" y="250" width="{W - 96}" height="1" fill="#ebe5d926"/>')
    b.append(t(48, 280, 'Kenna · ApplyBoard · small businesses · Descifrator', 'Is5', 14, '#ebe5d9b3'))
    b.append(t(W - 48, 280, 'carlosdorronsoromalaga.com  →', 'Is5', 14, FOIL, anchor='end'))
    svg('header', W, H, '\n'.join(b), HEAD_ALT)


def header_m():
    W, L = 440, 28
    body = [kicker(L, 50, 'Builder', FOIL)]
    body.append(f'<rect x="{L}" y="64" width="32" height="1.5" fill="{FOIL}" opacity=".7"/>')
    for i, ln in enumerate(['Carlos', 'Dorronsoro Málaga']):
        body.append(t(L - 2, 116 + i * 44, ln, 'Fr', 40, LIGHT, track=-.02))
    body.append(t(L - 1, 206, WORDS, 'FrI', 24, FOIL, track=-.005))
    body.append(loop(L, 248, LOOP, 17, '#ebe5d9cc', FOIL))
    y = 248 + 28
    body.append(f'<rect x="{L}" y="{y:.1f}" width="{W - 2 * L}" height="1" fill="#ebe5d926"/>')
    body.append(t(W - L, f'{y + 30:.1f}', 'carlosdorronsoromalaga.com  →', 'Is5', 14, FOIL, anchor='end'))
    H = int(y + 52)
    svg('header-m', W, H, '\n'.join([desk(W, H)] + body), HEAD_ALT)


# ── 2. Activity (rebuilt every day by .github/workflows/activity.yml) ──
def calendar(path=None):
    """Daily contribution counts for the last year, oldest first."""
    if path:
        data = json.loads(Path(path).read_text())
    else:
        q = ('{ user(login:"%s"){ contributionsCollection{ contributionCalendar{ totalContributions '
             'weeks{ contributionDays{ date contributionCount }}}}}}' % USER)
        req = urllib.request.Request('https://api.github.com/graphql', json.dumps({'query': q}).encode(),
                                     {'Authorization': f'bearer {os.environ["GITHUB_TOKEN"]}',
                                      'Content-Type': 'application/json'})
        data = json.load(urllib.request.urlopen(req, timeout=30))
    cal = data['data']['user']['contributionsCollection']['contributionCalendar']
    days = [(dt.date.fromisoformat(d['date']), d['contributionCount'])
            for w in cal['weeks'] for d in w['contributionDays']]
    return days, cal['totalContributions']


def heat(x, y, days, weeks, cell, gap, label_size=10):
    """A contribution grid in the site's burgundy, newest week on the right.
    Weeks run Sunday to Saturday, as on GitHub; the current week is short."""
    start = len(days) - (days[-1][0].isoweekday() % 7) - 1       # index of the last Sunday
    cols = [days[start:]]
    while len(cols) < weeks and start >= 7:
        start -= 7
        cols.insert(0, days[start:start + 7])
    nz = sorted(c for _, c in days if c)
    q = [nz[int(len(nz) * f)] for f in (.25, .5, .75)] if nz else [1, 2, 3]
    shade = lambda c: 0 if c == 0 else 1 + sum(c > v for v in q)
    fills = ['#1d1c1a12', '#6b213140', '#6b213175', '#6b2131b0', ACCENT]
    out, step, last_month = [], cell + gap, cols[0][0][0].month
    for i, week in enumerate(cols):
        cx = x + i * step
        first = week[0][0]
        if first.month != last_month and i < len(cols) - 1:
            out.append(t(cx, y - 8, first.strftime('%b'), 'Is5', label_size, INK_2))
            last_month = first.month
        for j, (d, c) in enumerate(week):
            out.append(f'<rect x="{cx}" y="{y + j * step}" width="{cell}" height="{cell}" rx="2.5" fill="{fills[shade(c)]}"/>')
    return '\n'.join(out), len(cols) * step - gap


def activity_data(cal_path=None):
    days, year = calendar(cal_path)
    last30 = days[-30:]
    return {
        'days': days,
        'year': year,
        'm30': sum(c for _, c in last30),
        'a30': sum(1 for _, c in last30 if c),
        'updated': f'{days[-1][0].day} {days[-1][0]:%b %Y}',
    }


def activity_alt(d):
    return (f"Activity on GitHub, private repositories included: {d['year']:,} contributions in the last year, "
            f"{d['m30']:,} in the last 30 days, on {d['a30']} of those days. Updated {d['updated']}.")


def activity(d):
    W, H = 880, 250
    px, py, pw, ph = 22, 20, W - 44, H - 40
    b = [desk(W, H), paper(px, py, pw, ph)]
    L = px + 34
    b.append(kicker(L, py + 44, 'On GitHub · every project', ACCENT))
    b.append(t(L - 2, py + 104, f"{d['year']:,}", 'Fr', 56, INK, track=-.02))
    b.append(t(L, py + 128, 'contributions in the last year', 'Is5', 12.5, INK_2))
    b.append(stats(L, py + 174, [(f"{d['m30']:,}", 'last 30 days'), (f"{d['a30']}/30", 'active days')], 0, num=24, lab=11.5))
    gx = px + pw - 34 - 30 * 14 + 3
    g, _ = heat(gx, py + 60, d['days'], 30, 11, 3)
    b.append(g)
    b.append(t(px + pw - 34, py + ph - 22, f"Private repos included · updated {d['updated']}", 'Is4', 11.5, INK_2, anchor='end'))
    svg('activity', W, H, '\n'.join(b), activity_alt(d))


def activity_m(d):
    W = 440
    px, py, pw = 14, 14, W - 28
    L = px + 24
    body = [kicker(L, py + 40, 'On GitHub · every project', ACCENT)]
    body.append(t(L - 2, py + 100, f"{d['year']:,}", 'Fr', 52, INK, track=-.02))
    body.append(t(L, py + 124, 'contributions in the last year', 'Is5', 12.5, INK_2))
    body.append(stats(L, py + 170, [(f"{d['m30']:,}", 'last 30 days'), (f"{d['a30']}/30", 'active days')], 0, num=24, lab=11.5))
    gy = py + 238
    g, _ = heat(L, gy, d['days'], 23, 12, 3)
    body.append(g)
    y = gy + 7 * 15 + 22
    body.append(t(L, f'{y:.1f}', f"Private repos included · updated {d['updated']}", 'Is4', 11.5, INK_2))
    ph = y + 26 - py
    H = int(ph + 2 * py)
    svg('activity-m', W, H, '\n'.join([desk(W, H), paper(px, py, pw, ph)] + body), activity_alt(d))


# ── 3. Kenna ─────────────────────────────────────────────────
KENNA_STATUS = 'In production · for companies · since Sept 2026'
KENNA_LINE = ("A 15-second note in a congress hallway becomes an alert on the right "
              "person's phone, while the visitor is still in the building.")
KENNA_STATS = [('114', 'people captured'), ('70', 'alerts delivered'), ('0', 'lost'), ('0.4 s', 'capture to alert')]
KENNA_FOOT = ('First real use: ESCRS 2026 in London, four days, with an ophthalmology company. '
              'It replaced the lead-capture software the congress rents out, at €800 a licence.')
KENNA_STACK = ['Next.js', 'Neon Postgres', 'Drizzle', 'Web Push', 'Capacitor', 'OpenAI']
KENNA_ALT = ('Kenna, in production for companies since September 2026. Capture, know, and alert: '
             "a 15-second note in a congress hallway becomes an alert on the right person's phone "
             'while the visitor is still in the building. ESCRS 2026, London: 114 people captured, '
             '70 alerts delivered, 0 lost, 0.4 s from capture to alert.')
KENNA_CSS = PING + '''
.note { animation: note 6s cubic-bezier(.3,.7,.2,1) infinite; }
@keyframes note { 0%, 82% { transform: none; opacity: 1; } 88% { transform: none; opacity: 0; } 92% { transform: translateY(-26px); opacity: 0; } 100% { transform: none; opacity: 1; } }
.timer { animation: timer 6s ease infinite; }
@keyframes timer { 0%, 82% { opacity: 1; } 88%, 96% { opacity: 0; } 100% { opacity: 1; } }'''


def kenna_logo(x, y, h):
    raw = (SRC / 'kenna-wordmark-light.svg').read_text()
    inner = re.search(r'<title>.*?</title>(.*)</svg>', raw, re.S).group(1)
    s = h / 132
    return f'<g transform="translate({x} {y:.1f}) scale({s:.4f})">{inner}</g>'


def notification(nx, ny, nw):
    return f'''<g class="note">
  <rect x="{nx}" y="{ny:.1f}" width="{nw}" height="92" rx="14" fill="#f2eee6" opacity=".96"/>
  <rect x="{nx + 10}" y="{ny + 10:.1f}" width="18" height="18" rx="5" fill="#2b2013"/>
  <circle cx="{nx + 23}" cy="{ny + 14:.1f}" r="3.4" fill="#d63a24"/>
  {t(nx + 34, f'{ny + 23:.1f}', 'KENNA', 'Is6', 9.5, '#2b2013', track=.12)}
  {t(nx + nw - 10, f'{ny + 23:.1f}', 'now', 'Is4', 9.5, '#5e5a53', anchor='end')}
  {t(nx + 10, f'{ny + 46:.1f}', 'Someone worth meeting', 'Is6', 11.5, INK)}
  {t(nx + 10, f'{ny + 61:.1f}', 'is at the stand', 'Is6', 11.5, INK)}
  {t(nx + 10, f'{ny + 80:.1f}', 'Dr. A. Ruiz · cataract surgeon', 'Is4', 10.5, INK_2)}
</g>'''


def kenna():
    W, H = 880, 400
    px, py, pw, ph = 22, 20, W - 44, H - 40
    b = [desk(W, H), paper(px, py, pw, ph)]
    L = px + 34
    b.append(kicker(L, py + 44, KENNA_STATUS, ACCENT, dot=True))
    b.append(kenna_logo(L - 4, py + 60, 46))
    b.append(t(L + 218, py + 96, 'Capture, know, and alert.', 'FrI', 22, INK_2))
    b.append(para(L, py + 140, KENNA_LINE, 'Is4', 15.5, INK, 440)[0])
    b.append(f'<rect x="{L}" y="{py + 196}" width="460" height="1" fill="{RULE}"/>')
    b.append(stats(L, py + 238, KENNA_STATS, 0))
    b.append(para(L, py + 294, KENNA_FOOT, 'Is4', 12.5, INK_2, 500, lh=1.42)[0])
    b.append(chips(L, py + 342, KENNA_STACK))

    # the phone, with the alert arriving
    fx, fy, fw, fh = 610, py + 26, 214, 330
    b.append(f'<g filter="url(#lift)"><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="30" fill="#141416"/></g>')
    b.append(f'<rect x="{fx + 8}" y="{fy + 8}" width="{fw - 16}" height="{fh - 16}" rx="23" fill="#232026"/>')
    b.append(f'<rect x="{fx + fw / 2 - 30}" y="{fy + 16}" width="60" height="16" rx="8" fill="#141416"/>')
    b.append(t(fx + fw / 2, fy + 92, '10:42', 'Is5', 46, '#f2eee6', anchor='middle', track=-.02))
    b.append(t(fx + fw / 2, fy + 114, 'Thursday, 11 September', 'Is5', 11.5, '#f2eee6aa', anchor='middle'))
    b.append(notification(fx + 16, fy + 140, fw - 32))
    b.append(f'''<g class="timer">
  <rect x="{fx + fw / 2 - 52}" y="{fy + 254}" width="104" height="26" rx="13" fill="none" stroke="#f2eee640"/>
  {t(fx + fw / 2, fy + 271, 'capture → 0.4 s', 'Is5', 11, '#f2eee6cc', anchor='middle')}
</g>''')
    b.append(f'<rect x="{fx + fw / 2 - 40}" y="{fy + fh - 20}" width="80" height="4" rx="2" fill="#f2eee666"/>')
    svg('kenna', W, H, '\n'.join(b), KENNA_ALT, KENNA_CSS)


def kenna_m():
    W = 440
    px, py, pw = 14, 14, W - 28
    L, R = px + 24, px + pw - 24
    body = [kicker(L, py + 40, 'In production · since Sept 2026', ACCENT, dot=True, size=10.5)]
    body.append(kenna_logo(L - 4, py + 56, 44))
    body.append(t(L, py + 138, 'Capture, know, and alert.', 'FrI', 22, INK_2))
    p, y = para(L, py + 176, KENNA_LINE, 'Is4', 16, INK, R - L)
    body.append(p)
    ny = y + 34
    body.append(f'<rect x="{L}" y="{ny - 8:.1f}" width="{R - L}" height="108" rx="20" fill="#232026"/>')
    body.append(notification(L + 8, ny, R - L - 16))
    y = ny + 100 + 22
    body.append(f'<rect x="{L}" y="{y:.1f}" width="{R - L}" height="1" fill="{RULE}"/>')
    half = (R - L) / 2
    body.append(stats(L, round(y + 46, 1), KENNA_STATS[:2], half, num=32))
    body.append(stats(L, round(y + 112, 1), KENNA_STATS[2:], half, num=32))
    p, y = para(L, y + 172, KENNA_FOOT, 'Is4', 13.5, INK_2, R - L)
    body.append(p)
    body.append(chips(L, y + 40, KENNA_STACK, maxw=R - L))
    ph = y + 40 + 30 + 22 - py
    H = int(ph + 2 * py)
    svg('kenna-m', W, H, '\n'.join([desk(W, H), paper(px, py, pw, ph)] + body), KENNA_ALT, KENNA_CSS)


# ── 4. Business digitalization ───────────────────────────────
BIZ_KICK = 'Helping small businesses go digital'
BIZ = [
    dict(name='Babel Translations', status='Rebuilt · Oct 2026',
         line='A translation agency in Madrid since 1999. Its 2008 site went down in October when the host moved '
              'to PHP 8. I rebuilt it as a static site: same texts, same addresses, nothing to patch.',
         items=[('4', 'languages'), ('92', 'old links kept'), ('0', 'cookies or trackers')]),
    dict(name='A cleaning business', status='In progress',
         line='A self-employed cleaner with clients going back 20 years and no website, only a business card. '
              'Name, brand and a site with one page per service, made to be found on Google and by AI assistants.',
         items=[('20', 'years of clients'), ('0', 'websites before'), ('7', 'service pages')]),
]
BIZ_ALT = ('Helping small businesses go digital. Babel Translations, a translation agency in Madrid since 1999: '
           'its 2008 site went down when the host moved to PHP 8, rebuilt as a static site in 4 languages, keeping '
           '92 old links, with no cookies or trackers. A self-employed cleaner with clients going back 20 years and '
           'no website: name, brand and a site with one page per service, in progress.')


def biz_entry(x, y, w, e, lh=1.45):
    out = [t(x, y, e['name'], 'Fr', 26, INK, track=-.015)]
    sw = width(e['status'], 'Is5', 11) + 18
    out.append(f'<rect x="{x}" y="{y + 14}" width="{sw:.1f}" height="21" rx="10.5" fill="none" stroke="{ACCENT}66"/>')
    out.append(t(f'{x + sw / 2:.1f}', y + 28.5, e['status'], 'Is5', 11, ACCENT, anchor='middle'))
    p, yy = para(x, y + 64, e['line'], 'Is4', 14, INK_2, w, lh=lh)
    out.append(p)
    out.append(stats(x, round(yy + 50, 1), e['items'], w / 3, num=26, lab=11.5))
    return '\n'.join(out), yy + 50 + 22


def business():
    W = 880
    px, py, pw = 22, 20, W - 44
    L = px + 34
    colw = (pw - 68 - 48) / 2
    body, bottom = [kicker(L, py + 44, BIZ_KICK, ACCENT)], 0
    for i, e in enumerate(BIZ):
        x = L + i * (colw + 48)
        out, yy = biz_entry(x, py + 92, colw, e)
        body.append(out)
        bottom = max(bottom, yy)
    ph = bottom + 30 - py
    H = int(ph + 2 * py)
    body.insert(1, f'<rect x="{L + colw + 24}" y="{py + 70}" width="1" height="{ph - 100}" fill="{RULE}"/>')
    svg('business', W, H, '\n'.join([desk(W, H), paper(px, py, pw, ph)] + body), BIZ_ALT)


def business_m():
    W = 440
    px, py, pw = 14, 14, W - 28
    L, R = px + 24, px + pw - 24
    body = [kicker(L, py + 40, BIZ_KICK, ACCENT)]
    y = py + 88
    for i, e in enumerate(BIZ):
        if i:
            body.append(f'<rect x="{L}" y="{y - 34:.1f}" width="{R - L}" height="1" fill="{RULE}"/>')
        out, y = biz_entry(L, round(y, 1), R - L, e)
        body.append(out)
        y += 70
    ph = y - 44 - py
    H = int(ph + 2 * py)
    svg('business-m', W, H, '\n'.join([desk(W, H), paper(px, py, pw, ph)] + body), BIZ_ALT)


# ── 5. ApplyBoard ────────────────────────────────────────────
PIPE_W = 320
AB_LINE = ('Finds offers every day on LinkedIn, Indeed and company sites, scores each one with AI against '
           'a profile and says why, writes a tailored CV and cover letter, and tracks every application.')
AB_STATS = [('28,000+', 'offers scored'), ('10+', 'users'), ('3', 'jobs found through it')]
AB_STACK = ['Python', 'Playwright', 'Supabase', 'Netlify']
AB_ROWS = [('Product Operations', 'Amsterdam · hybrid', '8.6'), ('AI Implementation Lead', 'Madrid', '7.9'),
           ('Strategy & Operations', 'Remote, EU', '6.4')]
AB_ALT = ('ApplyBoard, in use, multi-user: a job search that mostly runs itself. It finds offers every day, '
          'scores each one with AI against a profile, writes a tailored CV and cover letter and tracks every '
          'application. 28,000+ offers scored, 10+ users, 3 jobs found through it.')


def pipeline(x, y, w, cls='run', size=12, r=6, dark=False):
    """find → score → tailor → track, with a dot running along it."""
    line, ring, fill, lab = (('#f2eee633', '#f2eee699', '#232026', '#f2eee699') if dark
                             else (RULE, INK_2, PAPER, INK_2))
    labels = ['find', 'score', 'tailor', 'track']
    gap = w / (len(labels) - 1)
    out = [f'<line x1="{x}" y1="{y + 14}" x2="{x + w}" y2="{y + 14}" stroke="{line}" stroke-width="2"/>']
    for i, lb in enumerate(labels):
        cx = x + i * gap
        out.append(f'<circle cx="{cx:.1f}" cy="{y + 14}" r="{r}" fill="{fill}" stroke="{ring}" stroke-width="1.5"/>')
        out.append(t(f'{cx:.1f}', f'{y + 26 + 2 * r + size * .5:.1f}', lb, 'Is5', size, lab, anchor='middle'))
    out.append(f'<circle class="{cls}" cx="{x}" cy="{y + 14}" r="{r}" fill="{ACCENT}"/>')
    return '\n'.join(out)


def run_css(cls, w):
    return (f'.{cls} {{ animation: {cls} 4.8s cubic-bezier(.5,0,.3,1) infinite; }}\n'
            f'@keyframes {cls} {{ 0% {{ transform: translateX(0); }} 22%, 30% {{ transform: translateX({w / 3:.2f}px); }}\n'
            f'  52%, 60% {{ transform: translateX({w * 2 / 3:.2f}px); }} 82%, 100% {{ transform: translateX({w:.2f}px); }} }}')


def offers(x, y, w):
    """A board of scored offers (sample rows)."""
    out = [t(x, y, 'TODAY · 3 NEW', 'Is6', 9.5, '#f2eee699', track=.14)]
    for i, (role, place, score) in enumerate(AB_ROWS):
        ry = y + 16 + i * 62
        out.append(f'<rect x="{x}" y="{ry:.1f}" width="{w}" height="52" rx="10" fill="#f2eee6" opacity="{.96 - i * .12:.2f}"/>')
        out.append(t(x + 12, f'{ry + 22:.1f}', role, 'Is6', 11.5, INK))
        out.append(t(x + 12, f'{ry + 39:.1f}', place, 'Is4', 10.5, INK_2))
        out.append(t(x + w - 12, f'{ry + 34:.1f}', score, 'Fr', 22, ACCENT, anchor='end'))
    return '\n'.join(out)


def applyboard():
    W, H = 880, 400
    px, py, pw, ph = 22, 20, W - 44, H - 40
    b = [desk(W, H), paper(px, py, pw, ph)]
    L = px + 34
    b.append(kicker(L, py + 44, 'In use · multi-user', ACCENT, dot=True))
    b.append(t(L - 2, py + 98, 'ApplyBoard', 'Fr', 46, INK, track=-.02))
    b.append(t(L, py + 130, 'A job search that mostly runs itself.', 'FrI', 21, INK_2))
    b.append(para(L, py + 170, AB_LINE, 'Is4', 15, INK, 470)[0])
    b.append(f'<rect x="{L}" y="{py + 238}" width="470" height="1" fill="{RULE}"/>')
    b.append(stats(L, py + 280, AB_STATS, 0))
    b.append(chips(L, py + 342, AB_STACK))
    fx, fy, fw, fh = 590, py + 26, 234, 308
    b.append(f'<g filter="url(#lift)"><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="18" fill="#232026"/></g>')
    b.append(offers(fx + 16, fy + 30, fw - 32))
    b.append(pipeline(fx + 30, fy + 230, fw - 60, cls='abrun', size=10, r=5, dark=True))
    b.append(t(fx + fw / 2, fy + fh - 14, 'sample', 'Is4', 9.5, '#f2eee666', anchor='middle'))
    svg('applyboard', W, H, '\n'.join(b), AB_ALT, PING + '\n' + run_css('abrun', fw - 60))


def applyboard_m():
    W = 440
    px, py, pw = 14, 14, W - 28
    L, R = px + 24, px + pw - 24
    body = [kicker(L, py + 40, 'In use · multi-user', ACCENT, dot=True)]
    body.append(t(L - 2, py + 92, 'ApplyBoard', 'Fr', 42, INK, track=-.02))
    body.append(t(L, py + 124, 'A job search that mostly runs itself.', 'FrI', 19, INK_2))
    p, y = para(L, py + 164, AB_LINE, 'Is4', 15.5, INK, R - L)
    body.append(p)
    fy = y + 30
    body.append(f'<rect x="{L}" y="{fy:.1f}" width="{R - L}" height="290" rx="18" fill="#232026"/>')
    body.append(offers(L + 14, fy + 30, R - L - 28))
    body.append(pipeline(L + 34, round(fy + 222, 1), R - L - 68, cls='abrun', size=10, r=5, dark=True))
    body.append(t((L + R) / 2, f'{fy + 276:.1f}', 'sample', 'Is4', 9.5, '#f2eee666', anchor='middle'))
    y = fy + 290 + 54
    body.append(stats(L, round(y, 1), AB_STATS[:2], (R - L) / 2, num=30))
    body.append(stats(L, round(y + 62, 1), AB_STATS[2:], (R - L) / 2, num=30))
    body.append(chips(L, round(y + 126, 1), AB_STACK, maxw=R - L))
    ph = y + 126 + 22 - py
    H = int(ph + 2 * py)
    svg('applyboard-m', W, H, '\n'.join([desk(W, H), paper(px, py, pw, ph)] + body), AB_ALT,
        PING + '\n' + run_css('abrun', R - L - 68))


# ── 6. The World Cup game ────────────────────────────────────
def board(x, y, w):
    """A leaderboard where the second row keeps overtaking the first."""
    out, rows = [], [(.86, 'a'), (.74, 'b'), (.58, '')]
    for i, (frac, cls) in enumerate(rows):
        ry = y + i * 20
        c = f' class="{cls}"' if cls else ''
        bar = ACCENT if i == 0 else '#1d1c1a1f'
        out.append(t(x, ry + 10, str(i + 1), 'Is6', 11, INK_2))
        out.append(f'<g{c}><rect x="{x + 16}" y="{ry}" width="{(w - 60) * frac:.0f}" height="12" rx="6" fill="{bar}"/></g>')
    return '\n'.join(out)


WC = dict(kick='Used live · World Cup 2026', title='World Cup game',
          sub='The office pool, without the spreadsheet.',
          line="A prediction game for companies: everyone's picks, a live leaderboard, a chat and an admin "
               'panel for the results. Three companies ran their own pool during the 2026 World Cup.',
          short='A prediction game for companies, live during the 2026 World Cup.', anim=board,
          items=[('3', 'companies'), ('250+', 'players'), ('< 2', 'weeks to build')],
          stack=['Supabase', 'HTML', 'JavaScript'])
WC_CSS = (
    '.a, .b { animation-duration: 5s; animation-iteration-count: infinite; animation-timing-function: cubic-bezier(.3,.7,.2,1); }\n'
    '.a { animation-name: down; } .b { animation-name: up; }\n'
    '@keyframes down { 0%, 40% { transform: none; } 50%, 90% { transform: translateY(20px); } 100% { transform: none; } }\n'
    '@keyframes up { 0%, 40% { transform: none; } 50%, 90% { transform: translateY(-20px); } 100% { transform: none; } }')
WC_ALT = ('World Cup game: the office pool, without the spreadsheet. A prediction game for companies with a live '
          'leaderboard, used live by 3 companies during the 2026 World Cup, 250+ players, built in under two weeks.')


def small_card(x, y, w, h, c):
    b = [paper(x, y, w, h)]
    L = x + 26
    b.append(kicker(L, y + 38, c['kick'], ACCENT))
    b.append(t(L - 1, y + 80, c['title'], 'Fr', 34, INK, track=-.015))
    b.append(para(L, y + 108, c['short'], 'Is4', 14, INK_2, w - 52)[0])
    b.append(c['anim'](L + 14, y + 150, PIPE_W))
    b.append(stats(L, y + 236, c['items'], (w - 52) / 3, num=28))
    b.append(chips(L, y + h - 20, c['stack']))
    return '\n'.join(b)


def worldcup_wide():
    W, H = 880, 330
    px, py, pw, ph = 22, 20, W - 44, H - 40
    b = [desk(W, H), paper(px, py, pw, ph)]
    L = px + 34
    b.append(kicker(L, py + 44, WC['kick'], ACCENT))
    b.append(t(L - 2, py + 96, WC['title'], 'Fr', 42, INK, track=-.02))
    b.append(t(L, py + 128, WC['sub'], 'FrI', 20, INK_2))
    b.append(para(L, py + 166, WC['line'], 'Is4', 14.5, INK, 480)[0])
    b.append(stats(L, py + 252, WC['items'], 0, num=30))
    fx, fw = 600, 214
    b.append(t(fx, py + 64, 'LEADERBOARD', 'Is6', 10, INK_2, track=.14))
    b.append(f'<g transform="translate({fx} {py + 86}) scale(1.6)">{board(0, 0, 200)}</g>')
    b.append(chips(fx, py + ph - 34, WC['stack'], maxw=fw))
    svg('worldcup-wide', W, H, '\n'.join(b), WC_ALT, WC_CSS)


def worldcup_m():
    W = 440
    px, py, pw = 14, 14, W - 28
    L, R = px + 24, px + pw - 24
    body = [kicker(L, py + 40, WC['kick'], ACCENT, size=10.5)]
    body.append(t(L - 2, py + 90, WC['title'], 'Fr', 38, INK, track=-.02))
    body.append(t(L, py + 120, WC['sub'], 'FrI', 18, INK_2))
    p, y = para(L, py + 158, WC['line'], 'Is4', 15, INK, R - L)
    body.append(p)
    body.append(f'<g transform="translate({L} {y + 34:.1f}) scale(1.5)">{board(0, 0, 220)}</g>')
    y += 34 + 70 + 52
    body.append(stats(L, round(y, 1), WC['items'], (R - L) / 3, num=30))
    body.append(chips(L, round(y + 62, 1), WC['stack'], maxw=R - L))
    ph = y + 62 + 22 - py
    H = int(ph + 2 * py)
    svg('worldcup-m', W, H, '\n'.join([desk(W, H), paper(px, py, pw, ph)] + body), WC_ALT, WC_CSS)


def worldcup():
    """The World Cup card on its own, for the world-cup-game showcase repo."""
    W, H = 460, 336
    b = [desk(W, H), small_card(18, 16, W - 36, H - 32, WC)]
    svg('worldcup', W, H, '\n'.join(b), WC_ALT, WC_CSS, ('Fr', 'Is4', 'Is5', 'Is6'))


# ── 7. Descifrator ───────────────────────────────────────────
DES_KICK = 'In progress · with a genealogist · since Oct 2026'
DES_SUB = 'Family history, from the parish books.'
DES_LINE = ('A genealogist can spend hours in an archive looking for one baptism. FamilySearch has most of the '
            'records, but misses them when a surname is spelled another way.')
DES_STEPS = [
    ('Find', 'Now', 'One search across 9 archives. Spellings and duplicates merged. 3,618 records so far.'),
    ('Read', 'Next', 'A first draft of old handwriting, with every doubt marked for a person to check.'),
    ('Connect', 'Now', 'A family tree where every link cites its source. 693 people in it.'),
]
DES_NEXT = 'Next: from one surname to a whole valley.'
DES_ALT = ('Descifrator, in progress with a genealogist since October 2026: family history from the parish books. '
           'Find: one search across 9 archives, 3,618 records, spellings and duplicates merged. Read, next: a first '
           'draft of old handwriting with every doubt marked. Connect: a family tree where every link cites its '
           'source, 693 people. The right record comes first in 90% of 21 real searches, against 52% on FamilySearch.')
DES_CSS = PING + '''
.grow { transform-box: fill-box; transform-origin: left center; animation: grow 1.6s cubic-bezier(.3,.7,.2,1) .3s both; }
@keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }'''


def steps(x, y, w, gap=58, size=13.5):
    out = []
    for i, (verb, when, text) in enumerate(DES_STEPS):
        ry = y + i * gap
        out.append(t(x, ry, verb, 'Fr', 22, INK, track=-.01))
        out.append(t(x, ry + 18, when.upper(), 'Is6', 9.5, ACCENT if when == 'Now' else INK_2, track=.16))
        out.append(para(x + 100, ry - 3, text, 'Is4', size, INK_2, w - 100, lh=1.4)[0])
    return '\n'.join(out), y + (len(DES_STEPS) - 1) * gap


def bars(x, y, w):
    """How often the right record comes first: Descifrator against FamilySearch."""
    out = [t(x, y, 'RIGHT RECORD FIRST', 'Is6', 9.5, '#f2eee699', track=.14)]
    for i, (name, pct, fill) in enumerate([('Descifrator', 90, ACCENT), ('FamilySearch', 52, '#f2eee655')]):
        ry = y + 40 + i * 58
        out.append(t(x, ry, name, 'Is5', 12, '#f2eee6cc'))
        out.append(t(x + w, ry + 2, f'{pct}%', 'Fr', 26, '#f2eee6', anchor='end'))
        out.append(f'<rect x="{x}" y="{ry + 12}" width="{w}" height="10" rx="5" fill="#f2eee61a"/>')
        out.append(f'<rect class="grow" x="{x}" y="{ry + 12}" width="{w * pct / 100:.1f}" height="10" rx="5" fill="{fill}"/>')
    out.append(t(x, y + 150, '21 real searches, same records', 'Is4', 10.5, '#f2eee688'))
    return '\n'.join(out)


def descifrator():
    W = 880
    px, py, pw = 22, 20, W - 44
    L = px + 34
    b = [kicker(L, py + 44, DES_KICK, ACCENT, dot=True)]
    b.append(t(L - 2, py + 98, 'Descifrator', 'Fr', 46, INK, track=-.02))
    b.append(t(L, py + 130, DES_SUB, 'FrI', 21, INK_2))
    p, y = para(L, py + 170, DES_LINE, 'Is4', 15, INK, 480)
    b.append(p)
    b.append(f'<rect x="{L}" y="{y + 24:.1f}" width="480" height="1" fill="{RULE}"/>')
    s, y = steps(L, y + 62, 480)
    b.append(s)
    b.append(t(L, f'{y + 64:.1f}', DES_NEXT, 'FrI', 17, ACCENT))
    fx, fy, fw, fh = 600, py + 26, 214, 196
    b.append(f'<g filter="url(#lift)"><rect x="{fx}" y="{fy}" width="{fw}" height="{fh}" rx="18" fill="#232026"/></g>')
    b.append(bars(fx + 20, fy + 34, fw - 40))
    b.append(stats(fx + 4, fy + fh + 62, [('3,618', 'records'), ('9', 'archives')], 0, num=30))
    b.append(stats(fx + 4, fy + fh + 132, [('693', 'people in the tree')], 0, num=30))
    ph = y + 64 + 34 - py
    H = int(ph + 2 * py)
    svg('descifrator', W, H, '\n'.join([desk(W, H), paper(px, py, pw, ph)] + b), DES_ALT, DES_CSS)


def descifrator_m():
    W = 440
    px, py, pw = 14, 14, W - 28
    L, R = px + 24, px + pw - 24
    body = [kicker(L, py + 40, 'In progress · since Oct 2026', ACCENT, dot=True, size=10.5)]
    body.append(t(L - 2, py + 92, 'Descifrator', 'Fr', 42, INK, track=-.02))
    body.append(t(L, py + 124, DES_SUB, 'FrI', 19, INK_2))
    p, y = para(L, py + 164, DES_LINE, 'Is4', 15.5, INK, R - L)
    body.append(p)
    fy = y + 30
    body.append(f'<rect x="{L}" y="{fy:.1f}" width="{R - L}" height="196" rx="18" fill="#232026"/>')
    body.append(bars(L + 22, round(fy + 34, 1), R - L - 44))
    y = fy + 196 + 56
    s, y = steps(L, round(y, 1), R - L, gap=76, size=13.5)
    body.append(s)
    body.append(t(L, f'{y + 76:.1f}', DES_NEXT, 'FrI', 17, ACCENT))
    ph = y + 76 + 30 - py
    H = int(ph + 2 * py)
    svg('descifrator-m', W, H, '\n'.join([desk(W, H), paper(px, py, pw, ph)] + body), DES_ALT, DES_CSS)


if __name__ == '__main__':
    args = sys.argv[1:]
    cal = args[args.index('--calendar') + 1] if '--calendar' in args else None
    if 'activity' not in args:
        header(); header_m(); kenna(); kenna_m(); applyboard(); applyboard_m()
        business(); business_m(); descifrator(); descifrator_m()
        worldcup_wide(); worldcup_m(); worldcup()
    d = activity_data(cal)
    activity(d); activity_m(d)
