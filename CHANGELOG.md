# Changelog

<p align="center"><a href="README.md">Overview</a> &nbsp;|&nbsp; <a href="docs/INSTALL.md">Install</a> &nbsp;|&nbsp; <a href="docs/FILES.md">Your Files</a> &nbsp;|&nbsp; <a href="docs/SHORTCUTS.md">Shortcuts</a> &nbsp;|&nbsp; <a href="docs/HELP.md">Help</a> &nbsp;|&nbsp; <b>Changelog</b></p>

---

## 1.3.0 (2026-12-24)

- **Study Assistant for Android phones.** A new phone app (`mobile/`, built with Android Studio, see `mobile/README.md`) works offline from an export of the PC: Home (exam countdown, today, due next), Courses with their tabs, the Library, study guides full screen with swipe tabs and slide links, the PDF reader (pinch zoom, search, page remembered), helpers and grade explanations beside their paper, all four quiz types with results and attempt history, and the schedule (day, week, month, tasks with cushion).
- **Export for Phone and Import Phone Results.** Settings > Backup > Phone writes the phone's zip (choose courses and document types; textbooks are left out unless ticked) with a progress bar in percent, and adds back what was done on the phone: quiz attempts, ticked work, and tasks and terms added, changed or deleted there. Importing the same results twice adds nothing.
- **Phone app icon.** The Android app now has the desktop app's mortarboard icon instead of the default one.
- **Connect Phone (Wi-Fi or USB).** Settings > Backup > Phone > Connect Phone lets the phone sync directly while the window is open: type the address and the six-digit code on the phone and press Sync Now (it sends its results, then gets a fresh export). Use USB Cable does the same over a cable (needs adb from Android Studio): it opens the phone app, which asks you to allow the connection; tap Allow and it syncs with nothing to type.
- **On the phone only:** a color theme of its own, Manage Terms (add, edit, make active, choose the term shown) and task management (add, edit, delete), the whole term on the schedule (with the classes of courses finished this term), and the guides' own Contents button in portrait.

## 1.2.1 (2026-12-09)

