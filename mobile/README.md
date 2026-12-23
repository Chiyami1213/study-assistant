# Study Assistant for Android

A phone companion for the desktop app: read your notes and PDFs, take the quizzes, look at your schedule and tasks. It works offline from an export the desktop app makes, and sends your quiz attempts and ticked items back to the PC.

The phone app does not import files, edit courses or plan: that stays on the PC.

## How it works

1. **On the PC:** Settings > Backup > Phone > **Export for Phone**. Tick the courses and kinds of files (textbooks are left out by default, they are large). It writes `StudyAssistant-Phone-<date>.zip` into the folder you chose (a OneDrive folder is the easy way to reach the phone).
2. **On the phone:** Sync with PC > **Choose the Export Zip**, pick that file (from OneDrive, Downloads, or a cable copy). Everything is stored in the app, so it works offline.
3. Take quizzes and tick tasks on the phone. Your earlier PC attempts are shown with the new ones.
4. **Back to the PC:** Sync with PC > **Send Results to PC** saves `StudyAssistant-Phone-Results-<date>.json` (save it to OneDrive or send it to yourself). On the PC: Settings > Backup > Phone > **Import Phone Results**. It only adds: an attempt already on the PC is skipped, so importing the same file twice is safe.

**Faster: sync over Wi-Fi or a USB cable.** On the PC open Settings > Backup > Phone > **Connect Phone**. It shows an address and a six-digit code. On the phone open Sync with PC, type both under *Wi-Fi or USB* and press **Sync Now**: the phone sends its results first, then downloads a fresh export (with the courses and types you last chose in Export for Phone). Keep the window open while it runs. The phone and the PC must be on the same Wi-Fi; the first time, allow Study Assistant through the Windows firewall on private networks. With a USB cable instead, press **Use USB Cable** in that window (it needs adb, which comes with Android Studio, and USB debugging on the phone) and the phone app opens by itself and asks **Allow the USB Connection?**: tap **Allow** and it syncs, with nothing to type (if it cannot open the app, type `localhost` and the code instead). Bluetooth is not offered: it is too slow for PDFs.

Export again whenever the PC has changed (new notes, new grades, a new schedule). Results not yet sent stay on the phone when you load a new export.

## Build and run on your phone (Windows)

You need [Node.js](https://nodejs.org) 24 or later and [Android Studio](https://developer.android.com/studio).

1. Copy (or clone) the `mobile` folder to a folder **outside OneDrive**, for example `C:\dev\study-assistant-mobile`. Android builds fail inside OneDrive (long paths and sync locks).
2. In PowerShell in that folder:
   ```powershell
   # once, if npm refuses to run scripts:
   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
   npm install
   npx cap add android
   python icon/make_icons.py
   npx cap sync android
   npx cap open android
   ```
3. In Android Studio, plug in the phone with USB debugging on (on a Samsung phone, turn **Auto Blocker** off while installing), pick it in the device list and press **Run**.

**If the build says it cannot find Java 21** (the Files plugin needs exactly Java 21): install it next to any other Java you have, with `winget install --id EclipseAdoptium.Temurin.21.JDK --exact --source winget`. Then run `.\gradlew --stop` in Android Studio's Terminal, restart Android Studio and press Run again.

After changing anything in `www/`, run `npx cap sync android` and press Run again. The app icon (the desktop app's mortarboard) is written into `android/` by `python icon/make_icons.py` (needs Pillow); run it again after a new `npx cap add android`, since `android/` is not kept in git.

To try it in a browser first: `npm run serve` and open http://localhost:8090 (use the phone size of the browser's developer tools).

## Layout

- `www/index.html`, `www/css/app.css`: the page and its look (colors and font come from the PC's theme in the export).
- `www/js/`: `app.js` (routes, theme, bottom bar), `pages.js` (Home, Courses, Library, Settings, Sync), `reader.js` (study guides, pages, PDF reader), `quiz.js` (the four quiz parts, results, attempts), `schedule.js` (day, week, month, tasks), `data.js` (the export and the results), `db.js` (IndexedDB), `util.js`, `eyerest.js`.
- `www/lib/`: pdf.js, MathJax, fflate and the fonts, bundled so the app works offline (see `THIRD-PARTY.md`).
- The PC side: `datafiles/mobile_export.py` (the zip) and `datafiles/mobile_results.py` (merging the results back).
