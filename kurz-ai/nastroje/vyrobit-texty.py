"""Vyrobí z content.js textové podklady pro vložení kurzu do jiné platformy (Elbot/Moodle):
texty kurzu (DOCX), závěrečný test (DOCX, Moodle XML, Aiken TXT) a otázky k videím (Moodle XML).
Použití: python3 vyrobit-texty.py SLOŽKA_KURZU VÝSTUPNÍ_SLOŽKA"""
import json, os, re, subprocess, sys, unicodedata
from xml.sax.saxutils import escape
from docx import Document
from docx.shared import Pt, RGBColor

kurz_dir, out = sys.argv[1:3]
js = '''const fs=require("fs");const s=fs.readFileSync(process.argv[1],"utf8");
console.log(JSON.stringify(new Function(s+";return {KURZ,ZASADY,PRINOSY,USKALI,MODULY,VIDEA,TEST};")()));'''
D = json.loads(subprocess.run(['node', '-e', js, os.path.join(kurz_dir, 'content.js')], capture_output=True, text=True, check=True).stdout)
KURZ, ZASADY, MODULY, VIDEA, TEST = D['KURZ'], D['ZASADY'], D['MODULY'], D['VIDEA'], D['TEST']
JMENA = {'L': 'Honza', 'O': 'Ozvěna', 'J': 'Paní Jana', 'T': 'Pan Tomáš', 'CH': 'Chatbot (píše)', 'TIT': 'Marie'}

def slug(id, nazev):
    t = unicodedata.normalize('NFD', nazev.lower()).encode('ascii', 'ignore').decode()
    return id.replace('.', '-') + '-' + re.sub(r'[^a-z0-9]+', '-', t).strip('-')

def novy(titul):
    d = Document(); st = d.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(11.5)
    d.core_properties.title = titul; d.core_properties.author = KURZ['zadatel']
    return d
def zelene(par, text):
    r = par.add_run(text); r.bold = True; r.font.color.rgb = RGBColor(0x0B, 0x7A, 0x5A); return r

for x in ('texty', 'kviz'): os.makedirs(os.path.join(out, x), exist_ok=True)

# ================= texty kurzu =================
d = novy(KURZ['nazev'] + ' – texty kurzu')
d.add_heading(KURZ['nazev'], 0)
d.add_paragraph(KURZ['podtitul'])
d.add_paragraph('Informační online kurz · 4 moduly · asi 45 minut · ' + KURZ['zadatel'])
d.add_paragraph('Tento dokument obsahuje všechny texty kurzu v pořadí, v jakém jdou za sebou: úvod, moduly, přepisy videí, otázky ve videích, čtyři zásady a kontakty. Videa jsou ve složce „videa“, titulky ve složce „titulky“ (stejný název souboru).')
d.add_heading('Úvod kurzu', 1)
d.add_paragraph('Pojďme se společně podívat, jak se s umělou inteligencí povídá. Ukážeme si, kdy vám může pomoci a kdy je lepší zavolat člověku. Kurzem vás provedou dvě animované postavy: vypravěč Honza a Ozvěna, program, na kterém si ukážeme, co umělá inteligence umí a neumí.')
for t in ['Kurz zabere asi 45 minut. Můžete ho kdykoli přerušit a vrátit se.', 'Ve videích druhého modulu umělá inteligence záměrně chybuje. Zkuste odhalit, kde.', 'Hlasy ve videích jsou vytvořeny počítačem.', 'Kurz informuje. Neléčí a neposkytuje poradenství. Pokud je vám dlouho těžko, obraťte se na blízkého člověka, praktického lékaře nebo krizovou linku.']:
    d.add_paragraph(t, style='List Bullet')
d.add_heading('Obsah kurzu', 2)
for m in MODULY:
    p = d.add_paragraph(style='List Number'); p.add_run('Modul %d: %s' % (m['c'], m['nazev'])).bold = True
    p.add_run(' (%s). %s' % (m['cas'], m['popis']))
d.add_heading('Dvě strany téhož rozhovoru', 2)
d.add_paragraph('Rozhovor s umělou inteligencí není ani zázrak, ani hrozba. U každého tématu proto ukazujeme obě strany: co člověku skutečně přináší a kde je třeba zpozornět.')
for nadpis, seznam in (('Přínosy', D['PRINOSY']), ('Úskalí', D['USKALI'])):
    d.add_heading(nadpis, 3)
    for t, s in seznam:
        p = d.add_paragraph(style='List Bullet'); p.add_run(t + '. ').bold = True; p.add_run(s)

