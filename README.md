# Talk Board

A free picture-to-speech app (AAC, augmentative and alternative communication) for Android tablets. Tap pictures to build a sentence, then tap **Speak** and the tablet says it out loud. Food, drinks and restaurants use **real photos** you add yourself, like a supermarket shelf you can tap.

I built it for a family member who is non-speaking, after his old setup was lost when a device was wiped. Popular AAC apps like Proloquo2Go only run on Apple devices, so this one runs in Chrome on Android, installs to the home screen, and works with no internet.

**Live app:** https://gatsbysdream25-max.github.io/talk-board/

![Home screen](screenshots/home.png)

## What it does

- **Sentence bar** across the top. Every tap adds a word with its picture. Tap **Speak** to say the whole sentence, ⌫ to remove the last word, ✕ to clear. The bell plays a chime to get someone's attention.
- **Quick buttons** that are always on screen: I am, I want, I need, Yes, No, and a red Help me.
- **Topic tabs:** Needs, Feelings, Food, Restaurants, Places, People, Social, Hand signs, Body, Activities and Things. About 330 starter buttons.
- **Food aisles:** Drinks, Chips, Snacks & candy, Meals, and Fruit & veggies, laid out like a store. **Restaurants** (McDonald's, Burger King, Wendy's, Taco Bell, Chick-fil-A and more) has its own tab.
- **Real photos built in.** On first run the app downloads about 160 real photos (Pepsi, Mt. Dew, Lay's, Doritos, Cheetos, fries, fruit, McDonald's and more) and keeps them on the tablet so they work offline. Package photos come from Open Food Facts and food, place and object photos from Wikimedia Commons, each with its license and photographer saved.
- **Add or swap photos.** In edit mode, any button can get a different picture three ways:
  - **Take photo** with the tablet camera.
  - **From gallery.**
  - **Find photo online.** This searches [Open Food Facts](https://world.openfoodfacts.org) for real product packaging (sodas, chips, candy) and [Wikimedia Commons](https://commons.wikimedia.org) for everything else (fries, restaurants, places). The photo is copied into the app so it works offline.
  - An **Add photos** helper walks through every button in an aisle that still needs a photo, one at a time.
- **Fully editable.** Rename any button, change what it says out loud (for example the button reads "Mt. Dew" but says "Mountain Dew"), change its color, move it, hide it, or add new buttons, tabs and aisles.
- **Kid-safe editing.** Editing unlocks only by holding the lock for 2 seconds, with an optional 4-digit grown-up PIN. The Android back button can't close the app by accident.
- **Backup and restore.** One file holds every button, photo, phrase and setting. Save it to Downloads, or send it to Google Drive or email. The app warns you when a backup is more than a week old.
- **Also includes:** saved phrases, a keyboard for typing, voice, speed and pitch settings, button sizes, vibrate on tap, and keep-screen-on.
- **Works offline** after the first visit, and keeps everything on the tablet. There's no account, no tracking and no server.

| Food aisles | Adding real photos |
|---|---|
| ![Food aisles](screenshots/food-aisles.png) | ![Photo setup](screenshots/photo-setup.png) |

## Install on an Android tablet

1. Open **Chrome** on the tablet and go to https://gatsbysdream25-max.github.io/talk-board/
2. Tap the **⋮** menu, then **Add to Home screen**, then **Install**.
3. Open **Talk Board** from the home screen. It runs full screen.
4. To keep him in the app, turn on **Settings › Security › Pin windows (App pinning)**, then pin Talk Board from the recent-apps screen.
5. To get more natural voices, go to **Settings › Accessibility › Text-to-speech output** and download a voice. Then choose it in Talk Board's **Settings**.

To make changes, **press and hold the lock** (top right) for 2 seconds.

## How it's built

- **No framework, no server.** It's one HTML file of plain JavaScript and CSS (`src/app.html`), and a Python build script inlines the data, symbols and font.
- **Storage:** IndexedDB, with persistent storage requested so Android doesn't clear it.
- **Offline:** a service worker (`src/sw.js`) serves the app from cache first and updates it in the background. Photos the app can't copy are cached for offline use.
- **Speech:** the Web Speech API, using the tablet's own text-to-speech voices.
- **Photo search:** the Open Food Facts and Wikimedia Commons public APIs. Photos are downscaled in a canvas to 640 px JPEGs, so backups stay small.
- **Symbols:** [OpenMoji](https://openmoji.org), about 2,200 symbols. They're minified with svgo, with about 255 bundled inline and the rest loaded for the symbol picker.
- **Tests:** a Playwright suite (`tools/test.py`) runs 34 checks in real Chrome. It covers building sentences, the first-run download of starter photos, speech output, hold-to-unlock and the PIN, the photo search (including the fallback when a photo can't be copied), editing, backup and restore, staying saved after a reload, layout on a tablet held upright, and opening offline.

Built with [Claude](https://claude.ai) (Anthropic) as an AI pair programmer.

### Build it yourself

```bash
cd tools && npm install && cd ..
python3 build/build_data.py   # pick symbols, minify SVGs, write the starter board
python3 build/build.py        # assemble docs/ (the GitHub Pages site)
python3 tools/test.py         # optional: run the browser tests (needs Playwright + Chrome)
```

To change the starter words, edit `build/vocab.py` and rebuild.

## Credits and licenses

- **Code:** MIT license (see `LICENSE`).
- **Symbols:** [OpenMoji](https://openmoji.org), licensed [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The symbol files in `docs/` stay under that license.
- **Font:** [Atkinson Hyperlegible](https://brailleinstitute.org/freefont) by the Braille Institute, under the SIL Open Font License.
- **Photos** you add from Open Food Facts are CC BY-SA. Photos from Wikimedia Commons carry the license shown on each button. Product names and logos belong to their owners. They appear only in photos you choose to add on your own device.

Talk Board is a communication aid, not a medical device. A speech-language pathologist can help choose and set up the right vocabulary.
