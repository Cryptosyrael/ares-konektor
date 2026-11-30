"""Vyrobí náhledovou stránku podkladů (videa s titulky, přepisy, test) pro prohlédnutí v prohlížeči.
Použití: python3 vyrobit-nahled.py SLOŽKA_KURZU VÝSTUPNÍ_SOUBOR.html   (videa se berou z podklady-elbot/)"""
import json, os, re, subprocess, sys, unicodedata
from html import escape as e

kurz_dir, cil = sys.argv[1:3]
js = '''const fs=require("fs");const s=fs.readFileSync(process.argv[1],"utf8");
console.log(JSON.stringify(new Function(s+";return {KURZ,ZASADY,MODULY,VIDEA,TEST};")()));'''
D = json.loads(subprocess.run(['node', '-e', js, os.path.join(kurz_dir, 'content.js')], capture_output=True, text=True, check=True).stdout)
KURZ, ZASADY, MODULY, VIDEA, TEST = D['KURZ'], D['ZASADY'], D['MODULY'], D['VIDEA'], D['TEST']
JMENA = {'L': 'Honza', 'O': 'Ozvěna', 'J': 'Paní Jana', 'T': 'Pan Tomáš', 'CH': 'Chatbot (píše)', 'TIT': 'Marie'}
def slug(id, nazev):
    t = unicodedata.normalize('NFD', nazev.lower()).encode('ascii', 'ignore').decode()
    return id.replace('.', '-') + '-' + re.sub(r'[^a-z0-9]+', '-', t).strip('-')