def zasady(doc):
    for z in ZASADY:
        p = doc.add_paragraph(); p.add_run('Zásada %d: %s. ' % (z['c'], z['nazev'])).bold = True; p.add_run(z['text'])
        p.add_run(' (video %s)' % z['video']).italic = True

for m in MODULY:
    d.add_page_break()
    d.add_heading('Modul %d: %s' % (m['c'], m['nazev']), 1)
    d.add_paragraph('%s · %s' % (m['cas'], m['popis']))
    if m['c'] == 2: d.add_paragraph('Ve všech třech ukázkách jsou odpovědi chatbota záměrně chybné. Po každé ukázce se video zastaví a Ozvěna položí otázku.')
    for id in m['videa']:
        v = VIDEA[id]
        d.add_heading('Video %s · %s' % (id, v['nazev']), 2)
        p = d.add_paragraph(); p.add_run('Soubor: ').bold = True; p.add_run('videa/%s.mp4, titulky/%s.vtt' % (slug(id, v['nazev']), slug(id, v['nazev'])))
        p = d.add_paragraph(); p.add_run('Upozornění u videa: ').bold = True; p.add_run(v['upozorneni'])
        if v.get('zasada'):
            z = ZASADY[v['zasada'] - 1]; p = d.add_paragraph(); p.add_run('Zásada %d: %s. ' % (z['c'], z['nazev'])).bold = True; p.add_run(z['text'])
        d.add_heading('Přepis', 3)
        for r in v['repliky']:
            p = d.add_paragraph(); p.add_run(JMENA[r['kdo']] + ': ').bold = True; p.add_run(r['text'])
            if r.get('pauza') and v.get('otazka'):
                q = v['otazka']
                p = d.add_paragraph(); p.add_run('Otázka ve videu: ').bold = True; p.add_run(q['text'])
                for o in q['moznosti']:
                    p = d.add_paragraph(style='List Bullet')
                    if o['spravne']: zelene(p, '%s) %s  ✔ SPRÁVNĚ' % (o['p'], o['text']))
                    else: p.add_run('%s) %s' % (o['p'], o['text']))
                    p.add_run(' – zpětná vazba: ' + o['zv']).italic = True
    if m['c'] == 3:
        d.add_heading('Kam se obrátit', 2)
        p = d.add_paragraph(style='List Bullet'); p.add_run('Blízký člověk. ').bold = True; p.add_run('Stačí jedna věta: „Poslední dobou je mi těžko a potřebuji si promluvit.“')
        p = d.add_paragraph(style='List Bullet'); p.add_run('Praktický lékař. ').bold = True; p.add_run('Vyslechne vás a podle potřeby pošle k odborníkovi.')
        for k in KURZ['kontakty']:
            p = d.add_paragraph(style='List Bullet'); p.add_run(k['nazev'] + ': ').bold = True; p.add_run(k['cislo'] + (' · ' + k['pozn'] if k.get('pozn') else ''))
        p = d.add_paragraph(style='List Bullet'); p.add_run('Ohrožení života: ').bold = True; p.add_run('158 nebo 112')
        d.add_heading('Chcete vědět víc?', 3)
        for o in KURZ['odkazy']: d.add_paragraph('%s – %s' % (o['text'], o['url']), style='List Bullet')
    if m['c'] == 4:
        d.add_paragraph('Prošli jsme spolu sedm videí. Než začnete test, projděte si ještě jednou čtyři zásady. V testu se k nim vrátíme.')
        d.add_heading('Čtyři zásady', 2); zasady(d)
        d.add_heading('Co upozorňuje odborná obec', 3)
        for t in ['Chatboty nebyly vytvořeny k péči o duševní zdraví a nemají ji nahrazovat. Jako doplněk mohou pomoci.', 'Často jsou nastavené tak, aby uživateli přitakávaly. Příjemné to je, ale může to upevňovat zkreslené představy.', 'Vztah s AI je jednostranný, i když se tak nejeví. V krizi je její reakce nespolehlivá.', 'Varovné signály: dávám chatbotu přednost před lidmi, tajím, že ho používám, trávím s ním příliš času.']:
            d.add_paragraph(t, style='List Bullet')
        d.add_paragraph('Zdroj: American Psychological Association, Health Advisory on the Use of Generative AI Chatbots and Wellness Applications for Mental Health (listopad 2025). Doporučení vznikla pro americké prostředí a jsou zde použita jako obecný odborný rámec.')
        d.add_heading('Závěrečný test', 2)
        d.add_paragraph('Deset otázek ve třech podobách: výběr z možností, pravda či nepravda a hledání chyby v krátké ukázce. Test lze kdykoli opakovat. Ke splnění je potřeba %d správných odpovědí z %d. Znění otázek je ve složce „kviz“.' % (KURZ['hraniceTestu'], len(TEST)))
