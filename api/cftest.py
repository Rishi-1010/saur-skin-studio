import os, json, base64, urllib.request, uuid
from http.server import BaseHTTPRequestHandler
class handler(BaseHTTPRequestHandler):
 def do_POST(self):
  try:
   data=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))))
   img=base64.b64decode(data['image'].split(',')[-1])
   boundary='----'+uuid.uuid4().hex
   body=b''
   def field(name,val,ctype=None,filename=None):
    nonlocal body
    body+=(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"'+(f'; filename="{filename}"' if filename else '')+'\r\n'+(f'Content-Type: {ctype}\r\n' if ctype else '')+'\r\n').encode()
    body+=val if isinstance(val,bytes) else val.encode(); body+=b'\r\n'
   field('prompt',data['prompt']); field('input_image_0',img,'image/png','template.png')
   if data.get('image2'): field('input_image_1',base64.b64decode(data['image2'].split(',')[-1]),'image/png','reference.png')
   field('width','512'); field('height','512')
   body+=f'--{boundary}--\r\n'.encode()
   url=f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CF_ACCOUNT_ID']}/ai/run/@cf/black-forest-labs/flux-2-klein-4b"
   req=urllib.request.Request(url,data=body,headers={'Authorization':'Bearer '+os.environ['CF_API_TOKEN'],'Content-Type':f'multipart/form-data; boundary={boundary}'})
   with urllib.request.urlopen(req,timeout=55) as r: out=r.read(); ct=r.headers.get('Content-Type','')
   # CF may return image binary or json base64
   if 'image' in ct:
    payload=json.dumps({'image':'data:'+ct.split(';')[0]+';base64,'+base64.b64encode(out).decode()}).encode()
   else:
    payload=out
   self.send_response(200); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(payload)
  except Exception as e:
   msg=str(e)
   try: msg=e.read().decode()[:1000]
   except: pass
   self.send_response(500); self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(json.dumps({'error':msg}).encode())
