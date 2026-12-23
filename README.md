# Study Assistant

<p align="center"><b>Overview</b> &nbsp;|&nbsp; <a href="docs/INSTALL.md">Install</a> &nbsp;|&nbsp; <a href="docs/FILES.md">Your Files</a> &nbsp;|&nbsp; <a href="docs/SHORTCUTS.md">Shortcuts</a> &nbsp;|&nbsp; <a href="docs/HELP.md">Help</a> &nbsp;|&nbsp; <a href="CHANGELOG.md">Changelog</a></p>

---

Version 1.3.0. See the [changelog](CHANGELOG.md) for what changed in each release.

**A personal study desk for university coursework.** Keep a course's textbooks, lecture slides, notes, homework and exams in one library, read them side by
side, and let the app keep track of deadlines, grades and outlines. It runs on your computer, in its own desktop window, and your files, notes and grades stay there. The app goes online only for three things: **Import From Calendar** reads the calendar link you give it (and reads it again when the app opens, which you can turn off), notes with math load the MathJax library from the jsDelivr CDN when you open them, and **Report an Issue** opens a pre-filled GitHub page in your browser, which sends nothing until you press Submit there.

## Main features

- **Course library.** Import PDFs and HTML pages (textbooks, lecture slides, notes, homework, exams, syllabi) and browse them by type or by course (tiles), by the day, month or year they were
  added (a timeline that folds), or by title, as cards, tiles or a details table. Add files one by one, from a zip (after a confirmation page), or by pressing Update to read the folder you keep them in. Imports are copies; your originals are never changed.
- **Note Reader.** Interactive HTML notes with tabs for the notes, mind map, equation sheet, assumptions, quiz and errata, next to a PDF window. **Shift + click** an equation
  and its lecture slide or textbook page opens in a window at the right with a box around the equation; a click on a source line opens that source.
- **PDF reader.** Single, double or continuous pages, zoom and drag to move, search, and pen or highlighter drawing that is saved with the file.
- **Homework and exams.** Written helper and grade-explanation pages shown beside the problem or graded paper, with Gradescope grade reports and exam preparation pages.
  **Edit** a homework or an exam for its grade and your own notes, and an exam for **what it covers** (homework, study guides, lecture slides, written as ranges like `HW 3-4; Ch 1.1-4.3`);
  **Fill From Preparation** reads it from the exam's preparation page. An upcoming exam then shows its **review progress** (the study guide quizzes taken, a bar from Not Started to Ready,
  what to review first), and its **equation sheet** gathers the equations of the notes it covers, each in the box its guide gives it (key definition, key result, definition).
- **Courses and outlines.** Each course has what is coming up, its grades (what you need on the rest to finish with an A, B or C, a chart of what each part is worth), homework, exams, resources and a quiz. The outline builds itself from the syllabus or the lecture titles and
  can be edited as plain text.
- **Calendar and Task List.** A weekly (or day, or month) schedule with your classes, activities, events, deadlines and study sessions; blocks of courses, tasks and activities on the left
  to drag into the schedule, with a menu to rename, color, hide or delete each one. The Task List page shows every task by course, grouped and sorted by any column, and **Import From
  Syllabus** reads the homework, quizzes and exams of each course of the term (from its course page and its syllabus) into the list, to check and change. Terms (semesters) are
  chosen and managed from the list above the calendar, and Home shows what is due next.
- **Study planner.** Tasks have a due date and a time estimate, and the Calendar shows how much free time is left before each deadline (a green, yellow or red cushion) and warns when work does not fit. **Auto-Plan suggests** study sessions around classes, activities, events, travel, meals and showers: spread evenly over the days, in blocks that fit the work (homework in long blocks, exam review in shorter ones), with more time for a course whose quizzes went badly (for an exam, the quizzes of exactly what it covers), and, for an exam, a note of what to review (the chapters and homework it covers, weakest first). You tick the box of each session you want on your calendar; the rest disappear by themselves. Drag sessions and events to change them. Personal tasks can be planned in a break too.
- **Getting started and calendars.** New students get a short checklist on Home (it can be skipped). **Import From Calendar** brings in the assignments and events of Canvas, Brightspace,
  Google Calendar and Shovel from a calendar link (kept up to date) or an `.ics` file.
- **Prompts for your own AI.** Library > Import > **Prompt for AI** writes a ready-to-paste prompt for **Claude, ChatGPT or Gemini** for a study guide, a homework
  helper, a grade explanation, an exam reflection or an exam preparation page, with the format this app reads built in; download the page the assistant makes and import it.