d.save(os.path.join(out, 'texty', 'texty-kurzu.docx'))

# ================= závěrečný test =================
def moznosti(q):
    if q['typ'] == 'pravda': return [('Pravda', q['spravne'] is True), ('Nepravda', q['spravne'] is False)]
    return [(s, k == q['spravne']) for k, s in enumerate(q.get('ukazka') or q['moznosti'])]
TYP = {'vyber': 'Vyberte odpověď', 'pravda': 'Pravda, nebo nepravda?', 'chyba': 'Najděte chybu'}
d = novy(KURZ['nazev'] + ' – závěrečný test')
d.add_heading('Závěrečný test', 0)
d.add_paragraph('Kurz „%s“. %d otázek, každá má jednu správnou odpověď. Ke splnění je potřeba %d správných odpovědí (%d %%). Správná možnost je označena zeleně a slovem SPRÁVNĚ.' % (KURZ['nazev'], len(TEST), KURZ['hraniceTestu'], round(100 * KURZ['hraniceTestu'] / len(TEST))))
for n, q in enumerate(TEST, 1):
    d.add_heading('Otázka %d (%s · zásada %d: %s)' % (n, TYP[q['typ']], q['zasada'], ZASADY[q['zasada'] - 1]['nazev']), 2)
    d.add_paragraph(q['text']).runs[0].bold = True
    for k, (t, ok) in enumerate(moznosti(q)):
        p = d.add_paragraph(); pis = chr(65 + k) + ') '
        if ok: zelene(p, pis + t + '  ✔ SPRÁVNĚ')
        else: p.add_run(pis + t)
    p = d.add_paragraph(); p.add_run('Po správné odpovědi: ').italic = True; p.add_run(q['ok'])
    p = d.add_paragraph(); p.add_run('Po chybné odpovědi: ').italic = True; p.add_run(q['chyba'])
d.save(os.path.join(out, 'kviz', 'zaverecny-test.docx'))

def cdata(t): return '<![CDATA[<p>' + escape(t) + '</p>]]>'
def xml_otazka(nazev, text, mozn, ok_fb, ko_fb):
    x = ['<question type="multichoice">', ' <name><text>%s</text></name>' % escape(nazev), ' <questiontext format="html"><text>%s</text></questiontext>' % cdata(text),
         ' <defaultgrade>1</defaultgrade><penalty>0</penalty><single>true</single><shuffleanswers>false</shuffleanswers><answernumbering>ABCD</answernumbering>']
    for t, ok, fb in mozn:
        x.append(' <answer fraction="%d" format="html"><text>%s</text><feedback format="html"><text>%s</text></feedback></answer>' % (100 if ok else 0, cdata(t), cdata(fb or (ok_fb if ok else ko_fb))))
    return '\n'.join(x + ['</question>'])
def xml_soubor(cesta, kategorie, otazky):
    with open(cesta, 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<quiz>\n<question type="category"><category><text>$course$/top/%s</text></category></question>\n' % escape(kategorie))
        f.write('\n'.join(otazky) + '\n</quiz>\n')
xml_soubor(os.path.join(out, 'kviz', 'zaverecny-test-moodle.xml'), KURZ['nazev'] + ' – závěrečný test',
           [xml_otazka('Test %02d' % n, q['text'], [(t, ok, None) for t, ok in moznosti(q)], q['ok'], q['chyba']) for n, q in enumerate(TEST, 1)])
xml_soubor(os.path.join(out, 'kviz', 'otazky-k-videim-moodle.xml'), KURZ['nazev'] + ' – otázky k videím',
           [xml_otazka('Video %s – %s' % (id, v['nazev']), v['otazka']['text'], [(o['text'], o['spravne'], ('Správně. ' if o['spravne'] else '') + o['zv']) for o in v['otazka']['moznosti']], '', '')
            for id, v in VIDEA.items() if v.get('otazka')])
with open(os.path.join(out, 'kviz', 'zaverecny-test-aiken.txt'), 'w', encoding='utf-8') as f:
    for q in TEST:
        m = moznosti(q); f.write(q['text'].replace('\n', ' ') + '\n')
        for k, (t, ok) in enumerate(m): f.write('%s. %s\n' % (chr(65 + k), t))
        f.write('ANSWER: %s\n\n' % chr(65 + [ok for _, ok in m].index(True)))
print('texty a kvíz hotové:', sorted(os.listdir(os.path.join(out, 'texty')) + os.listdir(os.path.join(out, 'kviz'))))
