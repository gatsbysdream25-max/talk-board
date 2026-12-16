"""Resolve vocab symbols to OpenMoji, minify SVGs, write data files."""
import json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from vocab import QUICK, PHRASES, TABS

OM = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools/node_modules/openmoji")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build", "out")
DIST = os.path.join(ROOT, "docs")
os.makedirs(OUT, exist_ok=True); os.makedirs(DIST, exist_ok=True)

data = json.load(open(f"{OM}/data/openmoji.json"))
by_emoji, by_hex = {}, {}
for x in data:
    by_hex[x["hexcode"]] = x
    by_emoji.setdefault(x["emoji"].replace("\ufe0f", ""), x["hexcode"])

def resolve(sym):
    if re.fullmatch(r"[0-9A-F]{4,5}(-[0-9A-F]{4,5})*", sym):
        if sym in by_hex: return sym
        raise SystemExit(f"missing hex {sym}")
    h = by_emoji.get(sym.replace("\ufe0f", ""))
    if not h: raise SystemExit(f"missing emoji {sym!r}")
    return h

used = set()
items, tabs, order = {}, {}, []
n = 0
def add_item(t, photo):
    global n
    label, sym, color, say = t
    h = resolve(sym); used.add(h); n += 1
    iid = "i%d" % n
    it = {"label": label, "sym": h, "color": color}
    if say and say != label: it["say"] = say
    if photo: it["photo"] = 1
    items[iid] = it
    return iid

quick = [add_item(q, False) for q in QUICK]

def add_tab(t, parent_photo=False):
    tid = t["id"]; h = resolve(t["sym"]); used.add(h)
    tab = {"label": t["label"], "sym": h}
    photo = t.get("photo", parent_photo)
    if photo: tab["photo"] = 1
    if "children" in t:
        tab["children"] = [add_tab(c, photo) for c in t["children"]]
    else:
        no_photo = {"Me", "You", "Everyone"}
        tab["items"] = [add_item(i, photo and i[0] not in no_photo) for i in t["items"]]
    tabs[tid] = tab
    return tid

order = [add_tab(t) for t in TABS]
# UI icons used by the app chrome
for e in ["🔊", "⌫", "🔔", "⌨️", "⭐", "🔒", "📷", "🖼️", "🔎", "😀", "➕", "🏠"]:
    try: used.add(resolve(e))
    except SystemExit: pass

board = {"v": 1, "quick": quick, "order": order, "tabs": tabs, "items": items, "phrases": PHRASES}

# Library: all non-skin-tone, non-flag symbols
keep = [x for x in data if not x.get("skintone") and x["group"] not in ("flags", "component")]
keep_hex = {x["hexcode"] for x in keep} | used

src = os.path.join(OUT, "svg_src"); dst = os.path.join(OUT, "svg_min")
for d in (src, dst):
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
for h in keep_hex:
    p = f"{OM}/color/svg/{h}.svg"
    if os.path.exists(p): shutil.copy(p, f"{src}/{h}.svg")
cfg = os.path.join(OUT, "svgo.config.mjs")
open(cfg, "w").write("export default {multipass:true,plugins:['preset-default','removeDimensions']};\n")
subprocess.run([os.path.join(ROOT, "tools/node_modules/.bin/svgo"), "-q", "-f", src, "-o", dst, "--config", cfg], check=True)

def svg(h):
    s = open(f"{dst}/{h}.svg").read().strip()
    return s

symbols = {h: svg(h) for h in sorted(used)}
lib = []
for x in keep:
    h = x["hexcode"]
    if not os.path.exists(f"{dst}/{h}.svg"): continue
    tags = ", ".join(t for t in [x.get("tags", ""), x.get("openmoji_tags", "")] if t)
    lib.append({"h": h, "n": x["annotation"], "t": tags, "s": svg(h)})

json.dump(board, open(f"{OUT}/board.json", "w"), ensure_ascii=False, separators=(",", ":"))
json.dump(symbols, open(f"{OUT}/symbols.json", "w"), ensure_ascii=False, separators=(",", ":"))
with open(f"{DIST}/library.json", "w") as f:
    f.write("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in lib) + "\n]\n")
print("items", len(items), "tabs", len(tabs), "used symbols", len(used))
print("symbols.json", os.path.getsize(f"{OUT}/symbols.json"), "library", len(lib), os.path.getsize(f"{DIST}/library.json"))