- **Quizzes and eye rest.** Each chapter has up to four quizzes from your notes: conceptual questions, a timed 90-second speed round, guided numerical practice (step by step, with the reason for every option) and a closed-book round of equations to write from memory. They are taken separately and their scores count together in a total per chapter, kept even when a note is replaced; **View** opens the finished attempts of each quiz, and a chapter in parts (Ch 1.1, Ch 1.2 ...) is one box with a box for each part. Notes are called "Ch 1.1" or "Lec 21" as their file names say. A reminder to rest your eyes every 20 minutes, and a **Rest Now** button when you want a break sooner (the timer starts again).
- **Looks.** Light, Dark or your device's setting, three fonts, and 15 color themes: Graphite, Ocean, Forest, Plum, Lemon, Berries, Coffee, Carrot, two high-contrast themes (Teal and Coral, Violet and Lime), and five for color blindness, which also change the colors that mean done, passed and failed: Blue and Orange (Deuteranopia), Gold and Blue (Protanopia), Red and Cyan (Tritanopia), Purple and Yellow (Red-Green Weak) and Black and White (Achromatopsia).
- **Backup and moving.** Automatic snapshots, a library backup in a folder you choose, and Export My Files / Import (all of it, or only the courses and document types you tick) to keep a copy or take everything to another
  computer.

## Under the hood

- **Stack:** Python with [PySide6](https://doc.qt.io/qtforpython-6/) (Qt) for every window, SQLite for the data, PyMuPDF and pypdf for PDFs, Pillow and pillow-heif for images (`requirements.txt`).
- **Folders:** `core/` the database, queries and settings; `library/` file details, covers, naming, import, merge and outlines; `study/` notes, quizzes, equation sheets, errata and the tutorial; `planner/` the study planner
  (its scheduling logic is pure Python with no database or UI, so it is easy to test); `qtui/` every page, window and dialog; `datafiles/` backup, export and import; `desktop/` help and report; `tools/` the build scripts and the installer; `tests/`.
- **Your data is kept apart from the program:** the database and your files live in a data folder in your user profile, so updating or reinstalling never touches them.
- **Packaging:** PyInstaller builds the Windows app, and `tools/installer.py` is a tkinter setup wizard (update, uninstall or keep both versions, shortcuts, an uninstaller). There is no Mac build yet.
- **Tests:** about 825 tests in 60 files (`python -m pytest`), run against a temporary data folder, never the real one.

## How it was built

It was developed with Claude in VS Code. The project's standing rules for the assistant (what lives where, how to protect the user's data, the file formats the app reads, the interface conventions) are written down in [`CLAUDE.md`](CLAUDE.md),
including writing tests with every phase of work (see above).

## License

Copyright (c) 2026 Ethan Lee. Study Assistant is free software under the [GNU Affero General Public License, version 3](LICENSE): you may use, study, change and share it under those terms, and a changed version
you share must be shared with its source under the same license. The software it is built on, with its licenses, is listed in [THIRD-PARTY.md](THIRD-PARTY.md).

## Get it

