import json, os, subprocess, sys, time, io
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "docs"); SHOTS = os.path.join(ROOT, "test-shots"); os.makedirs(SHOTS, exist_ok=True)
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8765", "-d", DIST], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)

def jpeg(color, text):
    im = Image.new("RGB", (300, 400), color); d = ImageDraw.Draw(im)
    d.rectangle([60, 80, 240, 340], fill="white"); d.text((90, 200), text, fill="black")
    b = io.BytesIO(); im.save(b, "JPEG"); return b.getvalue()
IMG_A, IMG_B = jpeg("#1f4fbf", "TEST CAN"), jpeg("#d9a400", "TEST FRIES")

INIT = """
window.__spoken=[];
const fake={speaking:false,pending:false,speak(u){window.__spoken.push(u.text)},cancel(){},getVoices(){return []},addEventListener(){},onvoiceschanged:null};
Object.defineProperty(window,'speechSynthesis',{value:fake,configurable:true});
window.SpeechSynthesisUtterance=function(t){this.text=t};
"""
errors = []; ok = []
def check(cond, msg):
    (ok if cond else errors).append(msg); print(("PASS " if cond else "FAIL ") + msg)

def routes(ctx, photos=False):
    if not photos:
        ctx.route("**/photos.json", lambda r: r.fulfill(status=404, body="no"))
    ctx.route("**/world.openfoodfacts.org/cgi/search.pl*", lambda r: r.fulfill(status=200, headers={"Access-Control-Allow-Origin": "*", "Content-Type": "application/json"},
        body=json.dumps({"products": [{"code": str(i), "product_name": f"Test soda {i}", "brands": "Testbrand",
            "image_front_small_url": f"https://images.openfoodfacts.org/t/{i}.200.jpg", "image_front_url": f"https://images.openfoodfacts.org/t/{i}.400.jpg"} for i in range(6)]})))
    ctx.route("**/images.openfoodfacts.org/**", lambda r: r.fulfill(status=200, headers={"Access-Control-Allow-Origin": "*", "Content-Type": "image/jpeg"}, body=IMG_A))
    ctx.route("**/commons.wikimedia.org/w/api.php*", lambda r: r.fulfill(status=200, headers={"Access-Control-Allow-Origin": "*", "Content-Type": "application/json"},
        body=json.dumps({"query": {"pages": {"1": {"index": 1, "title": "File:Fries test.jpg", "imageinfo": [{"thumburl": "https://upload.wikimedia.org/t/fries.jpg", "url": "https://upload.wikimedia.org/t/fries.jpg", "descriptionurl": "https://commons.wikimedia.org/wiki/File:Fries_test.jpg", "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 4.0"}}}]}}}})))
    # no CORS header here on purpose: the app must fall back to keeping the link
    ctx.route("**/upload.wikimedia.org/**", lambda r: r.abort() if (r.request.resource_type == "fetch" and "/t/" in r.request.url) else r.fulfill(status=200, headers={"Content-Type": "image/jpeg", "Access-Control-Allow-Origin": "*"}, body=IMG_B))

