import itertools, json, secrets, socket, subprocess, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer
from pathlib import Path
from collections import deque,OrderedDict
from ipaddress import ip_address, ip_network

root = Path(__file__).parent
pin = ''.join(secrets.choice('23456789abcdefghjkmnpqrstuvwxyz') for _ in range(12))
key = secrets.token_hex(24)
pending = deque(maxlen=12)
state = {}
last = 0
lock = threading.Lock()
# Covers and the library are made by the player thread: a request waits here until it is answered.
ready = threading.Condition()
turn = itertools.count()
wanted = OrderedDict()
answers = OrderedDict()
SIZES = {'144','320','640'}
SIMPLE = {'star','shuffle','back','forward','play','pause','prev','next','ab','toggle','repeat','mute'}
ROWS = {'up','down','drop'}
TRACKS = {'play_track','play_album','queue_next','queue_add'}

def ask(key,seconds=6):
    with ready:
        if key not in answers:
            wanted[key]=None
            ready.wait_for(lambda:key in answers,seconds)
        wanted.pop(key,None)
        if key in answers:answers.move_to_end(key)
        return answers.get(key)
def take(count):
    with ready:
        return [wanted.popitem(last=False)[0] for _ in range(min(count,len(wanted)))]
def answer(key,body):
    with ready:
        answers[key]=body;ready.notify_all()
        while len(answers)>300:answers.popitem(last=False)
def forget(key):
    with ready:answers.pop(key,None)

def command(data,rev):
    """The accepted form of a phone command, or None."""
    cmd,value=data.get('cmd'),data.get('value')
    number=type(value) in (int,float)
    fresh='rev' not in data or data['rev']==rev
    if type(cmd)==int:return cmd if 0<=cmd<1500 and fresh else None
    if not isinstance(cmd,str):return None
    if cmd in SIMPLE:return cmd
    if cmd=='seek' and number and 0<=value<=1:return cmd,float(value)
    if cmd=='volume' and number and 0<=value<=100:return cmd,float(value)
    if cmd in ROWS and type(value)==int and 0<=value<1500 and fresh:return cmd,value
    if cmd in TRACKS and isinstance(value,str) and len(value)==12 and value.isalnum():return cmd,value

class Handler(BaseHTTPRequestHandler):
    timeout = 15
    def log_message(self,*args): pass

    def send(self, data, kind='application/json', code=200):
        body = data if isinstance(data,bytes) else data.encode()
        self.send_response(code)
        self.send_header('Content-Type', kind if isinstance(data,bytes) else kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = '%s:%d' % self.server.server_address
        return self.headers.get('Host') == host and self.headers.get('Origin','http://'+host)=='http://'+host

    def signed(self):
        return secrets.compare_digest(self.headers.get('X-Luma','').encode(), (pin if self.server.remote else key).encode())

    def do_GET(self):
        if self.server.remote and self.allowed() and self.path!='/' and self.signed():
            part=self.path.strip('/').split('/')
            if part==['library']:
                job=('library',next(turn))
                body=ask(job)
                forget(job)
                return self.send(body,code=200) if body else self.send('{}',code=503)
            if len(part)==3 and part[0]=='art' and part[2] in SIZES and len(part[1])==12 and part[1].isalnum():
                body=ask(tuple(part))
                return self.send(body,'image/jpeg') if body else self.send('{}',code=404)
        if not self.allowed() or self.path!='/':
            return self.send('{}',code=404)
        page = 'Remote.html' if self.server.remote else 'Luma.html'
        self.send((root/page).read_text(encoding='utf-8-sig'),'text/html')

    def do_POST(self):
        global state,last
        remote = self.server.remote
        if not self.allowed() or self.path!='/sync' or not self.signed():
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
                cmd=command(data,state.get('rev'))
                if now-last<5 and cmd is not None:pending.append((now,cmd))
                result=state if now-last<5 else {}
                # The queue is long, so it is sent only when the phone has an older one.
                if 'rev' in result and data.get('rev')==result['rev']:result={k:v for k,v in result.items() if k!='queue'}
            else:
                state,last=data,now
                result=[cmd for stamp,cmd in pending if now-stamp<4]
                pending.clear()
        self.send(json.dumps(result))

HOME = [ip_network(n) for n in ('192.168.0.0/16','10.0.0.0/8','172.16.0.0/12')]
def home_address():
    """This PC's address on the local network. Connecting a UDP socket only picks a route, nothing is sent."""
    found=[]
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        try:
            s.connect(('192.0.2.1',9));found.append(s.getsockname()[0])
        except OSError: pass
    try: found+=socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError: pass
    return next((ip for ip in found if any(ip_address(ip) in n for n in HOME)),None)

class Relay(ThreadingHTTPServer):
    def server_bind(self):
        # Windows would otherwise let another program share the port.
        self.allow_reuse_address=False
        self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        TCPServer.server_bind(self)   # without the slow name lookup of HTTPServer
        self.server_name,self.server_port=self.server_address
    def verify_request(self,request,client):
        return not ip_address(client[0]).is_global

def server(addr,remote,port=8765):
    s=Relay((addr,port),Handler)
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

