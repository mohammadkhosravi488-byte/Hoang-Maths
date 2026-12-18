"""Small local/hosted server for Hoang Maths. Configure HOANG_ADMIN_PASSWORD before use."""
import os, json, pathlib, hmac, re, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
ROOT=pathlib.Path(__file__).resolve().parent
CAT=pathlib.Path(os.environ.get('HOANG_CATALOG', ROOT/'catalog.json')).resolve()
PASSWORD=os.environ.get('HOANG_ADMIN_PASSWORD','')
LOCK=threading.Lock()

def valid_url(s):
    if not isinstance(s,str) or len(s)>8192:return False
    try:
        u=urlsplit(s);return u.scheme in ('http','https') and bool(u.hostname) and not u.username and not u.password
    except ValueError:return False

def valid_id(s):return isinstance(s,str) and re.fullmatch(r'[a-zA-Z0-9_-]{1,180}',s) is not None

def valid_catalog(d):
    try:
        if not isinstance(d,dict) or not 0<len(d['courses'])<=100 or not all(valid_url(d[k]) for k in ('source','contact','intro')):return False
        ids=set()
        for c in d['courses']:
            if not valid_id(c['id']) or c['id'] in ids or not isinstance(c['year'],int) or not 7<=c['year']<=12 or not isinstance(c['stream'],str) or not valid_url(c['url']) or not isinstance(c['topics'],list):return False
            ids.add(c['id'])
            for t in c['topics']:
                if not valid_id(t['id']) or t['id'] in ids or not isinstance(t['title'],str) or not valid_url(t['url']) or not isinstance(t['links'],list) or not isinstance(t['kind'],str):return False
                ids.add(t['id'])
                for r in t['links']:
                    if not isinstance(r['title'],str) or not valid_url(r['url']) or not isinstance(r['kind'],str):return False
        return True
    except (KeyError,TypeError,AttributeError):return False

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,content='application/json; charset=utf-8'):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type',content);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','strict-origin-when-cross-origin');self.end_headers();self.wfile.write(body)
    def do_GET(self):
        route=urlsplit(self.path).path
        if route=='/api/catalog':
            with LOCK:self.reply(200,CAT.read_bytes())
        elif route in ('/','/index.html'):
            self.reply(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        elif route=='/logo.svg':self.reply(200,(ROOT/'logo.svg').read_bytes(),'image/svg+xml')
        else:self.reply(404,{'error':'Not found'})
    def do_PUT(self):
        if self.path!='/api/catalog':return self.reply(404,{'error':'Not found'})
        supplied=self.headers.get('Authorization','')
        if not PASSWORD:return self.reply(503,{'error':'Teacher password not configured'})
        if not hmac.compare_digest(supplied.encode(),('Bearer '+PASSWORD).encode()):return self.reply(401,{'error':'Unauthorised'})
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=20_000_000:return self.reply(413,{'error':'Payload too large'})
            d=json.loads(self.rfile.read(length));
            if not valid_catalog(d):return self.reply(400,{'error':'Invalid catalogue'})
        except (ValueError,UnicodeError):return self.reply(400,{'error':'Invalid JSON'})
        from datetime import datetime, timezone
        d['updated']=datetime.now(timezone.utc).isoformat()
        with LOCK:
            CAT.parent.mkdir(parents=True,exist_ok=True)
            # Atomic replacement plus previous-version backup.
            tmp=CAT.with_suffix('.tmp');tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8');CAT.with_suffix('.backup.json').write_bytes(CAT.read_bytes());os.replace(tmp,CAT)
        self.reply(200,{'ok':True})

if __name__=='__main__':
    host=os.environ.get('HOANG_HOST','127.0.0.1');port=int(os.environ.get('PORT','8000'))
    print(f'Hoang Maths: http://{host}:{port}',flush=True)
    if not PASSWORD:print('Read-only mode. Set HOANG_ADMIN_PASSWORD to enable teacher publishing.',flush=True)
    ThreadingHTTPServer((host,port),Handler).serve_forever()
