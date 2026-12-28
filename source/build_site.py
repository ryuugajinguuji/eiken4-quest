import os, re, json, shutil
from PIL import Image, ImageDraw, ImageFont
b = os.path.dirname(os.path.abspath(__file__)); out = os.path.join(b, "site")
html = open(os.path.join(b, "dist", "index.html"), encoding="utf-8").read()
html = re.sub(r'<meta name="claude:search"[^>]*>\n', '', html, count=1)
head_add = '''<meta name="theme-color" content="#1748e0">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="英検4級クエスト">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon-192.png" type="image/png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<script>window.EIKEN4_STANDALONE = true;</script>
<script src="config.js"></script>
'''
assert html.count("<title>英検4級クエスト</title>\n") == 1
html = html.replace("<title>英検4級クエスト</title>\n", "<title>英検4級クエスト</title>\n" + head_add, 1)
sw = '''<script>
if ('serviceWorker' in navigator) addEventListener('load', () => { navigator.serviceWorker.register('sw.js').catch(() => {}); });
</script>
</body>'''
assert html.rstrip().endswith("</body>\n</html>")
i = html.rindex("</body>"); html = html[:i] + sw + html[i+len("</body>"):]
os.makedirs(out, exist_ok=True)
open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(html)
cfg = os.path.join(out, "config.js")
if not os.path.exists(cfg):
    open(cfg, "w", encoding="utf-8").write('''/* 英検4級クエスト 設定ファイル
   Firebase の自動バックアップを使うときは、下の2つに Firebase の値を入れてください（README の手順2）。
   空のままでもアプリは動きます（記録は端末だけに保存）。 */
window.EIKEN4_CONFIG = {
  firebase: {
    projectId: "",   // 例: "eiken4-quest-12345"
    apiKey: ""       // 例: "AIzaSy...."
  }
};
''')
json.dump({"name":"英検4級クエスト","short_name":"英検4級","description":"英検4級の単語・リスニング・穴うめを練習するアプリ","display":"standalone","scope":"./","background_color":"#e8eeff","theme_color":"#1748e0","lang":"ja",
  "icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icon-512.png","sizes":"512x512","type":"image/png"},{"src":"icon-512.png","sizes":"512x512","type":"image/png","purpose":"maskable"}]},
  open(os.path.join(out, "manifest.webmanifest"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
open(os.path.join(out, "sw.js"), "w", encoding="utf-8").write('''/* オフラインでも開けるようにするための仕組み（ネットにつながるときは常に最新版を取りにいく） */
const CACHE = 'eiken4-v1';
const ASSETS = ['./', './index.html', './config.js', './manifest.webmanifest', './icon-192.png', './icon-512.png', './apple-touch-icon.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const cp = r.clone(); caches.open(CACHE).then(c => c.put(e.request, cp)); } return r; })
    .catch(() => caches.match(e.request, {ignoreSearch: true}).then(r => r || caches.match('./index.html'))));
});
''')
open(os.path.join(out, "firestore.rules"), "w", encoding="utf-8").write('''rules_version = '2';
// 英検4級クエスト：家族コード（16文字）を知っている人だけが、その記録を読み書きできる
service cloud.firestore {
  match /databases/{database}/documents {
    match /eiken4/{code} {
      allow get: if code.size() >= 16;
      allow create, update: if code.size() >= 16
        && request.resource.data.keys().hasOnly(['state', 'upd'])
        && request.resource.data.state is string
        && request.resource.data.state.size() < 900000
        && request.resource.data.upd is int;
      allow list, delete: if false;
    }
    match /{document=**} {
      allow read, write: if false;
    }
  }
}
''')
# icons
def icon(size, path, pad=0.0):
    S = size * 4
    im = Image.new("RGBA", (S, S), (23, 72, 224, 255)); d = ImageDraw.Draw(im)
    for i in range(S):  # 上から下へのグラデーション
        t = i / S; d.line([(0, i), (S, i)], fill=(int(23 + (15-23)*t), int(72 + (52-72)*t), int(224 + (176-224)*t), 255))
    m = S * (0.14 + pad); w = S - 2*m
    def shield(scale, col, off=0):
        cx = S/2; top = m + w*0.04 + off; h = w*0.92*scale; ww = w*0.78*scale; x0 = cx - ww/2; x1 = cx + ww/2
        pts = [(cx, top), (x1, top + h*0.16), (x1, top + h*0.5)]
        for k in range(1, 21):
            a = k/20; pts.append((x1 - (x1-cx)*a, top + h*0.5 + (h*0.5)*(a**0.8)))
        for k in range(1, 21):
            a = k/20; pts.append((cx - (cx-x0)*a, top + h - (h*0.5)*(a**1.25)))
        pts += [(x0, top + h*0.16)]
        d.polygon(pts, fill=col)
    shield(1.0, (11, 18, 48, 255), off=S*0.012)
    shield(0.96, (255, 189, 26, 255))
    shield(0.74, (23, 72, 224, 255), off=w*0.09)
    font = None
    for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(f): font = ImageFont.truetype(f, int(w*0.44)); break
    if font is None: font = ImageFont.load_default()
    d.text((S/2, m + w*0.52), "4", font=font, fill=(255, 255, 255, 255), anchor="mm")
    im.resize((size, size), Image.LANCZOS).convert("RGB").save(path)
icon(192, os.path.join(out, "icon-192.png")); icon(512, os.path.join(out, "icon-512.png"), pad=0.04); icon(180, os.path.join(out, "apple-touch-icon.png"))
print("site files:", sorted(os.listdir(out)))