def delka(s):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', os.path.join(kurz_dir, 'podklady-elbot', 'videa', s + '.mp4')], capture_output=True, text=True)
    t = round(float(r.stdout)); return '%d:%02d' % (t // 60, t % 60)

def vtt(s):
    # titulky se do stránky vkládají přímo (soubory .vtt hostitel náhledu neservíruje)
    def sek(t): hh, mm, ss = t.split(':'); return round(int(hh) * 3600 + int(mm) * 60 + float(ss), 3)
    cues = []
    for blok in open(os.path.join(kurz_dir, 'podklady-elbot', 'titulky', s + '.vtt'), encoding='utf-8').read().split('\n\n'):
        r = blok.strip().split('\n')
        i = next((k for k, x in enumerate(r) if '-->' in x), None)
        if i is None: continue
        a, b = r[i].split(' --> '); cues.append([sek(a), sek(b), '\n'.join(r[i + 1:])])
    return cues
TITULKY = {}
h = []
h.append('''<title>Stroj, který naslouchá – podklady</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Next:wght@400;600;700&family=Montserrat:wght@700;800&display=swap">
<style>
/* Rozvržení: jeden čtecí sloupec; videa jdou za sebou v pořadí kurzu, pod každým přepis, na konci test a seznam souborů. */
:root{--bg:#FFFFFF;--panel:#F1F7F6;--ink:#111111;--muted:#52605E;--line:#CFDAD8;--teal:#0E8177;--teal-soft:#E3F6F4;--coral:#C8323E;--ok-bg:#DDF3EC;
  --head:'Montserrat','Arial Black','Segoe UI',sans-serif;--body:'Atkinson Hyperlegible Next','Atkinson Hyperlegible','Segoe UI',Arial,sans-serif}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#101615;--panel:#18211F;--ink:#EEF4F3;--muted:#A3B3B0;--line:#2F3D3A;--teal:#4FCFC2;--teal-soft:#16302D;--coral:#FF8A93;--ok-bg:#173A31;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#101615;--panel:#18211F;--ink:#EEF4F3;--muted:#A3B3B0;--line:#2F3D3A;--teal:#4FCFC2;--teal-soft:#16302D;--coral:#FF8A93;--ok-bg:#173A31;color-scheme:dark}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--ink);font-family:var(--body);font-size:17px;line-height:1.55;margin:0}
.wrap{max-width:900px;margin:0 auto;padding-block:28px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));display:flex;flex-direction:column;gap:40px}
h1,h2,h3{font-family:var(--head);line-height:1.2;margin:0;text-wrap:balance}
h1{font-size:clamp(1.7rem,4.5vw,2.4rem);font-weight:800}
h2{font-size:1.35rem;font-weight:800}
h3{font-size:1.1rem;font-weight:700}
p{margin:0}
.kicker{font-family:var(--head);font-weight:700;font-size:.74rem;letter-spacing:.09em;text-transform:uppercase;color:var(--teal)}
header{display:flex;flex-direction:column;gap:12px}
header p{max-width:65ch;color:var(--muted)}
nav{display:flex;flex-wrap:wrap;gap:8px}
nav a{font-family:var(--head);font-weight:700;font-size:.82rem;text-decoration:none;color:var(--ink);border:2px solid var(--line);border-radius:999px;padding:6px 14px}
nav a:hover,nav a:focus-visible{border-color:var(--teal);color:var(--teal)}
section{display:flex;flex-direction:column;gap:22px}
.modul{display:flex;flex-direction:column;gap:6px;border-top:3px solid var(--ink);padding-top:14px}
.modul p{color:var(--muted);max-width:65ch}
article{display:flex;flex-direction:column;gap:12px}
.vh{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px}
.vh .meta{color:var(--muted);font-size:.9rem;font-variant-numeric:tabular-nums}
video{display:block;width:100%;max-width:100%;aspect-ratio:16/9;background:var(--teal-soft);border:2px solid var(--line);border-radius:12px}
.zasada{background:var(--teal-soft);border-radius:10px;padding:10px 14px;max-width:70ch}
.zasada b{font-family:var(--head)}
details{border:2px solid var(--line);border-radius:10px}
summary{cursor:pointer;padding:10px 14px;font-family:var(--head);font-weight:700;font-size:.9rem}
summary:focus-visible,a:focus-visible{outline:3px solid var(--teal);outline-offset:2px}
.prepis{padding:2px 14px 14px;display:flex;flex-direction:column;gap:8px;max-width:72ch}
.prepis b{font-family:var(--head);font-size:.85em;margin-right:6px}
.otazka{background:var(--panel);border-radius:10px;padding:12px 14px;display:flex;flex-direction:column;gap:6px}
ol.moz{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px}
ol.moz li{display:flex;gap:10px;align-items:baseline;padding:6px 10px;border-radius:8px;border:1px solid var(--line)}
ol.moz li.ok{background:var(--ok-bg);border-color:var(--teal);font-weight:600}
ol.moz .p{font-family:var(--head);font-weight:800;min-width:1.2em}
ol.moz .zn{margin-left:auto;font-family:var(--head);font-size:.72rem;letter-spacing:.06em;color:var(--teal);white-space:nowrap}
.fb{color:var(--muted);font-size:.92rem}
.q{display:flex;flex-direction:column;gap:8px;padding-bottom:18px;border-bottom:1px solid var(--line)}
.q .typ{color:var(--muted);font-size:.85rem}
table{border-collapse:collapse;width:100%;font-size:.94rem}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-family:var(--head);font-size:.78rem;letter-spacing:.05em;text-transform:uppercase;color:var(--muted)}
td code{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.88em;overflow-wrap:anywhere}
.tw{overflow-x:auto}
.pozn{border-left:4px solid var(--coral);padding:8px 14px;background:var(--panel);border-radius:0 10px 10px 0;max-width:70ch}
</style>
<div class="wrap">
<header>
  <span class="kicker">Podklady pro Elbot · @ZADATEL@</span>
  <h1>@NAZEV@</h1>
  <p>Všechna videa kurzu mimo webový modul, v pořadí, v jakém jdou za sebou. Titulky se zapínají tlačítkem CC přímo v přehrávači. Pod každým videem je přepis, na konci stránky závěrečný test a seznam souborů v balíčku.</p>
  <nav aria-label="Části stránky">@NAV@<a href="#test">Závěrečný test</a><a href="#soubory">Soubory</a></nav>
</header>'''.replace('@ZADATEL@', e(KURZ['zadatel'])).replace('@NAZEV@', e(KURZ['nazev'])).replace('@NAV@', ''.join('<a href="#modul-%d">Modul %d</a>' % (m['c'], m['c']) for m in MODULY if m['videa'])))

h.append('<p class="pozn"><b>Čtyři věty Ozvěny zatím nemají hlas</b> (konec videí 2.1, 2.2, 2.3 a jedna věta ve 3.3). V tom místě se věta ukáže jen jako text v obraze. Po dodání nahrávek se tato videa vyrobí znovu.</p>')

for m in MODULY:
    if not m['videa']: continue
    h.append('<section id="modul-%d"><div class="modul"><span class="kicker">Modul %d · %s</span><h2>%s</h2><p>%s</p></div>' % (m['c'], m['c'], e(m['cas']), e(m['nazev']), e(m['popis'])))
    for id in m['videa']:
        v = VIDEA[id]; s = slug(id, v['nazev'])
        h.append('<article><div class="vh"><h3>Video %s · %s</h3><span class="meta">%s · %s.mp4</span></div>' % (id, e(v['nazev']), delka(s), s))
        h.append('<video id="video-%s" controls preload="none" playsinline poster="nahledy/%s.jpg"><source src="videa/%s.mp4" type="video/mp4"></video>' % (id.replace('.', '-'), s, s))
        TITULKY[id.replace('.', '-')] = vtt(s)
        if v.get('zasada'):
            z = ZASADY[v['zasada'] - 1]; h.append('<p class="zasada"><b>Zásada %d: %s.</b> %s</p>' % (z['c'], e(z['nazev']), e(z['text'])))
        h.append('<details><summary>Přepis videa</summary><div class="prepis">')
        for r in v['repliky']:
            h.append('<p><b>%s:</b>%s</p>' % (JMENA[r['kdo']], e(r['text'])))
            if r.get('pauza') and v.get('otazka'):
                q = v['otazka']
                h.append('<div class="otazka"><span class="kicker">Otázka ve videu</span><p><b>%s</b></p><ol class="moz">' % e(q['text']))
                for o in q['moznosti']:
                    h.append('<li%s><span class="p">%s</span><span>%s <span class="fb">– %s</span></span>%s</li>' % (' class="ok"' if o['spravne'] else '', o['p'], e(o['text']), e(o['zv']), '<span class="zn">SPRÁVNĚ</span>' if o['spravne'] else ''))
                h.append('</ol></div>')
        h.append('</div></details></article>')
    h.append('</section>')

def moznosti(q):
    if q['typ'] == 'pravda': return [('Pravda', q['spravne'] is True), ('Nepravda', q['spravne'] is False)]
    return [(s, k == q['spravne']) for k, s in enumerate(q.get('ukazka') or q['moznosti'])]
TYP = {'vyber': 'Vyberte odpověď', 'pravda': 'Pravda, nebo nepravda?', 'chyba': 'Najděte chybu'}
h.append('<section id="test"><div class="modul"><span class="kicker">Modul 4</span><h2>Závěrečný test</h2><p>%d otázek, u každé jedna správná odpověď. Ke splnění je potřeba %d správných (%d %%).</p></div>' % (len(TEST), KURZ['hraniceTestu'], round(100 * KURZ['hraniceTestu'] / len(TEST))))
for n, q in enumerate(TEST, 1):
    h.append('<div class="q"><span class="typ">Otázka %d · %s · zásada %d: %s</span><p><b>%s</b></p><ol class="moz">' % (n, TYP[q['typ']], q['zasada'], e(ZASADY[q['zasada'] - 1]['nazev']), e(q['text'])))
    for k, (t, ok) in enumerate(moznosti(q)):
        h.append('<li%s><span class="p">%s</span><span>%s</span>%s</li>' % (' class="ok"' if ok else '', chr(65 + k), e(t), '<span class="zn">SPRÁVNĚ</span>' if ok else ''))
    h.append('</ol><p class="fb"><b>Po správné odpovědi:</b> %s</p><p class="fb"><b>Po chybné odpovědi:</b> %s</p></div>' % (e(q['ok']), e(q['chyba'])))
h.append('</section>')

h.append('''<section id="soubory"><div class="modul"><span class="kicker">Balíček ke stažení</span><h2>Soubory v ZIPu</h2><p>Z této stránky se soubory stáhnout nedají. Všechny jsou v souboru stroj-ktery-nasloucha-podklady-elbot.zip a v repozitáři ve složce kurz-ai/podklady-elbot.</p></div>
<div class="tw"><table><thead><tr><th>Složka</th><th>Soubory</th><th>K čemu</th></tr></thead><tbody>
<tr><td><code>videa/</code></td><td>7 × MP4, 1920 × 1080</td><td>Videa bez vypálených titulků</td></tr>
<tr><td><code>titulky/</code></td><td>7 × VTT</td><td>České titulky, stejný název jako video</td></tr>
<tr><td><code>nahledy/</code></td><td>7 × JPG</td><td>Náhledový obrázek ke každému videu</td></tr>
<tr><td><code>texty/</code></td><td><code>texty-kurzu.docx</code></td><td>Všechny texty kurzu včetně přepisů</td></tr>
<tr><td><code>kviz/</code></td><td><code>zaverecny-test.docx</code><br><code>zaverecny-test-moodle.xml</code><br><code>zaverecny-test-aiken.txt</code><br><code>otazky-k-videim-moodle.xml</code></td><td>Test k importu nebo k ručnímu vložení; otázky z videí zvlášť</td></tr>
</tbody></table></div></section>
</div>''')
h.append('<script>\nconst TITULKY = ' + json.dumps(TITULKY, ensure_ascii=False) + ';\nfor (const [id, cues] of Object.entries(TITULKY)) {\n  const v = document.getElementById("video-" + id); if (!v || !window.VTTCue) continue;\n  const t = v.addTextTrack("subtitles", "Čeština", "cs");\n  for (const [a, b, text] of cues) t.addCue(new VTTCue(a, b, text));\n  t.mode = "showing";\n}\n</script>')
open(cil, 'w', encoding='utf-8').write('\n'.join(h))
print('náhled:', cil, round(os.path.getsize(cil) / 1024), 'kB')