- **Windows 10 or 11:** download `StudyAssistant-<version>-Windows-Installer.zip` from the [Releases](https://github.com/Chiyami1213/study-assistant/releases) page and follow [install on Windows](docs/INSTALL.md#install-on-windows-10-or-11). There is no Mac version at the moment.
- Your antivirus or Windows SmartScreen may warn about the app: **Study Assistant does not contain a virus** (see the note on the Install tab).
- **Check your download (optional):** every release has a `SHA256SUMS.txt` with the fingerprint of the file. In PowerShell run `Get-FileHash <file>`; if the result equals the line in the checksum file, the file is exactly the one published here.
- Problems, questions or ideas: the [Help](docs/HELP.md) tab, or Settings > Report an Issue inside the app.

## Help

Questions about installing, antivirus warnings, your files, backups and shortcuts are answered on the [Help tab](docs/HELP.md).

## What's new

**1.3.0**
- **Android phone app:** notes, PDFs, study guides, all four quizzes and your schedule on the phone, offline. Make its data with **Export for Phone** (Settings > Backup > Phone) or sync directly with **Connect Phone** over Wi-Fi or a USB cable; quizzes, ticks, tasks and terms changed on the phone come back to the PC. Build steps are in [mobile/README.md](mobile/README.md). See the [changelog](CHANGELOG.md).

**1.2.1**
- **Course icons and schools:** 131 course icons by field with a search box and a field box (a course without a chosen one gets an icon that fits its name), and a School box with about 240 US colleges and universities you can type to search.
- **Exams and quizzes:** exam review bars count the study guide quizzes done, a re-imported guide keeps its quiz scores after small edits, Delete Homework / Delete Exam, and the Quiz page names the right course.
- **Home and Courses:** Home suggests marking a finished course Completed, the Status menu on every course tile, an exam you finish leaves Coming Up, Update Files with one box per status and a progress window, Export and Import of a part (merge), five color-blind themes, and closed-book cards with "16×" labels. The tree of knowledge is gone. See the [changelog](CHANGELOG.md).

**1.2.0**
- **Exam scope and review progress:** Edit on every homework and exam (grade, notes, what an exam covers, Fill From Preparation), the review bar of each upcoming exam, Auto-Plan that follows the quizzes of what an exam covers, equation sheets with the guides' importance boxes, and a course tour that walks through it all.
- **Quizzes:** View for each quiz, chapters in parts shown as nested boxes, Ch / Lec numbering from the file name; **15 color themes**; tables in one rounded box, columns that line up, and button text that is never cut.
- **A native program.** Study Assistant is now a native desktop program (Qt) instead of a web page in a window: it opens and moves faster, works the same on every device, and uses the same data folder as before. Every page is native, including the Calendar with dragging, resizing and dropping, the PDF reader with drawing, helpers and grade pages beside the paper, merging courses, the syllabus and outline editors, the tour and all of Settings.
- **Exam countdown on Home** in the course's color (midterms from 2 weeks, finals from 3 weeks before the first final, set with the gear at the top right of Home) and the days to the last lecture; a **Not Graded** list in the Homework tab; a **quiz check** whenever a study guide is replaced.
- **Auto-Plan suggests, you accept**, with what to review for each exam session and block lengths chosen by the kind of work; **Study Guides** as a category of their own in the Library and Resources; the planner's **Daily Times on a slider**; the loading screen with its progress bar is back; every Library card and tile is the same size. See the [changelog](CHANGELOG.md).
- Install it with `StudyAssistant-1.3.0-Windows-Installer.zip`; `python run.py` starts it from the source. The Mac builds stopped with the web interface (the last one is 1.1.3).

**1.1.3**
- **Up to four quizzes for every chapter** in the course Quiz tab: conceptual questions, a timed speed round, guided numerical practice and a closed-book round of equations to write from memory, taken separately and counted together in the chapter's total. Guides may have any mix of them.
- **Speed round time** is set with the gear at the top right of the Quiz page as seconds for each question (5 by default), so each round has its own total.
- **Rest Now** in the menu starts an eye rest whenever you want one and starts the 20-minute reminder again.
- A **tidier course menu**: the courses are indented beside a thin grey line, a section's courses have their own line.
- A **guided tour for every new course** (syllabus, files, AI pages), **Home** also lists lab reports and projects, and **Prompt for AI** follows the newest study guide rules.

**1.1.2**
- **Remove Files** in bulk (Library > Import), **Update From Folder** that finds newer versions of files you already have, and Done on Home and in the Task List kept in step.
- Left-aligned menus, and a tutorial that names Shovel and the Replace or Keep choice.

**1.1.1**
- **Color themes** (Settings > Appearance): Graphite (the original look), Ocean, Forest and Plum.
- **Clear Auto-Plan** removes the study sessions Auto-Plan made that have not started; **Safety Copies Folder** (Settings > Backup) lets you keep the app's own copies elsewhere, for example in OneDrive.
- **Smoother tour and imports:** the guided tour works with the arrow keys and its box no longer lags; Update From Folder and Import a Zip no longer shift the table while you tick files, and have
  Select All, Deselect All and Changed Only.
- A smaller download (about 40 MB less).

**1.1.0**
- **Getting started and calendars:** a **Getting Started** check chain and a guided tour for new students (a box and an arrow show where to click; it can be skipped and started again), and **Import From Calendar**: the assignments and events of Canvas, Brightspace and Google
  Calendar from a calendar link (kept up to date) or an `.ics` file.
- **A study planner and a new Calendar:** terms, classes, activities and events, tasks with estimates, a cushion that shows how much free time is left before each deadline, Auto-Plan, a study
  timer, dragging on the schedule (with the repeating-event questions), and a **Task List** with **Import From Syllabus**.
- **Courses:** a course page with what is coming up, grades and the syllabus; **Merge Courses**.
- **Library:** sort by type, course or date added; Cards, Tiles or Details; Import a Zip, Update From Folder and **Tidy Up**; and **Prompt for AI** (for Claude, ChatGPT and Gemini), which writes the prompt that makes your own
  AI assistant produce study guides, helpers, grade explanations and exam pages in the format the app reads. A graded Gradescope paper is read for its grade report by the app itself.
- **Study Assistant for macOS** (Apple silicon and Intel): a disk image to drag into Applications; files in `~/Library/Application Support/Study Assistant`.
- **New setup wizard** for Windows: sharp on high-resolution screens, with a welcome page, the choice to update, uninstall first or keep both when it finds an installed version,
  Desktop and Start menu shortcut options, an antivirus heads-up, and a last page with links to this page and its Help section.
- **Faster on small devices** (Settings > Speed and Effects), Help and Report an Issue in Settings, and a loading screen with a progress bar.

The full history is in [CHANGELOG.md](CHANGELOG.md).

## Gallery

(With made-up courses and files.)

<table>
    <tr>
    <td><img src="docs/gallery/home.png" alt="Home: exam countdown, exam preparation and homework progress, and what is due"><br><sub><b>Home</b>: the exam countdown, how ready you are for each exam, homework progress and what is due</sub></td>
    <td><img src="docs/gallery/calendar.png" alt="Calendar: classes, deadlines and the study sessions placed around them"><br><sub><b>Calendar</b>: classes, deadlines and study sessions, with your courses on the left</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gallery/task-list.png" alt="Task List: tasks by due date, category or course"><br><sub><b>Task List</b>: every task by due date, category or course, with its cushion</sub></td>
    <td><img src="docs/gallery/courses.png" alt="Courses: one card for each course"><br><sub><b>Courses</b>: one card for each course, by status</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gallery/course-page.png" alt="A course page with what is coming up, grades and tabs"><br><sub><b>Course page</b>: what is coming up, grades, syllabus and understanding</sub></td>
    <td><img src="docs/gallery/course-exams.png" alt="A course's exams with their review progress and equation sheets"><br><sub><b>Exams</b>: what each exam covers, how far your review has come, and its equation sheet</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gallery/edit-exam.png" alt="Edit Exam: the grade, notes and what the exam covers"><br><sub><b>Edit Exam</b>: the grade, your notes and what it covers, or Fill From Preparation</sub></td>
    <td><img src="docs/gallery/quiz.png" alt="Quiz: the quizzes of each chapter, parts in nested boxes"><br><sub><b>Quiz</b>: up to four quizzes a chapter, chapter parts in one box, View for each quiz</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gallery/note-reader-equation.png" alt="Note Reader: Shift + click an equation and its slide opens beside the note with the equation boxed"><br><sub><b>Note Reader</b>: Shift + click an equation and its slide opens beside the note, the equation boxed</sub></td>
    <td><img src="docs/gallery/course-homework.png" alt="A course page: homework with its helper and solution"><br><sub><b>Homework</b>: each problem set with its solution, graded paper and helper</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gallery/course-outline.png" alt="A course outline built from the lecture titles"><br><sub><b>Course outline</b>: built from the syllabus, the lecture titles or the study guides, and editable</sub></td>
    <td><img src="docs/gallery/prompt-for-ai.png" alt="Prompt for AI: a prompt that makes your own Claude, ChatGPT or Gemini write a page in the format the app reads"><br><sub><b>Prompt for AI</b>: a ready-to-paste prompt for a study guide, helper, grade explanation or exam page</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gallery/themes.png" alt="Settings: 15 color themes, light or dark, three fonts"><br><sub><b>Appearance</b>: 15 color themes, five of them for color blindness, light or dark, three fonts</sub></td>
    <td><img src="docs/gallery/library.png" alt="Library: files by type"><br><sub><b>Library</b>: slides, notes and textbooks by type</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gallery/library-courses.png" alt="Library: files by course"><br><sub><b>Library by course</b>: a tile for each course</sub></td>
    <td><img src="docs/gallery/library-timeline.png" alt="Library: files in a timeline by day added"><br><sub><b>Date added</b>: a timeline by day, month or year</sub></td>
  </tr>
  <tr>
    <td><img src="docs/gallery/backup.png" alt="Settings: backup, export and import"><br><sub><b>Backup</b>: library backup, Export My Files and Import</sub></td>
  </tr>
</table>
