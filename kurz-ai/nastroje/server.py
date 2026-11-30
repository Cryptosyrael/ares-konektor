"""Místní zkušební server s podporou Range (bez ní prohlížeč neumí převíjet zvuk).
Použití: python3 server.py /cesta/ke/slozce [port]"""
import os, re, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

class H(SimpleHTTPRequestHandler):
    def send_head(self):
        rozsah = self.headers.get('Range')
        cesta = self.translate_path(self.path)
        if not rozsah or not os.path.isfile(cesta):
            return super().send_head()
        velikost = os.path.getsize(cesta)
        m = re.match(r'bytes=(\d*)-(\d*)', rozsah)
        od = int(m.group(1)) if m.group(1) else 0
        do = min(int(m.group(2)) if m.group(2) else velikost - 1, velikost - 1)
        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(cesta))
        self.send_header('Content-Range', f'bytes {od}-{do}/{velikost}')
        self.send_header('Content-Length', str(do - od + 1))
        self.end_headers()
        with open(cesta, 'rb') as f:
            f.seek(od); self.wfile.write(f.read(do - od + 1))
        return None
    def end_headers(self):
        self.send_header('Accept-Ranges', 'bytes'); self.send_header('Cache-Control', 'no-store')
        super().end_headers()
    def log_message(self, *a): pass

os.chdir(sys.argv[1])
ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2]) if len(sys.argv) > 2 else 8767), H).serve_forever()
