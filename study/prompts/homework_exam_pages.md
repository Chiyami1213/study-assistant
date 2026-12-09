## Your Job

Build four kinds of single-file HTML pages for this course, in exactly the format and style described below, and publish each as an artifact (the Artifact tool, HTML, private):

1. **Homework Helper** (`<COURSE> Homework n Helper`): a guide to use before the due date.
2. **Homework Grade Explanation** (`<COURSE> Homework n Grades`): after grading.
3. **Exam Grade Explanation** (`<COURSE> Midterm n Grades` or `<COURSE> Final Exam Grades`): after grading, grade explanation only, **no helper page for exams**.
4. **Exam Reflection** (`<COURSE> Midterm n Reflection`) and **Exam Preparation** (`<COURSE> Midterm n Preparation`, `<COURSE> Final Exam Preparation`).

Do only the page types I ask for in each message. Follow `study_guide_rules.md` for everything it covers (LaTeX, boxed equations, units, headings, layout checks); the rules below add to it and never replace it.

## Course Type

Pages are tailored to the course's type (math or physics, engineering, chemistry, biology, language, finance, programming, statistics, humanities, textbook-only). Pick the type(s) from the sources, tell me which you chose, and follow the profile table in the rules file (How to Use These Rules: Base Plus Course-Type Profile). A homework or exam page keeps the same base and drops what the course does not use (for example no equation boxes in a humanities course).

## File Naming (Every Course, Every Page)

All homework and exam pages of every course use one convention: `<COURSECODE> <Type> <N> <Page>.html`, with the course code written without a space between name and number (`PHYS101`, `ME201`), all files in one flat folder per course, and **no A/B or other suffixes**. The artifact title is the file name without `.html`.

| Page | File name |
|---|---|
| Homework helper | `<COURSECODE> Homework N Helper.html` |
| Homework grade explanation | `<COURSECODE> Homework N Grades.html` |
| Midterm grade explanation | `<COURSECODE> Midterm N Grades.html` |
| Midterm reflection | `<COURSECODE> Midterm N Reflection.html` |
| Midterm preparation | `<COURSECODE> Midterm N Preparation.html` |
| Midterm practice helper | `<COURSECODE> Midterm N Practice Helper.html` |
| Midterm practice solutions | `<COURSECODE> Midterm N Practice Solutions.html` |

The final exam works the same way with `Final Exam` in place of `Midterm N`: `<COURSECODE> Final Exam Grades.html`, `Final Exam Reflection.html`, `Final Exam Preparation.html`, `Final Exam Practice Helper.html`, `Final Exam Practice Solutions.html`. Use these names in every cross-link, zip and reply.

## Workflow: Sources In, Pages Out

Same process as the rules file (Workflow: Sources In, One Zip Out): ask for all sources, plan, build **one pilot page** of the first type requested and wait for my confirmation of the style, build the rest, then proofread, cross-check content against the sources, recompute every number with a script and run the layout checks, and deliver **one zip** of all pages. Use the most suitable model and effort for each phase where you can choose.

## Inputs: Ask for the Sources First

Before building anything, ask me to provide all relevant sources, and wait for them:

- homework or exam PDFs, graded scans (often scans without a text layer: render pages to images and read them), and the posted solution if one exists
- lecture slides, textbook PDFs, my lecture notes, and web resources the course uses
- screenshots from my course software (scores, class mean, standard deviation, top score, most common issues)
- my existing study guides for the course {{NOTES_WORD}}, if any, so you can link to the matching sections
- the syllabus or exam schedule (dates, coverage, format)

If a needed input is missing, say what is missing and continue with what you have. Never invent grader comments or class statistics.

## Earlier Pages

If earlier homework or exam pages of this course exist, read them first and match their structure and look. If there are none, use the specification below.

## Visual System (Use for Every Page)

