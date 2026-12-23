import os, json, base64, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler

# NVIDIA NIM FLUX.1 Kontext (free prototyping tier) - key in Vercel env NVIDIA_API_KEY
ENDPOINT = "https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.2-klein-4b"

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        key = os.environ.get("NVIDIA_API_KEY", "")
        if not key:
            return self._json(503, {"error": "NVIDIA_API_KEY not set in Vercel env"})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        except Exception:
            return self._json(400, {"error": "bad json"})
        prompt = (body.get("prompt") or "").strip()[:1500]
        image = body.get("image") or ""  # data URL or base64 of flat template
        if not prompt or not image:
            return self._json(400, {"error": "prompt and image required"})
        if image.startswith("data:"):
            image = image.split(",", 1)[1]
        payload = {"prompt": prompt, "image": "data:image/jpeg;base64,"+image, "mode": "Image Editing", "steps": 4, "cfg_scale": 1.0, "seed": int(body.get("seed") or 0), "width": 512, "height": 1024}
        req = urllib.request.Request(ENDPOINT, data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=55) as r:
                data = json.loads(r.read())
        except urllib.error.HTTPError as e:
            return self._json(e.code, {"error": e.read().decode(errors="ignore")[:500]})
        except Exception as e:
            return self._json(502, {"error": str(e)[:300]})
        # NIM returns artifacts[0].base64
        try:
            b64 = data["artifacts"][0]["base64"]
        except Exception:
            return self._json(502, {"error": "unexpected NIM response", "keys": list(data.keys())})
        return self._json(200, {"image": "data:image/jpeg;base64," + b64})
    def _json(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
