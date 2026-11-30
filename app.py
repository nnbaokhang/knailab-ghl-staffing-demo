from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import json,uuid,os
from crm import CRM
crm=CRM(os.environ.get('DEMO_DB','demo.db'))
class Handler(BaseHTTPRequestHandler):
 def reply(self,status,obj):
  data=json.dumps(obj).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def do_GET(self):
  if self.path=='/':
   data=Path(__file__).with_name('index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(data)
  elif self.path=='/api/state':self.reply(200,crm.snapshot())
  else:self.reply(404,{'error':'Not found'})
 def do_POST(self):
  try:
   # Local-only simulator; reject cross-origin requests and large bodies.
   if self.headers.get('Origin') not in (None,'http://127.0.0.1:8080','http://localhost:8080'):return self.reply(403,{'error':'Origin rejected'})
   n=int(self.headers.get('Content-Length',0))
   if n>1000000:return self.reply(413,{'error':'Too large'})
   p=json.loads(self.rfile.read(n))
   if self.path=='/api/event':r=crm.event(p)
   elif self.path=='/api/import':r=crm.import_csv(p['csv'],p.get('commit') is True)
   elif self.path=='/api/mode':crm.mode(p['mode']);r={'ok':True}
   else:return self.reply(404,{'error':'Not found'})
   self.reply(200,r)
  except (ValueError,KeyError,TypeError) as e:self.reply(400,{'error':str(e)})
if __name__=='__main__':
 print('Local demo: http://127.0.0.1:8080');ThreadingHTTPServer(('127.0.0.1',8080),Handler).serve_forever()