- **Fonts** (Google Fonts): Spectral (headings, 500/600/700 and italic), IBM Plex Sans (body), IBM Plex Mono (labels, numbers). Math: MathJax 3.2.2 `tex-svg` from cdnjs, inline `\( \)`, display `\[ \]`.
- **Tokens** on `:root`, with dark mode under `@media (prefers-color-scheme: dark)` guarded by `:root:not([data-theme="light"])` and again under `:root[data-theme="dark"]`:
  - light: `--bg #F3F5F8`, `--surface #FFFFFF`, `--ink #132033`, `--muted #5B6779`, `--rule #D6DCE5`, `--bench #E9EEF5`, `--halpha #C2302A` (red), `--hbeta #1D6CB0` (blue), `--hgamma #6A3FB5` (purple), `--ok #2C7A4B`, `--warn #A86A12`, `--bad #C2302A`, `--bulb #B98207`
  - dark: `--bg #0D131C`, `--surface #141C28`, `--ink #E3E8EF`, `--muted #94A1B4`, `--rule #283445`, `--bench #111925`, `--halpha #FF6A5C`, `--hbeta #5CB0F4`, `--hgamma #A98BF0`, `--ok #5BC48A`, `--warn #E3A84A`, `--bad #FF6A5C`, `--bulb #F2C14E`
