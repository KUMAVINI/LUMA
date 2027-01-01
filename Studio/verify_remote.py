import studio_server as s
import http.client,threading,json,time
from http.server import ThreadingHTTPServer
h=ThreadingHTTPServer(('127.0.0.1',0),s.Handler)
h.remote=True
threading.Thread(target=h.serve_forever,daemon=True).start()
def send(key,cmd):
    c=http.client.HTTPConnection(*h.server_address)
    c.request('POST','/sync',json.dumps({'cmd':cmd}),{'X-Luma':key})
    r=c.getresponse();return r.status,json.loads(r.read())
s.state={'queue':['Track 1','Track 2']};s.last=time.monotonic()
assert send('bad',1)[0]==403
for cmd in (1,0,'shuffle','back','forward','star','pause'):
    assert send(s.pin,cmd)==(200,s.state)
    assert s.pending.popleft()[1]==cmd
send(s.pin,9999);assert not s.pending
h.shutdown();h.server_close()
print('Remote relay and authentication OK')

