import json, secrets, subprocess, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from collections import deque
from ipaddress import ip_address, ip_network

root = Path(__file__).parent
pin = ''.join(secrets.choice('23456789abcdefghjkmnpqrstuvwxyz') for _ in range(12))
key = secrets.token_hex(24)
pending = deque(maxlen=12)
state = {}
last = 0
lock = threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass

    def send(self, data, kind='application/json', code=200):
        body = data.encode()
        self.send_response(code)
        self.send_header('Content-Type', kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = '%s:%d' % self.server.server_address
        return self.headers.get('Host') == host and self.headers.get('Origin','http://'+host)=='http://'+host

    def do_GET(self):
        if not self.allowed() or self.path!='/':
            return self.send('{}',code=404)
        page = 'Remote.html' if self.server.remote else 'Luma.html'
        self.send((root/page).read_text(encoding='utf-8-sig'),'text/html')

    def do_POST(self):
        global state,last
        remote = self.server.remote
        if not self.allowed() or self.path!='/sync' or not secrets.compare_digest(
            self.headers.get('X-Luma','').encode(), (pin if remote else key).encode()):
            return self.send('{}',code=403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<=8192: raise ValueError
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict): raise ValueError
        except (ValueError,TypeError):
            return self.send('{}',code=400)
        with lock:
            now=time.monotonic()
            if remote:
                cmd=data.get('cmd')
                if now-last<5 and (type(cmd)==int and 0<=cmd<1500 or cmd in ('star','shuffle','back','forward','play','pause','prev','next','ab','toggle')):
                    pending.append((now,cmd))
                result=state if now-last<5 else {}
            else:
                state,last=data,now
                result=[cmd for stamp,cmd in pending if now-stamp<4]
                pending.clear()
        self.send(json.dumps(result))

def server(addr,remote):
    s=ThreadingHTTPServer((addr,8765),Handler)
    s.remote=remote
    return s

if __name__=='__main__':
    local=server('127.0.0.1',False)
    try:
        ip=subprocess.check_output([r'C:\Program Files\Tailscale\tailscale.exe','ip','-4'],text=True,timeout=5).strip()
        if ip_address(ip) not in ip_network('100.64.0.0/10'): raise ValueError
        remote=server(ip,True)
        threading.Thread(target=remote.serve_forever,daemon=True).start()
        print('휴대폰 주소  http://'+ip+':8765/   접속 코드  '+pin)
    except (OSError,ValueError,subprocess.SubprocessError) as err:
        print('원격 연결 불가',err)
    print('종료하려면 이 창을 닫으세요.')
    webbrowser.open('http://127.0.0.1:8765/#'+key)
    local.serve_forever()