- **Layout**: two-column shell (left sticky table of contents 250 px, content right), max width 1220 px; 16 px side gutters with `max(16px, env(safe-area-inset-*))`; a `<meta name="claude:viewport-fit-sides" content="cover">`. Under 960 px the table of contents becomes a slide-in menu opened by a fixed "☰ Contents" button with a scrim.
- **Table of contents**: scroll-spy highlights the current section; a "Related" block at the bottom links sibling pages.
- **Compact**: body 14.5 px, line height 1.45, card padding 10 px 14 px, tight tables (12.5 px). Designed for a phone-width study app.
- **Folding**: all detail is in `<details>` closed by default; a `beforeprint` script opens them all; clicking a table-of-contents link to a folded `details` opens it.
- **Equations**: `.eqb` boxes with four edge styles: black 1.5 px for regular equations; yellow 2.5 px (lemon, light `#EFD200`, dark `#FFF159`, with a faint glow) for final results and governing equations to know for the exam; green (mint, light `#2FA77A`, dark `#5BD6A8`) for a definition, written with \(\triangleq\) (the left side is being named, nothing is derived); red (`--halpha`) for a definition that is also a key equation. A box never mixes a definition with non-definition equations (split into numbered 6.4 and 6.4b). The legend lists each edge style as one bullet line with its explanation in parentheses on the same line, and every legend, tooltip or caption names the colors correctly. These colors are confirmed.
- **Closed integrals use `\oint`**, never `\oiint`: MathJax does not render it.
- **Only wide display equations may scroll horizontally, never inline math** (no overflow rule on inline math containers).
- **No `<`, `>` or `&` in math strings**: inside any math in script text (hints, readouts, notes, JSON), write `\lt` and `\gt`, never `&lt;`, `&gt;`, `&amp;` or a bare `<`/`>`, which print "Misplaced &" or vanish. Render every interactive element with real MathJax before delivery and fail on any math error.
- **No stray backslash before an apostrophe** in any text (hints, tutorial steps, JSON or JS strings): write the apostrophe plainly ("Sutherland's") and search the rendered page for a backslash before an apostrophe before delivery.
- **Braces on every subscript and superscript** (`C_{n}H_{m}`, `x_{i}^{2}`, never `C_nH_m`), and check every formula with real MathJax 3, not KaTeX alone: bare chained subscripts give a "Double subscripts" error in MathJax.
- **Red text in math is a failure**: scripts that rewrite or join TeX keep a space or braces between a control word and a following letter (never `\cdotd` or `\pir`); list every control word in all math, including script strings, JSON and folds, and fail on unknown macros; in the real-MathJax check open every fold and fail on red output (`mjx-merror`, `[data-mjx-error]`, `fill="red"`, `mathcolor="red"`) as well as error nodes (see the rules file, Math).
- **Wide math never makes the page scroll sideways**: display math gets `mjx-container[display="true"]{overflow-x:auto;overflow-y:hidden;max-width:100%}`, and a script (after typesetting, on fold toggle and resize) turns inline math wider than its block into its own sideways-scrolling block, set with `'important'` so an `overflow:visible!important` rule cannot win; tables, svg, mind maps and `data-tip` are skipped. No sideways scroll at 390 px with all folds open (see the rules file, Math).
- **Units** in parentheses with a center dot, dimensions in square brackets, every vector with `\vec`, no `/` for division (see the rules file).
- **US English spelling** on every page (color, gray, center, labeled, behavior, memorizing, organization, meter), never the British forms; proper names and quoted titles keep theirs. Scan visible text for British forms before delivery (see the rules file, Text Style).
- **LaTeX on canvases and one sign convention**: canvas labels use LaTeX through the canvas-TeX patch, never pseudo-text like `T_o` or `Q₂`; each course keeps one sign convention for work and heat on every page, and a source using the opposite sign gets an Errata or Convention row (see the rules file).
- **Case-sensitive tokens keep their case**: the capitalization rules (uppercase labels, Title Case) never change element symbols (Li, Na, Ar) or units (eV, mN, s, kW); wrap them in `<span class="nc">` with `.nc{text-transform:none}` after the main styles.
- **Title** of each page is the file name (for example `PHYS101 Midterm 1 Grades`); headings in APA title case; fix any formatting problem on every page of that type.
- Browser storage (`localStorage`) only for per-viewer ticks and the theme choice, always inside `try/catch`.
- **Light and dark modes** both ship and follow the system theme; light is the base theme and is checked as carefully as dark. Nothing is hard-coded to one theme (no fixed white or black in text, plots, canvases, figures or MathJax output).
- **Theme toggle**: a fixed Light/Dark button in the top-right corner that starts on the system theme, sets `data-theme` on the root and saves the choice in `localStorage`. On phones it sits across from the Contents button so they never overlap; hidden when printing; never covers the header text.
- **Readable prose**: no wall of paragraphs. A paragraph of more than about 80 words, or two long paragraphs in a row (what you wrote, why points were lost, notes, takeaways), becomes bullets with a bold lead term, a small collapsible mind map for categories, or a tabbed or stepper summary with Show all; every fact, number and key term is kept and every panel shows when printed (see the rules file, Text Style).
- **Concise prose and keyword underlines** (all homework, exam prep, grades and reflection pages, especially Preparation pages): a paragraph, note box or table cell rarely passes about 35 words. Lead with the point, cut restated context and hedges, and split lists into bullets. Underline the important content with `<u class="kw">` (`u.kw{text-decoration:underline;text-decoration-thickness:1.5px;text-underline-offset:3px}`, the study guides' keyword underline style): key rules, numbers to remember, the trap in each item and the verdict of a check. Use 1 to 3 underlines per block, phrases of 1 to 6 words, never whole sentences, never across math, and not in problem statements or numbered solution steps.
- **Interactive models for engineering and STEM**: use 3D interactive or animated models, and as many interactive plots and labs as help visualize the content (a problem's geometry in 3D, a parameter sweep in a Correct solution or Preparation page), wherever they aid understanding. See the rules file, Interactive Models, Plots and Labs for Engineering and STEM.
- **Language courses**: show native script (for example kanji and kana) next to the romanization for every example, term and sentence in the target language; bare particles, affixes and English stay romanization-only. See the rules file, Language Courses: Native Script.
- **Figures** (problem diagrams, free-body diagrams, system sketches) are detailed, accurate original drawings with leader-line labels, never box-and-arrow placeholders; a 3D figure can be rotated (drag, arrow buttons, Front/Side/Top presets, Reset) and a drag never triggers a click. See the rules file, Figures.
- **Labs and diagrams use only the quantities the lecture slides give** (variables, sliders, readouts, plotted quantities), extending the lecture-focused rule.
- **Lecture-focused content**: page content is lecture-focused; extra material appears only when it is really necessary to help the reader understand the lecture content, and is presented as supplemental (a marked "Beyond the lecture" fold or gray callout), never as part of the main flow. When extra content is pruned, update the practice, self-test and mock-exam items so they test only lecture content.
- **Lecture-focused examples**: constructed examples, mock-exam problems and patterns practise what the lecture covers; textbook-only results go in a marked "Beyond the lecture" fold, not in the main content (see the rules file, Numerical Examples).
- **Assumptions List**: where a page lists assumptions, the most frequently used ones are set in a white box (see the rules file, Assumptions List).
- **Plots and charts**: every curve has its own distinct color, different from every other series and from any line already in the figure; the legend shows line samples matching each curve's dash style and wraps on phones; the legend is concise (one line of colored samples with short labels) and placed at the best spot inside the plot so it is visible and overlaps no curve or data; bars and fills never turn black or too dark in dark mode. Check diagrams for overlaps at extreme slider values, and write quantities such as \(v_e\) as real subscripts, never with underscores.
- **Beyond the sources**: content you add beyond the posted solution or slides goes in a gray callout labeled "beyond the slides"; a typo or error in a source is recorded in the notes section, never silently fixed.
- **Lab layout**: one canvas plus a readout goes side by side (animation left, readout right; stacks below about 760 px), the readout stays `display:block` with one quantity per line (no flex or grid around inline MathJax), canvas legends stack in a corner, and process-path plots carry W and Q arrows on each leg (see the rules file, Lab Layout).
- **Link icons**: size them with `a.res>svg`, never `a.res svg`, or MathJax SVGs inside link text get forced to icon size.
- **Lab tutorials**: a lab on any page uses a short "Tutorial" button with popup steps ending in Takeaways instead of a long description paragraph (see the rules file, Lab Tutorial); the step highlight never crosses the lab border (inset outline via `tour-in` when the target is within 8 px of a lab edge, checked at 1100 and 390 px). Canvas warnings beside an arrow label go on their own left-aligned lines and stay inside any drawn box at 390 px.
- **Lab helper ?**: short explanations of a figure or readout open from a small circled ? on the lab, not paragraphs, and the ? never overlaps drawn content: it sits in its own strip below the figure, checked at 1200, 700 and 390 px. All helper text (hover boxes, ? popups, tooltips) is lowercase except proper nouns and other words English always capitalizes (names, titles, places, days, months, holidays, languages, organizations, nationalities), acronyms, symbols and units (see the rules file, Text Style).
- **ResizeObserver**: every ResizeObserver callback defers its work to `requestAnimationFrame` (cancelling any pending frame first) and never resizes synchronously, to avoid the uncaught "ResizeObserver loop completed with undelivered notifications" error; checks listen for window `error` events containing "ResizeObserver".
- **Lab layout**: plots stacked in the left column and the animation on the right at equal height; control buttons in one full-width row; unit names written out are capitalized (see the rules file, Lab Layout and Content Conventions).
- **Canvas labels** never overlap each other or spill past the canvas edge at 1200, 700 and 390 px (short separate readout lines, shrink-to-fit captions; checked by hooking `fillText` in Playwright). A drop-in `fillText` guard right after `<head>` can shrink, wrap and de-overlap labels automatically; it can't see text over shapes, and busy apparatus drawings get a min-width inside `.cvwide{overflow-x:auto}` on phones.
- **Interactive elements** (hint buttons, check boxes, sliders, readouts) follow the rules file, Interactive Tools: all math in LaTeX, no `/` for division, consistent control spacing, no overlapping labels.

## Page Specifications

### 1. Homework Helper

Purpose: help me solve the homework myself, part by part, with short steps (I am time-pressed before the due date).

1. Header: course, homework number, a lede with what the homework covers.
2. **Before You Start: Lessons From Graded Work**: a **compact checklist**: one tick-box row per lesson, with its source tag (for example `HW1 P4a`) and no tiles or cards, because tiles take too much space. The lessons are the points lost on my earlier homework and exams (grader comments). Ticks are saved in the browser. **Include only the lessons that apply to this homework’s problems**; drop any the problems cannot trigger and reword examples to the current problems. The lede says only applicable lessons are shown and names the ones that matter most, without numbering them. The first homework of a course has no such section.
3. One card per problem: page number pill, "Concept check · getting started", the task restated briefly in a shaded box, then:
   - a resource list: notes section links (book icon), a worked example in my notes that uses the same approach (calculator icon), key boxed equations in my notes (Σ icon)
   - one block per part with a lightbulb button that reveals **hints one step at a time** ("Next hint (2 of 4)"), never the full answer
   - a "done" checkbox per part saved in the browser
4. Hints give the method and the check, not the numeric answer.
   - **The task text uses exactly the assignment's symbols**, subscripts and superscripts. Text extraction from a PDF can drop Greek letters (symbol fonts) and leave blanks or odd characters; when that happens, render the page as an image and read the symbols from it, never substitute your own letters. Check: every symbol in a Task line appears in the source problem.
5. **No AI-policy box** in helpers: my reader app already shows it. Keep every helper of a course in the same format.

### 2. Homework Grade Explanation

1. Header: eyebrow `<COURSE> · Homework n · Grade Explanation`, title `Homework n: <topic>` with the topic in italics (red), the total score, one line on where the points went, a one-line instruction ("Tap a block to expand …"), and a **scoreboard** of tiles (one per problem: title clamped to three lines, score, bar; amber when partial, red when low, green when full).
2. **One card per problem**, in this order, with these folds closed:
   - header with problem title and a **score pill** (`full` green, `part` amber, `low` red)
   - fold **Score by part** (summary shows count and flagged lines): rows with ✓ (full), ◐ (partial), ✗ (none), points as `earned / maximum`, and a one-line reason
   - open, not folded: **Grader Comments**, one card per comment, numbered badge, "Grader · part (x), page n", the grader's words quoted exactly
   - fold **What you wrote** (purple edge): a neutral summary of my work
   - fold **Why points were lost** (red edge): the cause, stated plainly
   - fold **Correct solution** (blue edge): boxed equations, yellow edge for final results; numbers computed, not recalled
   - fold **Notes links** (blue edge): links to the matching sections in my chapter notes
   - **Takeaway** (green edge), 1–2 sentences, always visible
3. Endings: **Patterns to Carry Forward** (folded, a grid of short cards) and **Notes on the Posted Solution** (folded table of errors or ambiguities in the posted solution, each with the check that found it).
4. Footer: sources used.

### 3. Exam Grade Explanation

Same as the homework grade explanation, with these differences:

1. No posted solution usually exists: **work out the full solution yourself**, check every number by computing it (script or calculator), and say in the footer that the solutions are your own.
2. Per-part maxima come from the graded paper or my course software; when two sources disagree, my course software wins.
3. If the exam statement is inconsistent (for example a second-law violation, a table row beyond the range, a table value that does not integrate correctly), do not hide it: list it in **Notes on the Exam Statement**, state what answer you used, and say that it does not change the grade.
4. Do **not** put patterns on this page; they go on the Reflection page. Link to the Reflection and Preparation pages in the table of contents.

### 4. Exam Reflection

Sections: Overview, At a Glance, By Part, Where the Points Went (by cause), The Pattern, Predicted vs Actual, Carried to the Next Exam.

1. **At a Glance** table: exam date and rules (open book, calculator), score and class statistics, where I stand, each problem's score, homework versus exam.
2. **By Part** table: part, score, class mean (percent), score minus mean (green or red), standard deviation, top score (number of students), what happened and the class's common issues; above it a bar chart of score minus mean per part (diverging bars, green right, red left).
3. **Where the points went, by cause**: a table that regroups lost points by cause (misread term, unfinished numbers, missing link, reasoning), with parts, points and share. Add a green note on what worked.
4. **The Pattern**: five bullets, each tied to a part and, where it applies, to a repeat of an earlier homework comment.
5. **Predicted vs Actual**: compare the actual exam problems with the predicted problems from the exam’s Preparation page, one row per predicted type (evidence, the actual problem, Hit, Partial or Miss, exam points). List what the prediction missed (the angle on a known topic, reasoning versus computing, overweighted topics) and say whether points were lost to surprise or to execution. Also compare the Preparation page’s **mock exam** with the real exam, problem by problem and part by part (match: strong, partial, none; point weights per part; what the mock covered and missed). A mock should match the real point weights per part, not only the topics; fix the mock when the comparison shows a gap. If the Preparation page was written after the exam, say its predictions and mock are not an independent test. If no prediction was written before the exam, do a **backtest** from only what existed before the exam (earlier homework and lectures), label it a backtest, and never use the exam as evidence for the ranking. End with the next exam’s predictions in a table with empty “Actual problem” and “Result” columns to score later.
6. **Carried to the Next Exam**: a short pointer only. The Reflection is a record of one exam. Put everything useful for the next exam into that exam's Preparation page instead: the fixes (table of habit, rule on the exam, points it was worth) in its rules section, and empty tables for scoring the next exam's predicted types and mock exam in a final "Score After the Exam" section. Do not duplicate them in the Reflection.
6. **Provenance chips**: `stated` (green) for numbers read from my course software or slides, `estimate` (amber) for anything you inferred. If a cell's data was not in my screenshots, show a dash and a note; if one value looks wrong (for example a top score below my own score), flag it instead of silently using it.
7. If my course software already has a reflection, merge it: keep its numbers and wording where they are right, condense the rest, add the by-cause view and the fixes.

### 5. Exam Preparation

Sections: Overview, Rules From the Last Exam, Coverage Map, Equation Sheet, Problem Patterns, Past Work Analysis, Predicted Problems, Mock Exam, Numbers to Sanity-Check, Self-Test, Study Plan.

1. **Header**: coverage as my course software lists it (homework numbers, chapters). If the coverage or date is not listed, state your assumption in the lede and say it needs updating. Scoreboard tiles: one per chapter, plus the relevant homework.
2. **Rules From the Last Exam**: four short cards drawn from my reflection.
3. **Coverage Map** table: topic, links to the matching chapter-note sections, the homework it ties to, priority (High or Medium, red or amber pill). Say the priority is your ranking.
4. **Equation Sheet**: every equation boxed with a yellow edge, grouped by chapter, ordered red, then yellow, then green within each chapter, two-column grid on wide screens; each label links to its derivation in my notes.
5. **Problem Patterns**: one blue-edged fold per likely problem type with: trigger, numbered recipe, a red **Trap** (the exact way points were lost), and a **Check** with numbers you computed. Derive the patterns from an analysis of every past exam, practice exam and homework problem I give you, not from the notes alone.
6. **Past Work Analysis**: a table of problem types: where each appeared (exam, practice, homework and problem number), how often, points at stake, where points were lost. State which sources were available; if there is no practice exam, say so and do not invent one.
7. **Predicted Problems**: a ranked list of the problem types most likely to appear, each with its evidence (which past problems and homework it repeats, lecture emphasis) and a likelihood labeled as your judgment. Add one or two lower-likelihood wildcards.
8. **Mock Exam**: a full set of problems in the real exam's format (same number of problems, point split, open-book rules, time), mixing the predicted types with new numbers. Fold the solutions: worked, numbers computed by code, points per part, and the trap each part tests. Tag constructed data *constructed* and slide or homework data with its source.
9. **Numbers to Sanity-Check**: a table of quantities with values and what each is used for.
10. **Self-Test**: conceptual questions, answer folded, with a link to the notes section. No numerical problems here.
11. **Study Plan**: sessions with suggested lengths, ending with a timed run of the mock exam; checkboxes saved in the browser, a "n of m done" counter.
12. For a final exam, add **Cross-Chapter Links** (how chapters feed each other) and mark which chapters are new, not yet examined.
13. Section order: Overview, Rules From the Last Exam, Coverage Map, Equation Sheet, Problem Patterns, Past Work Analysis, Predicted Problems, Mock Exam, Numbers to Sanity-Check, Self-Test, Study Plan.

## Method

1. **Plan the task list first** and keep it updated. The last step is always checking.
2. **Read the inputs**: Where text extraction leaves blanks or odd characters for symbols, read them from the rendered page image. render scanned pages to images at about 110 dpi for reading and 220 dpi for crops of handwriting. Transcribe the grader's marks and comments exactly.
3. **Solve before writing**: compute every number in the solutions with code. If a result contradicts the problem statement, find out why before writing (for example check a second-law balance, the table range, the units).
4. **Gather the material before opening any skill or template**, then build in stages (header and scoreboard, then each card, then the endings).
5. **Verify** before publishing (recompute every number with a script, and scan for duplicate ids, broken links and citations of missing equations, examples or sections): open the page at 390 and 1100 (px) wide, in light and dark, in a headless browser, confirm no sideways scroll, no script errors and that all folds are closed. (Math may not render offline in a sandbox; that is not a bug.)
6. {{PUBLISH_STEP}}
7. {{UPDATE_STEP}}
8. **Zip**: when I ask, deliver one zip per course with the pages (homework grades and helpers together), named with the same names as the pages.
9. **Report briefly**: the score, what the page contains, and anything you assumed, estimated or could not read. Do not recap the steps.

## Honesty Rules

1. Quote graders exactly; mark your own reasoning as yours.
2. Never present an estimate as stated data; use the chips.
3. Say plainly when an exam or posted solution has an error, and which answer you used.
4. When the grader's scores and your reading of the work disagree, report the grader's scores.
5. Do not give the numeric answers in the Helper; give method and checks.
6. Ask me only when a decision is expensive to redo and ambiguous (for example which homeworks to cover). Otherwise take the most reasonable reading, say which reading you took at the top of your reply, and continue.
