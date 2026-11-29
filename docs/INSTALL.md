# Study Assistant: Install

<p align="center"><a href="../README.md">Overview</a> &nbsp;|&nbsp; <b>Install</b> &nbsp;|&nbsp; <a href="FILES.md">Your Files</a> &nbsp;|&nbsp; <a href="SHORTCUTS.md">Shortcuts</a> &nbsp;|&nbsp; <a href="HELP.md">Help</a> &nbsp;|&nbsp; <a href="../CHANGELOG.md">Changelog</a></p>

---

Study Assistant is installed for your user only (no administrator needed), and your files are kept apart from the program, so updating or reinstalling never touches them.
Everything is on the [Releases](https://github.com/Chiyami1213/study-assistant/releases) page.

## Choose Your Device

| Your computer | What to download | Steps |
|---|---|---|
| **Windows 10 or 11** | `StudyAssistant-<version>-Windows-Installer.zip` (about 340 MB, it holds Qt and its web engine) | [Install on Windows](#install-on-windows-10-or-11) |

A version for a Mac is not available yet (the earlier Mac builds were of the web interface that this version replaced).

## Install on Windows 10 or 11

1. On the [Releases](https://github.com/Chiyami1213/study-assistant/releases) page, download `StudyAssistant-<version>-Windows-Installer.zip` from the newest release.
2. Extract the **whole** zip (right-click > Extract All) and open the extracted folder. Keep the `payload` folder next to `Install Study Assistant.exe`.
3. Run `Install Study Assistant.exe`. If Windows SmartScreen says it protected your PC, choose **More info > Run anyway** (see the note below).
4. Follow the setup wizard:
   - **If Study Assistant is already installed**, it tells you which version and offers to **update (overwrite)** it, to **uninstall the older version first**, or to **keep both**
     (it warns that both share one data folder and one address, so only one should be open at a time).
   - **Shortcuts:** you choose a Desktop shortcut and / or a Start menu entry. Study Assistant is also listed under Settings > Apps, where it can be uninstalled (your files are
     kept unless you choose to remove them).
   - The last page links to this page and its [Help](HELP.md) section.
5. Open Study Assistant from the shortcut or the Start menu.

### The setup wizard, page by page

The pictures show an update from an older version; on a first install the second page is left out.

**1. Welcome.** Press **Next**.

<p align="center"><img src="install/wizard-1-welcome.png" alt="The welcome page of the setup wizard" width="640"></p>

**2. Study Assistant is already installed** (only when an older version is found). **Update (overwrite)** is the recommended choice; your files are kept in every case.

<p align="center"><img src="install/wizard-2-existing.png" alt="The page that offers to update, uninstall first or keep both versions" width="640"></p>

**3. Shortcuts.** Choose a Desktop shortcut and / or a Start menu entry.

<p align="center"><img src="install/wizard-3-shortcuts.png" alt="The shortcuts page" width="640"></p>

**4. Ready to install.** It lists where the program goes and where your files are kept. Press **Install**.

<p align="center"><img src="install/wizard-4-ready.png" alt="The ready to install page" width="640"></p>

**5. Installing.** A progress bar shows the copying; it takes a minute or less.

<p align="center"><img src="install/wizard-5-installing.png" alt="The installing page with its progress bar" width="640"></p>

**6. Setup complete.** Press **Finish**. The page also links to this Help section; tick **Open Study Assistant now** if you want it to start at once.

<p align="center"><img src="install/wizard-6-finish.png" alt="The last page of the setup wizard" width="640"></p>

## Install on a Mac

There is no Mac version of Study Assistant at the moment. The older web-interface builds (up to 1.1.3) stay on their release pages; a native Mac build has to be made and tested on a Mac first.

> **Your antivirus, Windows SmartScreen or macOS may warn about the app, or block it.** It is a false alarm: **Study Assistant does not contain a virus**, and the whole source code
> is here to read. Programs that are new and not code-signed are often flagged until many people have run them. If it blocks the file, choose "More info > Run anyway"
> (Windows SmartScreen) or "Open Anyway" (macOS), or allow the file in your security software. Only download it from the [Releases](https://github.com/Chiyami1213/study-assistant/releases) page, and check the file against
> the SHA-256 checksum published next to it (`SHA256SUMS.txt`): in PowerShell `Get-FileHash <file>`, on a Mac `shasum -a 256 <file>`.

The app starts empty; add your own courses and files.