with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = br.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, service_workers="block", accept_downloads=True)
    ctx.add_init_script(INIT); routes(ctx)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
    pg.on("console", lambda m: m.type == "error" and "ERR_FAILED" not in m.text and "404" not in m.text and errors.append("console: " + m.text))
    pg.goto("http://localhost:8765/"); pg.wait_for_selector(".tile")
    time.sleep(0.8); pg.screenshot(path=f"{SHOTS}/1-home.png")
    check(pg.locator("#quick .qb").count() == 6, "6 quick buttons")
    check(pg.locator("#tabs .tab").count() == 11, "11 tabs")
    check(pg.locator("#tabs .tab").nth(3).inner_text().strip() == "Restaurants", "Restaurants is its own tab after Food")
    old = pg.evaluate("(()=>{const s=JSON.parse(JSON.stringify(TB.state));s.order=s.order.filter(x=>x!=='restaurants');s.tabs.food.children.push('restaurants');delete s.boardV;const m=TB.migrate(s);return [m.order.indexOf('restaurants')===m.order.indexOf('food')+1,!m.tabs.food.children.includes('restaurants'),m.boardV]})()")
    check(old[0] and old[1] and old[2] == 2, "older boards get Restaurants moved to its own tab")

    pg.click("#quick .qb >> text=I want")
    pg.click("#tabs .tab >> text=Food")
    check(pg.locator("#subs .tab").count() == 5, "Food has 5 aisles")
    pg.click("#grid .tile >> text=Mt. Dew")
    check(pg.locator("#sent .chip").count() == 2, "sentence has 2 words")
    pg.click("#speak")
    sp = pg.evaluate("window.__spoken")
    check(sp[-1] == "I want Mountain Dew", f"speaks full sentence: {sp[-1]!r}")
    check("Mountain Dew" in sp, "Mt. Dew says Mountain Dew")
    pg.click("#subs .tab >> text=Chips"); time.sleep(0.4)
    pg.screenshot(path=f"{SHOTS}/2-chips.png")
    pg.click("#del"); check(pg.locator("#sent .chip").count() == 1, "delete removes last word")
    pg.click("#clear"); check(pg.locator("#sent .chip").count() == 0, "clear empties bar")

    # quick tap on lock does nothing, hold unlocks
    pg.click("#lock"); check(not pg.evaluate("document.body.classList.contains('edit')"), "short tap does not unlock")
    box = pg.locator("#lock").bounding_box(); pg.mouse.move(box["x"] + 20, box["y"] + 20); pg.mouse.down(); time.sleep(2.3); pg.mouse.up()
    check(pg.evaluate("document.body.classList.contains('edit')"), "hold 2s unlocks edit mode")
    pg.click("#subs .tab >> text=Drinks"); time.sleep(0.3)
    pg.screenshot(path=f"{SHOTS}/3-edit.png")

    # photo wizard + Open Food Facts search (CORS ok -> stored inside app)
    pg.click("#ebar >> text=Add photos")
    pg.wait_for_selector(".wiz"); pg.screenshot(path=f"{SHOTS}/4-wizard.png")
    pg.click(".wiz >> text=Find photo online"); pg.wait_for_selector("#fr button")
    time.sleep(0.5); pg.screenshot(path=f"{SHOTS}/5-find.png")
    pg.click("#fr button >> nth=0"); pg.wait_for_selector(".wiz >> text=2 of", timeout=5000) if False else pg.wait_for_selector("text=2 of")
    st = pg.evaluate("TB.state")
    pep = next(i for i in st["items"].values() if i["label"] == "Pepsi")
    check(pep.get("img", "").startswith("data:image/jpeg"), "Pepsi photo saved inside the app")
    check(pep.get("credit", {}).get("src") == "Open Food Facts", "photo credit kept")
    # Wikimedia, no CORS -> link fallback
    pg.click(".wiz >> text=Find photo online"); pg.wait_for_selector("#fr")
    pg.click("[data-src=wiki]"); pg.wait_for_selector("#fr button")
    pg.click("#fr button >> nth=0"); pg.wait_for_selector("text=3 of")
    st = pg.evaluate("TB.state"); md = next(i for i in st["items"].values() if i["label"] == "Mt. Dew")
    check(md.get("img", "").startswith("https://upload.wikimedia.org"), "blocked photo falls back to link: " + md.get("img","")[:40])
    pg.click(".wiz >> text=Stop for now"); time.sleep(0.3)
    pg.screenshot(path=f"{SHOTS}/6-drinks-photos.png")

    # editor: rename + say
    pg.click("#grid .tile >> text=Coke")
    pg.wait_for_selector("#e-l"); pg.fill("#e-l", "Coca-Cola"); pg.fill("#e-s", "Coke please")
    pg.screenshot(path=f"{SHOTS}/7-editor.png")
    pg.click(".dlg >> text=Save")
    check(pg.locator("#grid .tile >> text=Coca-Cola").count() == 1, "rename saved")
    # new button then cancel removes it
    n0 = pg.locator("#grid .tile").count()
    pg.click("#grid .tile.add"); pg.wait_for_selector("#e-l"); pg.click(".dlg >> text=Cancel")
    check(pg.locator("#grid .tile").count() == n0, "cancelled new button is removed")
    # new button saved
    pg.click("#grid .tile.add"); pg.fill("#e-l", "Sweet tea (gallon)"); pg.click(".dlg >> text=Save")
    check(pg.locator("#grid .tile >> text=Sweet tea (gallon)").count() == 1, "new button added")
    # symbol picker
    pg.click("#grid .tile >> text=Sweet tea (gallon)"); pg.click(".dlg >> text=Pick a symbol")
    pg.fill("#sq", "tea"); pg.click(".dlg >> text=Search"); pg.wait_for_selector("#sr button")
    pg.click("#sr button >> nth=0"); pg.wait_for_selector("#e-l"); pg.click(".dlg >> text=Save")
    st = pg.evaluate("TB.state"); stg = next(i for i in st["items"].values() if i["label"] == "Sweet tea (gallon)")
    check(stg.get("sym") not in (None, "2B50"), f"symbol picked ({stg.get('sym')})")

    # phrases
    pg.click("#ebar >> text=Done"); pg.click("#quick .qb >> text=I need")
    pg.mouse.move(box["x"] + 20, box["y"] + 20); pg.mouse.down(); time.sleep(2.3); pg.mouse.up()
    pg.click("#phr")
    pg.click(".dlg >> text=Save the sentence bar"); check("I need" in pg.evaluate("TB.state.phrases"), "phrase saved from bar")
    pg.click(".dlg >> text=Close")

    # backup download
    pg.click("#ebar >> text=Backup")
    with pg.expect_download() as dl: pg.click(".dlg >> text=Save backup file")
    path = dl.value.path(); bk = json.load(open(path))
    check(bk["app"] == "talk-board" and "items" in bk["state"], f"backup file {dl.value.suggested_filename}")
    pg.click(".dlg >> text=Close")
    check(pg.locator("#ebar >> text=Backup needed").count() == 0, "backup warning clears after saving")

    # settings + PIN
    pg.click("#ebar >> text=Settings"); pg.fill("#s-n", "Keagan"); pg.fill("#s-pin", "2468"); pg.click(".dlg >> text=Save")
    check(pg.inner_text("#title") == "Keagan", "name shows at top")
    pg.click("#ebar >> text=Done"); check(not pg.evaluate("document.body.classList.contains('edit')"), "Done leaves edit mode")
    pg.mouse.move(box["x"] + 20, box["y"] + 20); pg.mouse.down(); time.sleep(2.3); pg.mouse.up()
    pg.wait_for_selector(".pad"); pg.screenshot(path=f"{SHOTS}/8-pin.png")
    for k in "1111": pg.click(f".pad [data-k='{k}']")
    time.sleep(0.4); check(not pg.evaluate("document.body.classList.contains('edit')"), "wrong PIN refused")
    for k in "2468": pg.click(f".pad [data-k='{k}']")
    time.sleep(0.3); check(pg.evaluate("document.body.classList.contains('edit')"), "right PIN unlocks")
    pg.click("#ebar >> text=Done")

    # persistence across reload
    time.sleep(0.5); pg.reload(); pg.wait_for_selector(".tile"); time.sleep(0.4)
    st = pg.evaluate("TB.state")
    check(any(i.get("label") == "Coca-Cola" for i in st["items"].values()), "changes survive reload")
    check(st["settings"]["name"] == "Keagan", "settings survive reload")

    # restore from the backup (taken before PIN/name change)
    pg.mouse.move(box["x"] + 20, box["y"] + 20); pg.mouse.down(); time.sleep(2.3); pg.mouse.up()
    for k in "2468": pg.click(f".pad [data-k='{k}']")
    pg.click("#ebar >> text=Backup")
    with pg.expect_file_chooser() as fc: pg.click(".dlg >> text=Restore from a backup file")
    fc.value.set_files(path); pg.wait_for_selector(".dlg >> text=Restore this backup?"); pg.click(".dlg >> [data-a=ok]")
    time.sleep(0.4); st = pg.evaluate("TB.state")
    check(st["settings"]["name"] == "Talk" and st["settings"]["pin"] == "", "restore brings back the backup")
    pg.click("#ebar >> text=Done")

    # portrait tablet + phone sized
    pg.set_viewport_size({"width": 800, "height": 1280}); time.sleep(0.4); pg.click("#tabs .tab >> text=Feelings"); time.sleep(0.3)
    pg.screenshot(path=f"{SHOTS}/9-portrait.png")
    sw = pg.evaluate("document.documentElement.scrollWidth"); check(sw <= 800, f"no sideways overflow in portrait ({sw})")
    pg.set_viewport_size({"width": 1340, "height": 800})
    ctx.close()

    # starter photos download on first run
    ctx3 = br.new_context(viewport={"width": 1280, "height": 800}, service_workers="block"); ctx3.add_init_script(INIT); routes(ctx3, photos=True)
    pg3 = ctx3.new_page(); pg3.on("pageerror", lambda e: errors.append("pageerror3: " + str(e)))
    pg3.goto("http://localhost:8765/"); pg3.wait_for_selector(".tile")
    pg3.wait_for_function("TB.state.photoSet===4", timeout=30000)
    st = pg3.evaluate("TB.state"); P = json.load(open(os.path.join(DIST, "photos.json")))
    got = [i for i in st["items"].values() if i.get("photo") and i.get("img", "").startswith("data:image/jpeg")]
    want = [i for i in st["items"].values() if i.get("photo") and i["label"] in P]
    check(len(got) == len(want), f"starter photos downloaded: {len(got)} of {len(want)} buttons ({len(P)} photos)")
    check(all(i.get("credit", {}).get("lic") for i in got), "every starter photo keeps its license")
    pg3.click("#tabs .tab >> text=Food"); time.sleep(0.4); pg3.screenshot(path=f"{SHOTS}/10-starter-photos.png")
    ctx3.close()

    # offline: real service worker
    ctx2 = br.new_context(viewport={"width": 1280, "height": 800}); ctx2.add_init_script(INIT)
    pg2 = ctx2.new_page(); pg2.on("pageerror", lambda e: errors.append("pageerror2: " + str(e)))
    pg2.goto("http://localhost:8765/"); pg2.wait_for_selector(".tile")
    pg2.evaluate("navigator.serviceWorker.ready.then(()=>true)"); time.sleep(1.5)
    ctx2.set_offline(True); pg2.reload(); pg2.wait_for_selector(".tile", timeout=8000)
    check(pg2.locator("#grid .tile").count() > 10, "opens with no internet (service worker)")
    pg2.evaluate("fetch('library.json').then(r=>r.ok)")
    check(pg2.evaluate("fetch('library.json').then(r=>r.ok)"), "symbol library available offline")
    ctx2.close(); br.close()
srv.terminate()
print(f"\n{len(ok)} passed, {len(errors)} problems")
for e in errors: print(" -", e)
