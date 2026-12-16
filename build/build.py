"""Assemble dist/: index.html (all-in-one), manifest, service worker, icons."""
import base64, json, os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build", "out"); DIST = os.path.join(ROOT, "docs"); SRC = os.path.join(ROOT, "src")
VERSION = "1.0.0"
FONT = os.path.join(ROOT, "tools/node_modules/@fontsource/atkinson-hyperlegible/files")

def js(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

def font_css():
    css = []
    for w in (400, 700):
        b = base64.b64encode(open(f"{FONT}/atkinson-hyperlegible-latin-{w}-normal.woff2", "rb").read()).decode()
        css.append(f'@font-face{{font-family:"Atkinson Hyperlegible";font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{b}) format("woff2")}}')
    return "\n".join(css)

html = open(f"{SRC}/app.html").read()
html = html.replace("/*FONT_CSS*/", font_css())
html = html.replace("/*SYMBOLS*/{}", js(json.load(open(f"{OUT}/symbols.json"))))
html = html.replace("/*BOARD*/{}", js(json.load(open(f"{OUT}/board.json"))))
html = html.replace("/*VERSION*/", VERSION)
open(f"{DIST}/index.html", "w").write(html)

manifest = {
    "name": "Talk Board", "short_name": "Talk", "description": "Tap pictures and real photos to build a sentence and speak it out loud.",
    "start_url": "./", "scope": "./", "display": "fullscreen", "display_override": ["fullscreen", "standalone"],
    "orientation": "any", "background_color": "#0c2a2a", "theme_color": "#0c2a2a",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}
json.dump(manifest, open(f"{DIST}/manifest.webmanifest", "w"), indent=2)

sw = open(f"{SRC}/sw.js").read().replace("__VERSION__", VERSION)
open(f"{DIST}/sw.js", "w").write(sw)

def icon(pad):
    s = 512; inner = s - 2 * pad; k = inner / 512
    def t(x, y): return f"{pad + x * k:.1f},{pad + y * k:.1f}"
    sq = lambda x, y, c: f'<rect x="{pad + x * k:.1f}" y="{pad + y * k:.1f}" width="{88 * k:.1f}" height="{88 * k:.1f}" rx="{16 * k:.1f}" fill="{c}"/>'
    bubble = (f'<path d="M{t(86,104)} Q{t(86,78)} {t(112,78)} L{t(400,78)} Q{t(426,78)} {t(426,104)} L{t(426,330)} Q{t(426,356)} {t(400,356)} '
              f'L{t(220,356)} L{t(140,430)} L{t(150,356)} L{t(112,356)} Q{t(86,356)} {t(86,330)} Z" fill="#f8f5ef"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><rect width="512" height="512" rx="{0 if pad else 96}" fill="#0c2a2a"/>'
            f'{bubble}{sq(150,118,"#f6d55c")}{sq(274,118,"#5ccb8b")}{sq(150,224,"#f6a45e")}{sq(274,224,"#d7262b")}</svg>')

for name, pad, size in (("icon-192.png", 0, 192), ("icon-512.png", 0, 512), ("icon-maskable-512.png", 70, 512)):
    p = f"{OUT}/{name}.svg"; open(p, "w").write(icon(pad))
    subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), p, "-o", f"{DIST}/{name}"], check=True)
print("index.html", os.path.getsize(f"{DIST}/index.html"), "bytes")