- **Save as PDF.** An html page opened from the Library (an equation sheet, a study guide, a helper) has **Save as PDF** at the top right; Ctrl+P and a page's own Print button do the same (the program's web view has no print window, so before nothing happened). A progress window shows while the PDF is written. The PDF is on white paper and can be printed or kept; an equation sheet is one column on paper and every equation is shown whole (no scroll bar; a very long one is made smaller to fit the page).
- **Page layout of a saved PDF.** Save as PDF first asks the Page Layout: Portrait, Landscape, or Landscape, Two Pages Side by Side (two pages on each sheet, the text keeps its size). The choice is offered again the next time.
- **No empty last page.** The PDF of an equation sheet no longer ends with an empty page (the space under the last line started one when the last equation ended near the bottom of a page).
- **A project counts for the grade.** A part of the grade can count from one graded item by its title (Counts From: Project): add the item as an event of the course, and it gets Add Grade in the Exams tab. Counts From is read however it is typed (Homework, Exam, Final Exam; before, only a few lower-case words were read and the score stayed Not Graded).
- **Choose a course icon.** Add Course and Edit Course have an Icon row: Choose Icon opens 131 icons by field (Aerospace, Mathematics, Biology and Medicine, Business and Economics, Humanities ...) with a search box (an icon's name or a subject, such as "orbital") and a field box. A course without a chosen icon gets one that fits its name, number or category (Orbital Mechanics: an orbit transfer).
- **School list.** The School box of Add Course and Edit Course offers about 240 US colleges and universities by their full names (Georgia Institute of Technology, Purdue University ...); type any part of the name to find it, or type a school that is not listed.
- **Edit Course photo buttons fit.** Choose Photo and Remove Photo keep their full text; the photo note ("The photo will be removed", a file name) sits on its own line under them.
- **Quiz course box.** A course that got its study guides after the Quiz page was opened is named in the course box when its quizzes are opened (before, the box still named another course).
- **No duplicate guides after an update.** Update From Folder replaces the Library's copy of a file with the same name even when the book it remembered for that file was deleted since (before, such a file was added a second time, and the Quiz page showed its chapter twice).
- **Home suggests finished courses.** When an active course's term is over (its exam period included), or every homework and exam of it has a grade and every task is done, Home asks whether to mark it Completed (Mark Completed / Not Yet; Not Yet is remembered for that reason).
- **Closed-book cards show their labels.** "used 16×" and "★ likely" of a guide's closed-book round are small outlined labels after the prompt ("16×", "★ likely") instead of text run into it.
- **Study Planner Settings fits its window.** The time zone has a row of its own, the window is as wide as its contents need, and nothing scrolls sideways or is cut.
 An exam checked off on Home or in the Task List no longer shows under Coming Up and Next Due on its course page.
- **Tree of knowledge removed.** The All tab of Courses no longer has the Tree of Knowledge button and page.
- **Course status from the tile.** The ⋯ menu of a course tile has Status (Active, Self-Study, Completed, the current one ticked): the course moves to that tab without opening Edit Course.
- **A re-imported guide keeps its quiz scores after small edits.** A quiz counts as changed only when a question, its context, an option or the right answer changes; a new explanation, hint or section name, or a word now spelled the US way (traveled, centered, color), keeps every attempt. (Before, the US spelling update of the guides erased quiz scores that still applied.)
- **Exam review bars show quizzes done.** On Home and the course page the bar is the share of the exam's study guides whose quiz is done (13 of 13 = full); the score is shown beside it as the average.
- **Prompt for AI texts updated.** The study guide rules and the homework and exam pages prompt are the newest versions (US spelling rule, wide math, canvas LaTeX, one sign convention, lab tutorial and label rules, no red text in math, side-by-side lab layout, link icon sizing).
- **Export and Import a part.** Export My Files and Import open a window with two lists to tick: the courses and the document types (Homework, Lecture Notes, Textbook ...). Everything ticked is the usual full export or import; a part exports only the ticked files with a database cut down to them, and importing a part is a **merge**: a course you already have (same code and name) gets the new files and the rows it lacks (homework, exams, class times, outline, tasks, quiz attempts, syllabus, equation sheets), a new course is added, a file you already have is not added twice, and nothing is replaced or removed.
- **Exam review counts study guide quizzes.** Home's Exam Preparation and the course's exam review count one quiz for each html study guide in the exam's scope (as the Quiz page lists them), done once any of its counted quiz types is taken: "9/10 quizzes done". Which types count is **Quiz Settings > Count for Exam Review** (the gear at the top right of the Quiz page) (Conceptual Questions and Speed Round to start with; Guided Practice and Closed-Book Round can be added). A pdf of handwritten notes (type Notes) is no longer counted.
- **Delete a homework or an exam from its Edit window.** The Edit window of a homework or an exam on the course page has a red **Delete Homework** / **Delete Exam** button (it asks first). The row leaves the course page and is not brought back by a Library file or a task; the task in the Task List and the Library files stay.
- **Letter-grade scales read right.** A syllabus whose scale uses the ≥ sign ("A ≥ 88%", the Symbol font's ≥ in a pdf) was read one letter off (B ≥ 88%, C ≥ 75% ...), so a grade showed one letter low; a percent is now only paired with a letter on its own line, "97.0-100% : A+" gives the low end, plus and minus grades in two columns are kept, and "F < 50%" is read as F.
- **Quiz and Home settings on their pages.** The Quiz settings (speed round time, Count for Exam Review) and the Home settings (when the exam countdown starts) left the Settings page: a gear at the top right of the Quiz page and of Home opens them.
- **Update Files, one box per status.** New, Changed and Already in the Library are separate boxes with their counts (New and Changed ticked to start with; Already in the Library replaces those copies); the File column shows the folder and the file name.
- **Import message closes by itself.** The message after an import closes after 3 seconds; untick its box Close by Itself After 3 Seconds to keep it open (remembered).
- **Import progress.** Add Files, Update From Folder and Update Files show a progress window while they import: the file being imported, "3 of 5", a bar, and Cancel (it stops before the next file; the files already imported stay).
- **Update Files is back.** The course page's Update Files and the Library's Update From Folder open one window again: the folder your files are kept in is remembered (for each course, else the Library's), read at once and counted (new, changed, already in the Library); **New and Changed Only** or **Replace All**; Read Folder Again; and **Add Files** for one file, several files or zips in the same window.
- **Export and Import window.** The courses of this semester come first (under Active This Semester), then the others by code; "1 file" is written in the singular.
- **Equation sheets.** The notes of an exam's sheet are written as ranges, as the scope is (Ch 1.1-2.2, not every note).
- **Course page bars.** The exam review bar and the Understanding bars are colored by their percent, the same as Home's (red, orange, yellow, yellow-green, green); the status pills keep their status color.
- **Home columns.** Course Status sits at the top right beside the term tiles and the Exam Countdown; in Upcoming Work and Completed the course chips, the grey labels and the dates each start in one column, every chip and label as wide as its own text.
- **Course Status on Home.** At the top right of Home, each course with a syllabus grading and a graded item shows its grade so far: the letter in a pill (green for an A, yellow for a B, red for a C and below, in the theme's colors, so the color-blind themes recolor it) and the percent. A click opens the course.
- **Home labels.** Homework rows have a grey Homework label like Exam and Project (longer course codes are no longer cut).
- **Tutorial keys.** In the guided tour the Left and Right arrow keys go back and on, and Esc closes it (as Close Tutorial); keys typed in a box stay with the box.
- **Danger Zone in red.** Its heading, text, box, button and icon are all in the theme's red.
- **Prompt for AI, updated again.** The study guide and homework / exam prompts add: concise prose with keyword underlines on every homework, exam and preparation page, lab explanations in a circled ? that never overlaps the drawing, canvas labels that never overlap or leave the canvas (checked at 1200, 700 and 390 px), and all helper text (hover boxes, ? popups, tooltips) in lower case with the usual exceptions.
- **Eye rest.** The "Nice work. Your eyes are rested." card closes by itself 3 seconds after a rest (it stayed 15 seconds), and after a required rest it no longer waits for Resume Studying.
- **Fixes.** On a new device the loading screen no longer covers the welcome window that asks whether to start or skip the tutorial (it opens after the program is on the screen). A course page's Homework tab now lists the homework that only exists as a Library file (Add Files) or as a Homework task of the Calendar (Task List, calendar feeds, Import From Syllabus), with the task's due date; one you delete does not come back.
- **Gallery.** The README gallery shows the color-blind themes: Home and Quiz in Blue and Orange (Deuteranopia).
- **Shift + click an equation.** In a study guide, hold Shift and click an equation: its lecture slide (or lecture notes, or textbook page) opens in a window at the right of the Note Reader, on the page the equation is on, with a box around it. The source line is read in more forms ("Handwritten notes p. 9 · Lec 7 Vorticity slides 2–13", "Lec 15 slides pp. 2–9", "Similarity slides pp. 1–10"). A page whose equations are pictures, handwriting or a scan opens without a box. A plain click on an equation no longer opens anything.
- **Prompt for AI, replaced.** The study guide and homework / exam prompts are the newest versions of the rules, written for any course: they ask for all the sources first, then plan, build a pilot to confirm the style, build the rest and check everything (proofreading, a content cross-check against the sources, recomputed numbers, layout); new rules for math strings (no `<`, `>` or `&`), ResizeObserver, the lab layout, 3D beside key equations, the three-part quiz and math error scans. A prompt for one page leaves out the whole-course workflow. Practice exam pages (`Midterm 2 Practice Helper`, `Practice Solutions`) are filed as Practice Exam pages, never paired with the real exam.
- **Tutorial.** The getting-started tour shows the Note Reader with Shift + click on an equation, and Home's Exam Preparation; the course tour mentions Exam Preparation on Home.
- **Settings help in a ?.** The explanation of each Settings section (Appearance, Font Style, Time Format, Eye Rest, Quizzes, Home, Backup, Export and Import, Keyboard Shortcuts, Report an Issue) moved from a paragraph under it into a circled ? at the top right of its heading: point at it or click it. Links, live status lines and warnings stay on the page.
- **Progress bar colors.** The bars of Exam Preparation and Homework Progress on Home are red under 25 %, orange under 50 %, yellow under 75 %, yellow-green up to 99 % and green at 100 %, in every color theme.
- **Exam Preparation on Home.** Above Homework Progress, each exam of the Exam Countdown has a line with its review: the level, the study guide quizzes of its scope taken and how ready you are, on a bar in the level's color ("Scope not set" until Edit on the course's Exams tab sets it).
- **Fixes.** An exam's scope is written with ranges (HW 3-4, Ch 1.1-4.3, Ch 1.2-2.2, Ch 3.1-3.2) and read back the same way; Home's Upcoming Work no longer lists what an exam covers (it is in the tooltip of its name) and never scrolls sideways; the course list no longer shows its grey lines in the closed menu rail; the text of a button or a drop-down box is never cut (any too narrow for its text is widened; in the Note Reader the course and kind boxes are as wide as their text, only the file box shrinks).
- **Tutorial.** The course tour has two more steps: Set Up the Exams (Edit and What It Covers, Fill From Preparation, review progress, equation sheets; it opens the Exams tab and scrolls to what it points at) and Quiz Yourself (the Quiz page, View for each quiz); the getting-started tour ends with the Quiz page and exam scopes.
- **Exam scope and review.** Every homework and exam has an **Edit** button (a pen): the grade, notes of your own (shown under the row) and, for an exam, what it covers (homework, study guides such as Ch 3.1, lecture slides, a line of your own, or everything so far), in scrolling lists side by side; **Fill From Preparation** ticks what the exam's preparation page lists in its coverage map (rows marked Low or Skip are left out). An upcoming exam with its scope set shows its review status: the study guide quizzes taken, a bar of how ready you are (Not Started, Needs Work, Passing, Ready) and what to review first. Auto-Plan plans an exam's study time from the quizzes of what it covers, and its sessions follow the same scope.
- **Equation sheets.** Each exam has **Choose Notes**, a window with a scrolling list of the notes to tick (the exam's scope is ticked to start with); the sheet keeps the boxes of the new study guides (red key definition, yellow key result, green definition, black other) with a legend.
- **Chapters in parts.** In Understanding and on the Quiz page a chapter in parts (Ch 1.1, Ch 1.2 ...) is one box with a box inside for each part.
- **Eleven new color themes.** Lemon, Berries, Coffee and Carrot, two high-contrast themes (Teal and Coral, Violet and Lime), and five for color blindness: Blue and Orange (Deuteranopia), Gold and Blue (Protanopia), Red and Cyan (Tritanopia), Purple and Yellow (Red-Green Weak) and Black and White (Achromatopsia). A color-blind theme also gives the colors that carry a meaning (Home's progress bars, Strong / Passed / Failed, an exam's review, the cushion, right and wrong quiz answers) in colors that type tells apart instead of red against green; a pill takes black or white text, whichever reads better; the empty part of a progress bar is faded in the high-contrast and color-blind themes, so an empty bar never looks full. A yellow button carries dark text.
- **Smaller things.** Tables have one rounded box (no square corner over it); the grade table's columns are Item, Weight and Current Score; the links of a homework or exam start at the left with no gaps; Home's Upcoming Work and the course's Coming Up line up their dates and kinds in columns, the bars and statuses of Understanding line up, and Progress is **Homework Progress** with the count at the right.
- **View for each quiz.** Every quiz of a chapter that has attempts (conceptual questions, speed round, guided practice, closed-book round) has its own **View** beside Retake and its trash can: it opens that quiz's finished attempts, and its Clear Attempt History clears only that quiz.
- **Prompt for AI, updated.** The study guide and homework / exam prompts follow the newest rules: four equation box styles (yellow key, green definition, red key definition, black), Assumptions List, In Short and Model Assumption boxes, foldable slide questions, lecture-focused content, readouts that stay in their boxes, concise plot legends, lab tutorials, keyword underlines and the stricter checks before delivery.
- **Ch and Lec numbering.** A note is called "Ch 1.1" or "Lec 21" by the file name it was imported with (`library/naming.py` `note_word`), in the quiz list, the Note Reader, equation sheets and homework buttons; "CH 1.1" is read as one number. The Overview's finish-with table lists A, B and C; the Grades section has three columns (numbers, pie chart, parts table) and its tables always show every row; quiz bars take their status color; every list row is a full box with left-aligned dates; the quiz page has a back-to-top button; the outline editor's number column shows its full header and has **Use Study Guides**; the quiz tiles leave room for the back-to-top button; a long course name no longer cuts the menu's selection box.
- **Task List like Shovel.** The Task List has Shovel's format: All Tasks and each course (in its own color, with the number of its open tasks in a round badge) on the left, a big title with + Add New Task, Group By and Sort By boxes, a table with the columns Name, Course/Activity, Category, Due, Still Needed and Cushion, groups you can fold, and a round check in the color of the course.
- **Calendar, more.** The day header and the all-day strip stay at the top of the grid while you scroll; a study session shows its course ("AE 6451 · Study"); **Auto-Plan** from a later week plans from the first day on show (tasks due before it keep their sessions); the planner settings (gear) have **Study on Weekends** and **Study During Breaks and Holidays**.
- **Task List, more.** The category, the due date and the time still needed are edited by clicking the box; the controls share the title's row; every menu in the app drops its trailing dots and has icons; the date boxes open a calendar with the month on top, one letter for each weekday and the chosen day in a circle.
- **Homework links.** In the Homework tab, **Problem** (and **Graded**) opens the paper by itself; **Helper** (and **Grade Explanation**) opens the paper with the helper (or the grade explanation) beside it.
- **Helper progress is saved in the page.** The ticks and progress of a homework or exam helper, a grade explanation, a preparation or a reflection (the done boxes, the lessons list, the study plan) are kept inside the stored html page like highlights, so they stay when the page is replaced by a newer file, and travel with a backup or an export.
- **Quit confirmation.** Closing the window asks "Do you want to quit Study Assistant?" with **Quit** and **Stay** (Stay is the default), so a stray click on the close button does not end your session.
- **Personal time and travel to class.** The planner's settings (gear) have **Personal Time**: a shower and the three meals (30 minutes each to start with) or anything you add, each with the time of day you like it and its length. They show on every day of the Calendar and Auto-Plan leaves them alone; when one overlaps a class, an activity, an event or the travel to it, it moves the shortest way to the nearest free time (up to 3 hours, else it is left out of that day). **Travel to Class** adds minutes before and after every class (10 and 10 to start with) as busy time.
- **Auto-Plan suggests; you accept.** Auto-Plan no longer fills the calendar by itself: it draws the study sessions it suggests as light dotted blocks, each with a check box at its bottom right. Tick a box and that session is added to your calendar. Nothing already on the calendar is changed or replaced (use **Clear Auto-Plan** first to plan from scratch). You are never made to decide: the suggestions stay, unchecked, for as long as you like (also after the app is closed), and one you do not tick disappears by itself when its time has passed, its task is done, or something else is put in its place. The suggested time is shared evenly over the days: each block goes to the day with the least study planned, so one day is not packed while the next stays empty.
- **What to review, and how long.** Each study session of an exam says what it is for: the chapters and homework the exam covers (its **Covers** text: "HW 4, HW 5; Chapters IV, V, VI"; everything when it is cumulative), the weakest first (a failed or untaken chapter quiz, a low homework grade), the weak ones more than once, and the last session a **Final Review**. A quiz task names the chapter quizzes still to pass. Auto-Plan also chooses the block length of each task (planner settings, **Choose the Length of Study Blocks for Me**): homework and projects get the preferred block, exam review shorter blocks on more days (90 minutes, 75 when the quizzes of the course are failed), quizzes and reading an hour at most, and longer blocks when few days are left.
- **Study Guides.** The interactive html notes now have a category of their own, **Study Guides**, in the Library (a tile, a filter and its own heading with Sort: Type) and under a course's Resources, apart from Notes (a PDF of handwritten notes ...).
- **Loading screen is back.** The program opens with its dark loading screen again: the outlined mortarboard, "Study Assistant", "Starting..." and a red bar from 0 to 100 % (at least a second, and never ahead of the start-up work) before the window appears.
- **Daily Times on a slider.** In the planner settings each weekday's Wake Up, Start Studying and Bed times are three round handles on a bar from 00:00 to 23:59 (drag the bed handle past the right end for a bed time after midnight).
- **Faster start.** The program opens in about half the time (settings and the Library are read once instead of hundreds of times while the pages are built, and the Quiz and Calendar pages no longer draw themselves twice).
- **The installed program starts.** The packaged program was missing Qt's SVG module and stopped with "unhandled exception" at start-up; it is bundled now, and a test checks that every Qt module the program uses is listed for the build.
- **Add your scores.** Each homework and past exam in a course's Homework and Exams tabs has an **Add Grade** button (**Edit Grade** once it has one): type the score, what it was out of (100 to start with) and, if you like, the grader's notes; an empty score takes the grade away again. Home, the course Overview and Auto-Plan use it at once.
- **One Graded page.** A homework's **Graded** link replaces the two links Graded and Grade Explanation. It opens the graded PDF on the left (a Gradescope copy, or the paper the grader marked) and the written grade explanation on the right; with no graded PDF the left side shows the paper as it was handed in, and with no written explanation the app's own grade panel is shown. On a Gradescope copy the grader's marks are on the paper from the start: a box round each problem with its score (red when points were lost, green for full marks) and a numbered badge on every comment; a click in the explanation emphasises the problem or comment and shows its page (the marks used to land on the grade report pages in front of the student's pages). A grade you typed with Add Grade is shown as the total when the paper has no report.
- **Marks on a paper the grader marked by hand.** A graded paper that is not a Gradescope copy has no grade report, so the written grade explanation says where things are: a card with `data-page` (and any line or grader comment with `data-page`, `data-y`, `data-x`) is drawn on the paper and shown when you click it; **Prompt for AI** now asks for these. For the pages you already have, click a problem, scroll the paper to it and press **Set Place on Paper**: the app remembers it. The extra credit card (`id="ec"`) marks its problem too, and a click in a grade explanation now works on every graded paper (it did nothing when the paper had no report).
- **Tables.** Tables have the same grey as the tiles around them. The Add Grade / Edit Grade buttons, the dates and the status pills of the Homework and Exams rows line up.
- **Clear one quiz.** On the Quiz page every quiz of a chapter that has attempts has its own trash can beside Retake: it deletes the recorded attempts of that quiz only (the other quizzes of the chapter and saved unfinished quizzes are kept). **Clear Attempt History** (with a trash can icon) moved to the top right of the page and still clears every attempt of the course; the View window of a chapter has the same button for that chapter.
- **Menu: the sections open on hover too.** Moving the mouse onto Active, Self-Study or Completed opens a folded list; it folds again when the mouse leaves the menu (a click keeps it open).
- **Homework and Exams rows.** The links (Problem, Solution, Graded, Helper) each keep their own column, the titles, dates and statuses line up with equal gaps, and the status uses the same font size as the buttons. Tables show all their rows (the grades and weights table no longer scrolls).
- **Cancel an export.** While **Export My Files** packs, a **Cancel Export** button stops it within a moment and deletes the unfinished zip (nothing else is changed). The progress text of an export and an import is above the bar now, so it no longer runs over the next row.
- **Menu: Courses opens on hover.** Moving the mouse onto Courses in the menu slides its list of courses open, on any page; another item closes it again.
- **Exams tab.** A course with no exam behind it (only a final ahead) no longer shows an empty Past Exams heading.
- **Taskbar icon.** The program gives Windows a new identity name, so the taskbar shows the program's own icon again instead of a remembered generic one.
- **Fewer, longer blocks; homework first.** Auto-Plan cuts a task into blocks of about the **Preferred Study Block** (2 hours to start with; planner settings) instead of many short ones, so you switch topics less, and spaces them toward the due date. **Homework** is not spread: it starts as early as there is room, in the longest free stretches. A meal or a shower in the middle of a study session splits it into two sessions around it, and a long title in a session block no longer overlaps its second line.
- **Auto-Plan spreads the work.** Auto-Plan now shares the time of a task over all the days from its start to its due date, weekends too when **Study on Weekends** is on (switch **Spread Study Until the Due Date** turns it back into filling the first free days). Planning from a later week keeps the sessions of the earlier weeks and plans from the week on show up to each due date.
- **Drop-down boxes.** Every drop-down box (category, course, ...) opens the same menu as Sort By and Group By: a tick before the chosen item, no coloured bar or background.
- **Finished early.** When a homework or exam is finished early, clicking **Auto-Plan** again removes its study sessions that have not started (also the ones you placed yourself) and plans the open tasks into the time that came free.
- **Auto-Plan looks at your quizzes and at what an exam covers.** A course whose quizzes went badly gets more study time (the unaided average of its chapters: below 60 % about 25 % more, below 40 % about 50 % more; at 80 % or more about 10 % less; a course with no quiz taken is planned as estimated), and an exam that covers only part of the course (its **Covers** box lists homework or chapters; leave it empty or write "everything so far" for a cumulative final) is planned at about half of the usual time. The Calendar tells which courses got more or less time. The planner settings (gear) have a switch, **Plan More Time When Quizzes Go Badly**, and the event window has the **Covers** box.
- **Smoother folding.** Every list that folds (the groups of the Task List, the timeline of the Library, the sections of the menu, Completed on Home, the lists of the Calendar panel and the sections of Settings) now slides open and shut instead of appearing at once.
- **Fixes.** Every Library card is the same size and every tile is the same size: a title, type or author that does not fit ends in "..." instead of wrapping onto more lines (so nothing overlaps the cover or the course chip); the category, due date and time boxes of the Task List keep their size while you edit them.
- **Quiz main page.** The Quiz menu item opens a tile for each course that has quizzes (the Courses page's tiles, with the number of chapters and quizzes and the average score); a tile opens that course's quizzes, **All Courses** goes back, and the course box lists only courses with quizzes. The course page's Quiz tab button is **Open Quiz**.
- **Calendar.** Edit Schedule, Auto-Plan and Clear Auto-Plan are one row; the hour height is changed by dragging the hour labels (the pointer becomes a double arrow); an arrow button folds the left panel; a gear beside the term box opens the **study planner's settings** (they moved out of Settings): wake up, **start studying** and bed time for each day (a bed time after midnight, such as 00:30, works), the time zone, the smallest study block and the warning.
- **Time format.** Settings > Appearance: **24 Hour** (the default, 14:30) or **12 Hour** (2:30 PM) for the Calendar, the Task List, Home and the time boxes.
- **Library.** The type tiles have icons, and the Date Added timeline has its line and dots again. Buttons have the icons of the old interface (Merge Courses, Add Course, Edit, Start Timer, ...). Task List Group By and Sort By are menus with a tick.
- **Font Style** in Settings > Appearance: **Quicksand** (the default), **Source Sans** or **Atkinson Hyperlegible** for the text of every page, the helper panels and the quiz (pages that are already open change the next time they are opened).
- **Course Overview.** The grades have the old layout again: the tiles and the "To Finish With" table on the left, a donut chart of what each part of the grade is worth on the right, with a color for each part.
- **PDF reader.** The toolbar is one row of icons (page, zoom out, zoom in, fit, page layout) with a tooltip for each; the Reference windows of the Note Reader can be made narrow. **F5** reads the open page again (Ctrl+F5 too), and the mouse wheel scrolls smoothly in guides.

## 1.2.0 (2026-11-28)

- **A native program.** Study Assistant is now a native desktop program (Qt) instead of a web page in a window: `python run.py`, or the installer zip. Every page is native: the menu, Home with its getting-started checklist, the Calendar (week, day, month, terms, Auto-Plan, the study timer, the blocks on the left, dragging, resizing and dropping, the schedule editor, activities and weekly times), the Task List (with Import From Syllabus, Import From Calendar and Default Estimates), the Library (with Tidy Up and Prompt for AI), the viewer of every file (a PDF with drawing, notes, helpers and grade pages beside the paper), the Note Reader, Courses (with the tree of knowledge, Merge Courses, the syllabus and outline editors and the equation sheets), the Quiz page and all of Settings. The data folder is the same as before, so nothing has to be moved. The web interface (Streamlit) is gone, and with it the Mac builds until a native Mac version exists.
- **Note Reader links.** A slide number in a note ("Lec 3, slide 2") and a click on an equation open their source in a Reference window next to the note: the lecture slides or lecture notes, or, with **Shift**, the textbook page. Clicks inside notes, helpers, grade pages and quizzes now reach the app on every device (the page carries the Qt WebChannel script itself).
- **Smaller things.** A round back-to-top button floats at the bottom right of Settings once you scroll down; the tutorial's Skip button is **Close Tutorial**; time zones are listed with spaces ("America/New York"); progress bars use the theme's accent color; the tab strip of the Note Reader no longer has its own background; the outline of the current item in the open menu is no longer cut off at the right edge; the sections of the course list (Active, Self-Study, Completed) have an arrow that folds and unfolds them.
- **The same look.** Pages keep the look of the web interface: the cards of Appearance, the strip of colors for each theme, the tabs of Settings, the colors of the courses, the bubbles of the tree.
- **PDF reader.** Pages drawn by Qt in four views (scroll, one page, two pages, scroll two wide), zoom, search with its matches marked, marks for a problem or a grader's comment, and pen, highlighter (it follows the lines of text) and eraser that save into the same files as before, with the keys of Settings > Keyboard Shortcuts.
- **Works on every device.** The window fits small screens, fractional display scaling is drawn as it is, the closed menu shows only its icons (no cut-off letters), and a hard crash writes where it happened into `logs\crash.log`.
- **Exam countdown on Home.** Home shows a countdown tile, in the course's color, for each exam of your active courses (days left, course, date and time; "Tomorrow" and "Today" at the end). A midterm shows from 2 weeks before its own day; the finals all show from 3 weeks before the first final. Settings > Home changes both (in days; 0 hides them). Home also counts the days until the last day of lectures. A finished or passed exam has no tile. It is on the native Home page and on the classic one.
- **Menu rail.** On some devices (a wider font or a larger display scale) the first letter of each menu label showed beside the icons while the menu was closed, and the outline of the current page was cut off at the edge. The closed menu now shows only the icons, the current page as a filled tile; the labels and the outline appear when the menu opens.
- **Not Graded in the Homework tab.** A homework that is handed in (marked done) and has no grade yet is listed under its own "Not Graded" heading, between Upcoming and Past Homework, so Upcoming only holds what is still to do. It moves to Past Homework once it has a grade. On the native course page and the classic one.
- **Quiz check when a guide is replaced.** Every time a study guide is replaced by a newer file, the app compares the quizzes of the old and the new page (conceptual questions, speed round, guided practice, closed-book round). A quiz that is the same keeps its scores, record and saved run. A quiz whose questions differ has its previous record erased (a copy is kept in the data folder, `quiz_erased`) and you are told which quizzes changed and how many questions each had before and now.

## 1.1.3 (2026-11-25)

- **A guided tour for every new course.** After you add a course, the app offers a short tour (also on the course page: **Set Up Tour**) that takes you to the syllabus (**Add Syllabus** reads the grading, the letter grades, the instructor and the outline, and the Overview is built from it), to **Update Files** (homework, exams and other files from the course's folder, with the type guessed from each name) and to **Prompt for AI** with the course already chosen (homework helpers, grade explanations and exam pages). It uses the same box, arrow and helper card as the Getting Started tour, and skipping it does not switch the tutorial off.
- **Library header:** the title and the Import button are in one row (at the right, as on the Courses page), with the view, the order and the sort box in the row below.

- **Three quizzes in the course Quiz tab.** A study guide's Quiz now has three parts and so does each chapter of the course Quiz tab: **Conceptual Questions**, a **Speed Round** (8 questions drawn from the guide's bank, 90-second countdown, answers marked at once, what is not answered when the time is up is missed) and **Guided Practice** (the steps of the guide's numerical practice problems, with the problem shown and the reason of the option you chose). Each is started, finished, saved for later (not the speed round) and retaken separately; the three scores count together in the chapter's total (the last attempt of each part), which the Overview's Understanding block uses. Every attempt is kept and View shows them with their part.
- **Study guides with different quizzes.** The Quiz tab offers whatever a guide has: any mix of conceptual questions, speed round and guided practice (the speed round bank may have other variable names; guided examples in the notes count as guided practice when there is no practice section), and a guide whose questions are open (essay) gets open questions with a model answer, scored by you. A quiz the app cannot read is left out instead of causing an error.
- **Closed-book round.** A guide's "Closed-Book Round · Write It From Memory" (the equations to write on paper, each with its answer behind a card) is now a fourth quiz of the chapter in the course Quiz tab, next to the conceptual questions, the speed round and the guided practice. You write each equation with the notes shut, open the model answer and press **I Had It** or **Not Yet**; the score counts in the chapter's total like the others.
- **Menu.** The courses under Courses are indented to the right of a thin grey line that runs down from the group's icon; the highlighted course's box does not touch the line.
- **Speed round time.** Settings > **Quizzes** sets the seconds for each question of a speed round (5 by default), so a round gets that many seconds for each of its questions and rounds differ in length (a round of 8 questions has 40 seconds). It replaces the time limit written in the guide; **Use the Guide's Own Time Limit** brings the guide's limit back.
- **Rest Now.** A **Rest Now** button in the menu (above Settings) starts an eye rest whenever you want one. It counts as your eye rest, so the 20-minute reminder starts again from that moment and the skipped rests in a row are forgotten.
- **Links on a course page:** Add Link sits below the links, at the left, so there is no empty band above them.
- **Home shows labs and projects:** the Upcoming list (now "Upcoming Work") also lists the Lab and Project tasks of your active courses, with a Lab or Project badge, a check button to mark them done, and an Undo in Completed.
- **Prompt for AI is up to date with the newest study guide rules:** course-type profiles (math, engineering, chemistry, biology, language, finance, programming, statistics, humanities), the theme toggle, Guided Mode steps, interactive tools (LaTeX in controls, no overlaps, continuous traces, figures, plots), readable prose, native script for language courses, the three-part Quiz (conceptual questions, a 90-second speed round, guided numerical practice) and the helper, grade, reflection and preparation page rules.

## 1.1.2 (2026-11-19)

- **Remove Files in bulk:** Library > Import > **Remove Files** lists the files (filter by course and type), with Select All / Deselect All, and removes the ticked ones after a question. Only the Library's stored copies go, never your original files; the database is copied to Backups first.
- **Add Files:** one window in the Library's Import menu for one file (with its details to check), several files at once, or a zip. Several files or a zip are listed on one confirmation page (type, title, lecture, course; Replace or Keep for files the Library has). It replaces Add a File and Import a Zip.
- **Quiz scores survive a new import.** A quiz record now carries the chapter (the note's lecture number) as well as the note, so when a note is deleted and imported again the record comes back to the new note of the same course and chapter. Nothing is deleted.
- **Done stays in step.** Ticking a homework or an exam done on the Home page now also marks its task in the Task List (it kept showing as overdue), and ticking a task in the Task List marks the homework or exam on the course page. They are matched by course and title.
- **Update From Folder finds newer versions of files you have.** A file with the name of one the Library already has but with different content is now listed as **Changed** (Replace by default), where it was hidden as "already in the Library".
- **Cleaner menus:** the items of the Import menu and of a task's ⋯ menu are left-aligned with their icons in one column, and Auto Build on a course's Outline looks like Edit Outline.
- **Tutorial:** the Import step mentions Replace or Keep and Remove Files, and the calendar step names Shovel.


## 1.1.1 (2026-11-16)

- **Color themes** (Settings > Appearance > Color Theme): four themes shown as cards of three equal color tiles, with the name under each: **Graphite** (the original look, unchanged), **Ocean**,
  **Forest** and **Plum**. A theme recolors the dark surfaces, the accent and the primary buttons, chosen pills, tabs and switches; in the light appearance only the accent changes.
- **Clear Auto-Plan** (Calendar): removes every study session that Auto-Plan made and that has not started, after a question; sessions you placed, moved or resized yourself, and sessions already begun,
  stay. A single tile can still be deleted with its bin.
- **Safety Copies Folder** (Settings > Backup): choose where the app keeps the copies it makes by itself (a snapshot each time it starts, and the copies made before a restore, an import, a merge or a
  delete), for example a folder in OneDrive. The usual place stays `Backups` in the data folder.
- **Guided tour:** the left and right arrow keys move between the steps (not while you are typing in a field), and the blue box follows what it points at on every frame, so it no longer lags when a
  window opens or the page scrolls.
- **Update From Folder and Import a Zip:** the folder is read once when the window opens, so the "Reading the folder..." line no longer pushes the table down while you tick files (new Read the Folder Again button); Select All, Deselect All and Changed Only tick many files at once.
- **Fixes after the release:** choosing a color theme (or Light, Dark, Device) is quick again (the Settings page no longer recalculates 600 time zones on every click, and one run instead of two); each theme card shows four color tiles (Graphite's fourth is orange); the off switch is visible in Light.
- **Shovel in Import From Calendar:** choose **Shovel** as the service and paste its share link (Calendar tab > share icon > .ics link). Shovel's classes and the study time it planned come in as events
  (not as a second copy of the task); a to-do or an all-day due date still becomes a task. The Type column of the review table can change any row.
- **Color theme cards:** a click anywhere on a card (the colors, not only the name) chooses the theme, and in Light each theme tints the page, cards and fields, so the change can be seen.
- **License:** Study Assistant is now released under the GNU Affero General Public License, version 3 (`LICENSE`), with the licenses of the software it uses in `THIRD-PARTY.md`; the Settings > About page says so.
- **Update From Folder and Import a Zip: keep or replace.** A file the Library already has gets an **If in Library** choice, **Replace** (the usual: the stored copy is replaced and the title, course and
  place stay) or **Keep** (the Library's copy is left as it is and the file is left out; an update does not offer it again). **Replace Existing** and **Keep Existing** set all of them at once.
- **Study guides in the reader:** the guide's own light/dark switch (top right, where the reader's tools are) is hidden, and the page follows the app's Light or Dark setting (Use Device Settings follows the device).
- **Highlights are kept in the page.** The highlights you make in a study guide are now saved inside the stored copy of that guide (not only in the browser), so they do not disappear when the browser data
  is cleared, on another computer after Export / Import, or when you replace the file with a newer one.
- **Fix:** the PDF page renderer of the exe failed with "No module named 'library'" when a file was opened in the scrolling view.
- **Smaller download:** the build leaves out libraries the app never uses (OpenCV, SciPy, ONNX Runtime, Matplotlib), about 40 MB less than the first 1.1.0 package.

## 1.1.0 (2026-11-15)

### Getting started and calendars

- **Getting Started tutorial.** A new student (no course yet) gets a welcome window, a **check chain** of seven steps at the top of Home (a green tick for each one done, the next in blue; the app counts
  them from your own data) and a **guided tour**. The tour takes you to the page, opens the window, dims everything except the thing to click or fill, points at it with a glowing box and an arrow, and
  explains it in a helper card in the corner that is farthest from it, with Back, Next and Close Tutorial (the **left and right arrow keys** do the same, except while you are typing in a field). It moves on by itself when you do what a step asks (a course saved, a term added ...). It covers
  adding a course, setting up the term, class times, adding files, making study guides with an AI assistant, importing tasks and Auto-Plan. **Close Tutorial** closes it at any time; a **Show the Tutorial**
  button stays at the right of the Home title (and in Settings > Help) so it can be started again whenever you like.
- **Import From Calendar** (Task List). Bring the assignments and events of **Canvas**, **Brightspace** and **Google Calendar** into the planner: paste the private calendar link of the service (it is
  read again to keep things up to date: **Sync Now**, and when the app opens, at most every 3 hours) or import an `.ics` file once. You check a table first (task or event, course found from the
  course number in the title, category); repeating events and time zones are handled; an item is never added twice, a changed one is updated, and one you deleted is not brought back. The link is
  only read, and kept only in the settings file of this computer.

### Study planner and Calendar

- **A study planner.** Set up a term (first day, last day of classes and exams, time zone, wake and bed time, the shortest study block) and the planner knows how much free study time you have. The
  **cushion** of a task is the free time left before its deadline after the work due by then; red means the work cannot fit, yellow is under 2 hours, green is more. Everything is stored in UTC and
  shown in the term's time zone (daylight-saving days included); the time zone list shows UTC offsets such as `America/New_York (UTC-05:00, EST)`.
- **Courses, activities, events.** Courses and activities (office hours, work, gym, me-time) have weekly times with weekdays, place and an optional last day; an activity can be non-busy and can run
  through breaks. Events have a start and an end, an all-day switch, a place, travel time before and after (counted as busy) and a busy switch; exams and other dated events open the same way.
- **Tasks.** A task has a title, a course (or none: a personal task that can also be planned in a break), a category (Homework, Exam, Quiz, Reading, Project, **Lab**, Other), a due moment, an estimate,
  optional start-ahead days, a state and the minutes logged. A new task takes the course's default estimate for its category (Default Estimates per course), or a built-in one.
- **Study sessions and Auto-Plan.** Auto-Plan fills the free time, earliest deadline first, with sessions of at least the shortest block; running it again replaces only the automatic sessions that have not
  started. Manual sessions stay. A placement that breaks a hard rule (outside the term, in a break, over another session) is refused; a soft one (over a class, outside the awake hours) asks "Place It
  Anyway?". Work that does not fit is reported, with an x to dismiss the warning, **Don't Show Again** and a switch in Settings > Study Planner.
- **Tracking.** A study timer starts on a task or a session (Stop and Log adds the minutes, and it survives closing the app); time can be logged by hand. Logged time counts as work done, a session
  shows planned against used, and the Add Task form suggests an estimate from your finished tasks of that category.
- **The Calendar page.** Day, Week (the usual view) and Month, with Prev, Today and Next (and a swipe on a touch screen). The grid shows classes (colored by course), activities, events with their
  travel time and the study sessions, with free time shaded and its length written on it (Show Free Time switches it off). The line next to the hours zooms the time scale (drag; double-click resets).
- **Drag and click on the schedule.** Drag a session, an event, a class or an activity to move it (the new time shows while you drag, and a cancelled change bounces back at once); drag its top or bottom
  edge to change the start or the end; drag over empty time to add a session or an event. A tile shows a map pin before its place and a trash bin. Click one for a compact dialog (title bar in the course
  color, date and times in one row, repeat and until, place, Free; Delete, Cancel, Save).
- **Repeating classes and activities.** After a drag, or from the dialog, the app asks what to change: this event, this and the following events on that weekday, this and all following events, or all
  events. Deleting asks the same; an event or a study session asks before it is deleted. A day can be changed or skipped without touching the other weeks.
- **The left panel.** Your courses and activities as blocks (a custom event block, too) to drag onto the schedule: a course or an activity adds a weekly time, the custom event block opens the new-event
  form. Blocks have a grip to drag them into a new order, a ⋯ menu (Details, Rename, Change Color, Hide, Delete), rename on double-click, and a Hidden section. Delete asks first; a course is deleted only
  after the database is copied to `Backups\Before Delete <time>`. The panel folds, and its border is dragged to change the width (double-click: usual width). Tasks are in the Task List.
- **Terms.** A term list above the calendar (and on the Task List) switches the active term; Manage Terms adds, changes and deletes terms, with the wake-up time, the start and end dates and the holidays
  and breaks of that term. The panels show the active term's courses first and the others in a folded section. Removing a holiday or a class time asks first.

### Task List

- **Every task in one table,** filtered by course (the same blocks as the Calendar panel), grouped by course, category or due week, searched, and sorted by clicking any column head (up, down, or both
  arrows when not sorted by it). A picked course shows its tasks under its name in its color, with its Completed tasks below. Edit all fields, mark done, time, log or delete.
- **Import From Syllabus.** One button reads each course of the term: the homework and exams already on its course page, and the dated work and class times of its syllabus file. New tasks are added at
  once (a graded homework or a past exam as finished, exams also on the Calendar) and never twice. One course can be checked row by row first. It can also write the homework and exams on the course pages
  (on by default).

### Courses

- **Course page.** The Overview is a fixed order of foldable sections: a row of numbers, Coming Up (homework, exams, tasks), Grades, Syllabus and How Well You Know the Material. Add Syllabus reads a
  syllabus pdf (grading, letter grades, instructor, outline); Edit Syllabus changes any of it. Resources starts with Links and every section folds. Edit Outline is written lecture by lecture or chapter
  by chapter in a table, as free text, or pasted.
- **Courses tree.** Courses > All > Tree is a tree that grows upward from **All Disciplines** at the bottom: branches for domains, fields and topics (similar fields on the same branch) and a bubble for each
  course, with its photo as the background. Click a bubble to fold or unfold its branches, click a course to open it, **drag any bubble** to move it (it lifts while held, settles when dropped, its branches
  and courses follow, bubbles and lines never overlap: what a held bubble comes near is pushed away, it slides along lines instead of crossing them, and every bubble stays inside the map's rectangle; a line runs from the border of a bubble to the border of its parent), zoom with + / - or the wheel, drag the map to move it, Fit, **Reset View** (the view and every bubble back where it was) and Collapse All. Self-study courses sit on the branch of their
  own field with a dashed outline. A field with only one topic has no extra "General" bubble, and a course's whole title is shown.
- **Merge Courses.** Make two or more courses one (MA 266 / MA 303): choose the course that stays and a tag for each part. Files, homework and exams get the tag, everything of the other courses moves
  over, they are deleted, and a copy of the database and settings is kept in `Backups\Before Merge`. A merged course's number is written out.

### Library

- **Sort and views.** Sort by Type (a tile for each type, the usual view), Course (a tile for each course, like the Courses page), Date Added (a chain of bullets by day, month or year, newest or oldest
  first; every group folds) or Title. Files show as Cards, Tiles or a Details table. Long lists are drawn 120 files at a time.
- **Import menu.** Add a File, Import a Zip (every pdf and html file of a zip, folders included, on a confirmation page where the type, title, lecture and course of each can be changed and files unchecked)
  and Update From Folder (also on every course page as Update Files): new and changed files are listed for confirmation, files already in the Library (same content) are recognized, homework and exam
  documents come first. Your folders are only read, never changed.
- **Imported files are named the Library's way:** HW 5, HW 5 Solution, Midterm 1 Practice, a note's topic with its number in the lecture field, Syllabus. The Type box of Add File and Edit File shows
  the general types first; Homework and Exam show their own types (helper, solution, graded paper, grade explanation, preparation ...) only when chosen.
- **Prompt for AI (Library > Import).** Pick a course, a kind of page (a study guide, a homework helper, a homework or exam grade explanation, an exam reflection or an exam preparation page) and
  your AI assistant (**Claude, ChatGPT or Gemini**), and the app writes a prompt to paste into your own chat with it. It carries the page's contents and style rules, the file name the page
  must have, and the exact format the app reads (section ids, problem cards, grader-comment badges, quiz questions, link texts), and can list your notes from the Library so the assistant links to
  them. Only the way the finished page is handed over differs between the assistants (an artifact for Claude; a downloadable `.html` file or one code block for ChatGPT; Canvas or one code
  block for Gemini). Download the HTML it makes and import it as usual. The Library also recognizes `... Midterm 1 Reflection.html` and `... Final Exam Preparation.html` as those page types,
  and the app reads a link of the form `.../artifact/<id>` at any address (notes pages that are not on the web are linked as `https://study-assistant.local/artifact/notes-<lecture number>#<section id>`).
  The prompt texts are in `study/prompts/` and can be edited.
- **Grade reports are read by the app.** When a graded homework or exam (a Gradescope graded copy, whose first pages are the grade report) is opened and has no grade data yet, the app reads the
  problems, scores, grader comments and where each comment sits on the paper, so a grade explanation can mark the paper. Nothing has to be run by hand.
- **Tidy Up.** Finds files that are in the Library twice and lets you remove the extra ones (the book that stays takes over their courses), and suggests titles in the Library's own form. Both ask
  first, and the database is copied to Backups.

### Windows, macOS and the GitHub pages

- **Study Assistant for macOS.** A `.dmg` for Apple silicon and one for Intel Macs: open it, drag the app into Applications and approve it once (right-click > Open). The files live in
  `~/Library/Application Support/Study Assistant`; an export from Windows imports on a Mac and the other way round. Screenshots (F2), the folder and file pickers use the macOS tools. The Mac app is built
  and checked by GitHub (`.github/workflows/build-macos.yml`, `tools/build_mac.py`).
- **A new setup wizard (Windows),** drawn at the screen's real resolution with a picture panel and Back / Next / Cancel: welcome, existing version, shortcuts, ready, progress with percentage, finish
  (with links to the project page, Help and the issue page). Larger check boxes.
- **The installer finds an installed version** and offers Update (the old program is removed only after the new one is in place), Uninstall the older version first, or Keep both (own folder, shortcut and
  Settings > Apps entry, with a warning that both share one data folder and one address). A newer installed version is warned about, and a folder not made by the installer is only renamed. Your files
  are never replaced. A Desktop shortcut and a Start menu entry are options; the uninstaller removes both.
- **Fewer antivirus false alarms.** The installer says up front that an antivirus or SmartScreen may warn; the exes carry version information and are not compressed with UPX; every release publishes
  its SHA-256 checksum.
- **The GitHub page has tabs** (Overview, Install, Your Files, Shortcuts, Help, Changelog), each its own page in `docs/`; the README has a gallery of the current screens (with made-up courses and files).

### Settings, speed and small things

- **The code is grouped in folders** (`core`, `library`, `study`, `datafiles`, `desktop`, `planner`, `views`, and `tools` for the build scripts and the installer) instead of one long list of files.
- **Streamlit is limited to 1.50 up to 1.66** in `requirements.txt` (what the app was tested with); the exe carries its own copy.
- **Fixes found while checking this release:** the hover note of the Import button no longer stays on top of the window the Import menu opens, the tree's buttons no longer wrap to two lines on a narrow window, a cancelled repeating-event change bounces back, the Import menu closes behind the
  window it opens, and the Remove buttons in Edit Schedule are right-aligned.
- **Help and Report an Issue in Settings.** Help answers the common questions; Report an Issue opens a ready-made GitHub issue in the browser (optional steps, technical details, a log excerpt with your
  name and folders replaced, screenshots you pick or the newest F2 ones). The app sends nothing by itself and keeps no e-mail address.
- **Safety Copies Folder** (Settings > Backup): choose where the app keeps the copies it makes by itself (a snapshot each time it starts, and the copies made before a restore, an import, a merge or a
  delete), for example a folder in OneDrive. The usual place stays `Backups` in the data folder.
- **Settings has a bar to jump to a section** (Appearance, Eye Rest, Study Planner, Backup, Keyboard Shortcuts, Help, Report an Issue, Danger Zone, About), styled like the tabs of a course page.
- **3D views in guides work without the internet.** three.js (r128, which the guides use) is kept with the app (`study/vendor`) and put into a guide's page instead of being fetched, so the 3D
  tools show on a device whose network blocks the CDN. The window also lets WebView2 fall back to software drawing when a graphics driver is on its block list, which is what turns WebGL off.
  (The math in guides still comes from the MathJax CDN.)
- **Speed on slower devices.** Settings > Speed and Effects: Light turns off animations, shadows and blur; Automatic does it by itself when the screen draws slowly and remembers it.
- **Buttons at the top of every page look alike** (outlined, one size, icon and text centered), and the Remove buttons in Edit Schedule and Manage Terms use normal text.
- **The old quiz files are gone.** The Quiz tab asks the questions that are in the notes themselves (the `Q` array of a study guide, or a note's Self-check); the `quizzes` folder of question
  files that had to be written outside the app is no longer read.
- **Back and Forward** return to the same place inside a page (the Task List, a Library tile and its sort), in the order the places were visited.
- **The loading screen** shows the app icon with a bar from 0 to 100% and waits at least 1 second.

## 1.0.1 (2026-11-15)

- **Streamlit's own top-right icons are hidden.** The Deploy button, the three-dot menu and the "Running..." text no longer show in the app window or in a browser
  (`toolbarMode = "minimal"` and a style rule); the app has its own Settings page instead.
- **Fewer lost connections.** The app window now keeps its session for a day after a lost connection (sleep, a locked screen, a busy computer) instead of Streamlit's
  2 minutes, so it comes back to the same page. If the hidden server stops by itself, the window starts it again and reloads the page instead of staying on
  "Connection error". The installed app writes the server's messages to `logs\server.log` in the data folder (kept under 2 MB; not part of an export).
- **Progress bar for Export and Import.** Exporting and importing a zip show a progress bar with the percentage and the file being packed or written (it did not show
  before, because the page reloaded the code that held the progress). The import now writes every file of the zip, so existing files are replaced by the zip's
  versions (files that differ are first copied to `Backups\Before Import ...`); a file that has the same size but other content is now noticed too.
- **Screenshot with F2.** F2 saves a picture of the app window (the desktop window, or the browser it runs in) as a PNG in the new `screenshots` folder of the data folder
  (`%APPDATA%\Study Assistant\screenshots`), named with the date and time; a message shows where it went. It also works while a note has focus.
- **Full screen with F11.** F11 turns the desktop window's full screen on and off (also while a note has focus). In a browser, F11 stays the browser's own.
- **F5 refreshes the page.** F5 draws the page again with fresh data and you stay where you are (also inside a note); Ctrl + F5 loads the whole page again.
- **Hide the menu bar.** Press **m** (not while typing in a box) to hide the menu bar so the page uses the whole window; pointing at the left edge shows it above the
  page, and pressing the key again brings it back. Settings has a Hide the Menu Bar switch and a key box to change the key; the choice is remembered.
- **Instructor's notes on a homework.** A homework can carry the notes the instructor gave (what to hand in, hints); they are shown under its row on the course's
  Homework tab.
- **Menu keys.** While the menu bar is shown (or peeking at the left edge), a letter opens a page: **h** Home, **a** Calendar, **l** Library, **n** Note Reader,
  **c** Courses, **s** Settings. The keys do not work while typing in a box, with Ctrl, Alt or Shift, or in drawing mode.
- **Preparation link on past exams.** The Exams tab of a course now shows the Preparation page next to Solution, Reflection and Graded for exams that are over too
  (it was only shown for upcoming exams).
- **Equation sheets for past exams.** The Equation Sheets section of a course's Exams tab lists every exam, so a sheet can be built (or rebuilt) for a midterm that
  is over, not only for the exams still to come.
- **Two ways to check a course quiz.** The Quiz tab has a Checking Mode choice. *Check After Finishing* works as before (nothing is marked until Finish And Score).
  *Check After Each Answer* marks an answer as soon as it is pressed: the right option turns green, a wrong choice red, the explanation is shown, and the answer
  cannot be changed. Check Notes and Hint are not available for an answered question in that mode. The score and the record of attempts are the same.
- **Finished quizzes can be viewed again, and the history is kept.** Each finished chapter quiz has a View button in the Quiz tab that opens any of its attempts: the score,
  every question with the answer you gave, the right answer and the explanation (kept with the attempt, so it still shows if the notes change later). A retake adds a new
  attempt and never removes the earlier ones. The history is deleted only by Clear Attempt History (for one quiz, or for the whole course), after a confirmation.
- **Quiz options are shuffled.** About 8 in 10 written questions had the right answer as the second option, so the options of every question are now put in a new
  random order for each attempt (and for the questions the Note Reader adds to a note, once per session). The right answer is spread evenly over A to D. Questions whose
  options refer to each other ("All of the above", "Both A and B", "option C") or are a row of numbers keep their order, and an "It depends" option stays last.
- **Save a quiz for later.** A quiz that is running has a Save For Later button. It keeps the quiz as it is (the questions and options in their order, the answers given, the
  notes and hints used, the checking mode) in the new `quiz_progress` folder of the data folder and returns to the quiz list, where the chapter shows Resume and Discard Saved
  Quiz. Resuming carries on exactly where you stopped (an exported zip and the backups carry the saved quizzes too). Finishing a resumed quiz removes its saved copy; Start and
  Retake never delete a saved quiz, and finished attempts are never touched.
- **Courses that were merged keep their parts apart.** When two courses are merged into one (for example MA 266 and MA 303 as Differential Equations), each file and homework
  title carries its part in brackets (`HW 10 (MA 266)`, `Exam 1 Graded (MA 303)`). The Homework and Exams tabs and the Library pair a problem file, its solution and its graded paper
  by number *and* part, so the two HW 10 files are never mixed up, and the number inside the bracket is never read as a homework number.
- **A merged course shows one part at a time.** A course made of several courses (MA 266 / 303 Differential Equations, MA 161 / 162 / 261 Calculus) has a *Part of This Course* switch
  above its tabs (each part, or All Parts). Overview (grades and the part's own syllabus and grade weights), Homework, Exams, Outline (each part has its own, built from its own
  syllabus or lectures), Resources and Quiz all show only the chosen part; files without a part (the shared textbook) show in every part. The part's syllabus data is kept as
  `syllabus\<course id>_<part>.json`, and outline rows have a part.

## 1.0.0 (2026-11-10)

First release.

- **Clean installs start empty.** No built-in courses or subjects are created, and the Home page shows the term countdown only after the term dates are saved in
  the Calendar (Edit Schedule).
- **Installer and uninstaller.** The installer adds Study Assistant to Settings > Apps (per user, no administrator). The uninstaller keeps your files by default;
  a choice in its window removes everything, including your files (it asks again first). It never follows a link or junction.
- **Backup, Export My Files and Import.** Settings > Backup keeps a library backup and snapshots, exports a zip of just your files (to keep, or to take to another
  device) and imports such a zip on a device that has the app. Nothing is deleted on import: a file that differs is copied to `Backups\Before Import ...` first.
  The app does not build or package the program; releases are built separately.
- **Course outlines build themselves, and stay editable.** A course with no outline gets one from the topic list in its syllabus or Lec 0 slides
  ("Course Outline", "Course Topics" ...), otherwise from its lecture titles (or, when the lecture files only have names such as "Week 3 Lecture", its
  chapter notes). An automatic outline follows the Library (a new lecture adds a point) until it is edited. **Courses > Outline > Edit Outline** edits the
  outline as plain text (one point per line, indent for each level, markers numbered for you, `[9 Hours]` and links kept), with Use Syllabus Topics and
  Use Lecture Titles to start from; saving makes it your own and it is never replaced automatically. **Auto Build** on the Outline tab builds it again
  at any time (it asks first when the outline is your own, and then the outline follows the Library again). Every outline that is replaced
  is first copied to the `outlines` folder of the data folder.
- **PDF reader zoom and pan in every view mode.** A zoomed page keeps its width and can be scrolled to every edge. Drag the page with the mouse to move it
  (the middle button also pans in drawing mode), Ctrl + wheel or a trackpad pinch zooms (a 400% step was added), and a zoom step keeps the point in the middle of
  the view where it was.
- **Equation and source-line clicks in the Note Reader.** Equations and the lecture and textbook chips of a source line open the matching page of the slides,
  lecture notes or textbook. A source line that names several slide sets (`Lec 6-2, Independent Energy Modes 1–5; Translational Properties 1–11`) opens the set that
  matches the equation's section.
- **Chapter links to a newly imported note.** Add File reads `Chapter 3`, `Ch 3` or `Ch. 3` in the file name or title as the Lecture number, so links such as
  `Lec 3 §2.1` or `Ch3` find the note.
- **Browse buttons** for the backup folder, the folders with your original files and the export folder.
- **Old note builder removed.** Notes are built outside the app and imported into the Library.
- **Disk-space check** before an export is made.
