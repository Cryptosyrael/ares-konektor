"""Složí natočené video (výstup natoc-video.js) do MP4 + titulků VTT + náhledu.
Použití: python3 slozit-video.py SLOŽKA_ZÁZNAMU SLOŽKA_AUDIO VÝSTUPNÍ_SLOŽKA NÁZEV_SOUBORU
Obraz: snímky s časovými značkami. Zvuk: smíchá se z nahrávek přesně podle protokolu přehrávání."""
import json, os, re, subprocess, sys
import numpy as np

zaznam, audio_dir, out, nazev = sys.argv[1:5]
SR = 48000
d = json.load(open(os.path.join(zaznam, 'protokol.json')))
t0 = d['zlog'][0]['t']; tk = d['konec']; delka = (tk - t0) / 1000

# ---------- obraz ----------
sn = sorted(d['snimky'], key=lambda s: s['t'])
pred = [s for s in sn if s['t'] <= t0]; po = [s for s in sn if t0 < s['t'] <= tk]
rada = ([dict(pred[-1], t=t0)] if pred else []) + po
with open(os.path.join(zaznam, 'snimky.txt'), 'w') as f:
    for a, b in zip(rada, rada[1:] + [dict(t=tk)]):
        f.write(f"file 'snimky/{a['soubor']}'\nduration {max(0.001, (b['t'] - a['t']) / 1000):.4f}\n")
    f.write(f"file 'snimky/{rada[-1]['soubor']}'\n")

# ---------- zvuk ----------
cache = {}
def nacti(soubor):
    if soubor not in cache:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(audio_dir, soubor), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
        cache[soubor] = np.frombuffer(r.stdout, dtype=np.float32)
    return cache[soubor]
mix = np.zeros(int((delka + 1) * SR), dtype=np.float32)
otevrene = {}
useky = []
for e in sorted(d['alog'], key=lambda e: e['t']):
    if e['ev'] == 'play': otevrene[e['soubor']] = e
    elif e['soubor'] in otevrene:
        p = otevrene.pop(e['soubor']); useky.append((p, e['t']))
for p in otevrene.values(): useky.append((p, None))
for p, konec in useky:
    x = nacti(p['soubor'])
    if not len(x): continue
    od = int(p['ct'] * SR)
    n = int(((konec - p['t']) / 1000) * SR) if konec else len(x) - od
    if p['loop']: kus = np.resize(np.roll(x, -od), n) if n > 0 else x[:0]
    else: kus = x[od:od + max(0, n)]
    kus = kus.copy(); k = min(240, len(kus) // 2)
    if k: kus[:k] *= np.linspace(0, 1, k); kus[-k:] *= np.linspace(1, 0, k)
    zac = int(((p['t'] - t0) / 1000) * SR)
    if zac < 0: kus = kus[-zac:]; zac = 0
    kus = kus[:max(0, len(mix) - zac)]
    mix[zac:zac + len(kus)] += kus
mix = np.clip(mix, -0.98, 0.98)[:int(delka * SR)]
wav = os.path.join(zaznam, 'zvuk.f32')
mix.tofile(wav)

os.makedirs(os.path.join(out, 'videa'), exist_ok=True); os.makedirs(os.path.join(out, 'titulky'), exist_ok=True); os.makedirs(os.path.join(out, 'nahledy'), exist_ok=True)
mp4 = os.path.join(out, 'videa', nazev + '.mp4')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', 'snimky.txt', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', 'zvuk.f32',
                '-vf', 'fps=25,scale=1920:1080,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-c:a', 'aac', '-b:a', '128k', '-ac', '2',
                '-t', f'{delka:.3f}', '-movflags', '+faststart', os.path.abspath(mp4)], cwd=zaznam, check=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '1.5', '-i', mp4, '-frames:v', '1', '-q:v', '3', os.path.join(out, 'nahledy', nazev + '.jpg')], check=True)

# ---------- titulky ----------
def cas(s):
    s = max(0, s); return f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{s % 60:06.3f}"
def kousky(text, limit=84):
    vety = re.findall(r'[^.!?…]+[.!?…]*[“"]?\s*', text) or [text]
    casti, akt = [], ''
    for v in vety:
        if akt and len(akt) + len(v) > limit: casti.append(akt.strip()); akt = ''
        while len(v) > limit:                      # dlouhá věta: dělit u čárky, jinak u mezery
            i = v.rfind(', ', 0, limit); i = i + 1 if i > limit * 0.4 else v.rfind(' ', 0, limit)
            casti.append((akt + v[:i]).strip()); akt = ''; v = v[i:].lstrip()
        akt += v
    if akt.strip(): casti.append(akt.strip())
    return casti
def zalom(t):
    if len(t) <= 42: return t
    i = min((j for j, c in enumerate(t) if c == ' '), key=lambda j: abs(j - len(t) / 2))
    return t[:i] + '\n' + t[i + 1:]
def konec_zvuku(kod, od):
    c = [e['t'] for e in d['alog'] if e['ev'] in ('ended', 'pause') and e['t'] > od and e['soubor'] in (kod + '.mp3', kod + '-hlas.mp3')]
    return min(c) if c else None
z = d['zlog']; cues = []
for i, e in enumerate(z):
    if e['typ'] not in ('sub', 'odpoved') or (e['typ'] == 'odpoved' and not e.get('kod')): continue
    dalsi = z[i + 1]['t'] if i + 1 < len(z) else tk
    kz = konec_zvuku(e['kod'], e['t']) if e.get('kod') else None
    a = (e['t'] - t0) / 1000 + 0.05; b = (min(dalsi - 150, (kz + 400) if kz else dalsi) - t0) / 1000
    kdo = e.get('kdo', 'Ozvěna'); kdo = 'Chatbot píše' if kdo == 'Chatbot' else kdo
    ks = kousky(e['text']); celkem = sum(len(k) for k in ks); t = a
    for j, k in enumerate(ks):
        dl = (b - a) * len(k) / celkem
        cues.append((t, t + dl - 0.04, (kdo + ': ' if j == 0 else '') + k)); t += dl
with open(os.path.join(out, 'titulky', nazev + '.vtt'), 'w', encoding='utf-8') as f:
    f.write('WEBVTT\n\n')
    for n, (a, b, t) in enumerate(cues, 1): f.write(f"{n}\n{cas(a)} --> {cas(b)}\n{zalom(t)}\n\n")
print(nazev, f'{delka:.1f} s, snímků {len(rada)}, titulků {len(cues)}, {os.path.getsize(mp4) / 1e6:.1f} MB')
