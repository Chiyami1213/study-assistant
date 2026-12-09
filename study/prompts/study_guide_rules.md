# Interactive Study Guide Rules

Applies to all interactive study guides, for any course. The sections Format and Navigation, Math, Units and Dimensions, Text Style and Layout Checks also apply to homework and exam pages (see Homework and Exam Pages), for any course.

## Workflow: Sources In, One Zip Out

The user's only job is to hand over the sources and approve one pilot guide. Everything else is done for them, in these phases:

1. **Intake**: ask for all sources (see the next section) and wait for them.
2. **Plan**: read the sources, map lectures and chapters to guides, pick the course type(s) and profile, and tell the user in a few lines how many guides there will be and how they are split.
3. **Pilot**: build **one complete guide** (a typical lecture, not the easiest one) with every check below, and give it to the user to confirm the intended style, depth and layout. **Wait for their confirmation** before building the rest, and fold any change they ask for into the plan for all guides.
4. **Build the rest** in the confirmed style, from the same shared template, styles and scripts as the pilot.
5. **Check every guide** before delivery:
   - proofreading (spelling, grammar, wording, naming, capitalization)
   - content cross-check against the sources (every equation, number, term and claim traced to the slides or textbook; errors in the sources go to Errata)
   - calculation check (every example, guided step, readout and quiz number recomputed with a script)
   - format and layout checks (the Layout Checks section, light and dark, phone and desktop, math rendered with real MathJax)
   - a fix found on one guide is applied to every guide
6. **Deliver one zip** containing all the HTML guides, with a short note of what is in it and anything assumed or missing.

**Models and effort per phase**: where the environment lets you choose models or reasoning effort (for example subagents or workflows), use the most suitable one for each phase: the most capable model at high effort for planning, content extraction, derivations and the content cross-check; a faster model for repetitive build and formatting work; and a careful pass for the final checks. Where it does not, do the phases in order in one session. Never trade accuracy for speed in the cross-check and calculation check.

## Before You Start: Ask for the Sources

Before building anything, ask the user to provide **all relevant sources** for the course, and wait for them:

- lecture slides (the main source for every guide)
- textbook PDFs (chapters that match the lectures)
- the user's own lecture notes or handwritten notes
- homework, practice exams and posted solutions, if any
- web resources the course uses (course site pages, papers, references)
- the syllabus or course schedule (for the lecture-to-chapter map and exam dates)

Also ask the course name and code, how the guides should be split (per lecture, per chapter or per topic), and any naming the user wants. If something a task needs is missing, say what is missing and continue with what you have. Never invent content the sources do not support.

## How to Use These Rules: Base Plus Course-Type Profile

These rules are a **base** that applies to every course, plus **course-type profiles** that add, adapt or drop things for the kind of course. A thread builds its guides like this:

1. **Pick the type(s)** of the course from its syllabus, slides and textbook (a course can have two, for example Biochemistry = Biology + Chemistry, or Computational Physics = Math/Physics + Programming). State the chosen types and profile choices to the user at the start, so every guide of the course follows the same ones.
2. **Apply the base**, then the profile(s) below. A profile never lowers the base's checks (themes, printing, layout, quiz, highlighter, naming); it changes which tools and content blocks the guide uses.
3. **Drop what does not fit** (for example no equations list in a pure-humanities course, no Units rules without units), and tell the user rather than leaving empty sections.
4. **Source type**: lecture-based courses follow the slides first; textbook-only courses use the textbook as the main source, tag content "from textbook" instead of "from slides", and label additions "Beyond the textbook" (the gray callout).
5. **A tailoring that proves reusable** can be added back into this file (as a new profile or a change to one) once the user agrees.

### Profiles

| Type | Add or emphasize | Adapt or drop |
|---|---|---|
| **Math, physics** | LaTeX throughout, boxed and numbered equations, derivations, hover variables, Guided examples, interactive plots with sliders, 3D when geometry helps | none |
| **Engineering (aero, mechanical, electrical, nuclear, controls)** | everything in Math/Physics, plus 3D interactive and animated models, as many labs and plots as help, system and block diagrams, units and dimensions, physical-constants list, homework and exam helper pages | none |
| **Chemistry** | structures and reaction mechanisms as step-through animations (curved arrows, intermediates), 3D molecule viewer (rotate, ball-and-stick and space-filling), energy diagrams, equilibrium and kinetics sliders, periodic-trend plots, unit conversions | equation numbering only where equations carry the course |
| **Biology, anatomy, medicine** | detailed original figures with clickable labels and Test me, rotatable 3D for structures, pathway and flow strips, readable-prose forms (bullets, mini mind maps, tab summaries), clinical-case style quiz items | equations and constants only where used |
| **Language courses** | native script beside romanization (see Language Courses: Native Script), glossed examples, audio or pitch widgets only when the course teaches them, drills with instant feedback, conjugation or pattern builders | math, equations, units |
| **Finance, economics, markets** | interactive charts including candlestick or OHLC with zoom and indicator toggles, supply and demand and payoff diagrams with sliders, worked numerical examples with Guided mode, a formula sheet, scenario sliders (rates, volatility), glossary of terms | physical constants, 3D |
| **Programming, CS, data** | syntax-highlighted code blocks with copy buttons, step-through code or algorithm animations with a variable watch, complexity plots, trace tables, runnable mini-demos where safe, output-prediction quiz items | units and dimensions |
| **Statistics, probability** | distribution explorers with sliders, simulation labs (sampling, CLT, regression), worked examples with Guided mode, formula sheet, decision flowcharts for choosing a test | none |
| **Humanities, social science, law** | timelines, concept maps, comparison tables, key-term glossary, argument or case summaries in the readable-prose forms, primary-source quotes with citations, essay-style conceptual quiz questions | equations, labs, units, derivations |
| **Textbook-only courses** (any type) | textbook as main source, "from textbook" tags, gray "Beyond the textbook" callouts, chapter structure as the guide structure | slide-based rules (replace "slides" with "textbook") |

Rules that already live elsewhere in this file and are part of these profiles: Interactive Models, Plots and Labs for Engineering and STEM, Rotatable 3D Figures, Guided Mode, Plots and Charts, Language Courses: Native Script.

## Format and Navigation

1. **HTML format**, one self-contained file per guide.
2. **Linkable table of contents on the left**
   - highlights the current section while scrolling
   - collapsible subsections
   - collapses into a menu button on phone-width screens
3. **Light and dark modes** both ship in every guide and follow the system theme by default.
   - **Light mode** is the base theme (colors defined as tokens on `:root`, white surface, dark ink) and is checked as carefully as dark mode: contrast, boxes, colored edges, highlights, diagrams and canvases all stay readable.
   - **Dark mode** is defined under `@media (prefers-color-scheme: dark)` guarded by `:root:not([data-theme="light"])` and again under `:root[data-theme="dark"]`, so the toggle can force either mode; boxes, colored edges and highlights stay visible.
   - Nothing is hard-coded to one theme: no fixed white or black in text, plots, canvas drawings, figures or MathJax output.
   - **Theme toggle**: every guide has a fixed Light/Dark button in the top-right corner. It starts on the system theme, sets `data-theme` on the root and saves the choice in `localStorage` (inside `try/catch`). On phones it sits across from the Contents button so they never overlap. It is hidden when printing and never covers the header text.
4. **Clean printing**: boxes and colors kept, table of contents hidden.
5. **Granularity**: one guide per lecture or chapter, matching how the course is taught (ask the user if unclear).
6. **File naming**: `<COURSE> Chapter x Notes` (or `Lecture x`, `Lec x`, `Topic x` to match the course folders), with no space inside the course name, e.g. `PHYS101 Chapter 1 Notes.html`, `ME201 Lecture 4 Notes.html`. The artifact title is the file name without `.html`.
7. **Delivery**: one zip per course containing all of its guides.
8. **Publishing**: every guide is also published as a private artifact, so a new thread can read it without the old chat. The account allows only 100 new artifacts per day and rate-limits bursts, so publish two or three at a time, and say up front how many guides a course needs. Republishing a guide in place is not a new artifact. A guide that could not be published is delivered in a zip the same day, never left only in the old chat's workspace.
9. **Build source**: when the guides come from a build script (templates, shared JavaScript, checkers), the source is zipped as `<COURSE> Build Source.zip` and delivered with the guides, because the workspace does not survive the chat.

## Page Structure (in order)

1. **Mind maps** (before section 1)
   - same font as the rest of the page (no handwriting font)
   - horizontal tree: chapter root box on the left (title + its key equation), numbered color-coded section boxes, then leaf boxes per subsection with the key idea or equation in LaTeX
   - each section box collapses/expands (▸/▾), with **Open all** and **Close all** buttons
   - ending sections appear as nodes too
   - every node is clickable and jumps to its section
   - **The root box fits its content.** The root's key equations are written one formula per line (split a long chain such as `a, \qquad b, \qquad c` into separate lines); the box grows to the widest formula (up to a cap) and no equation scrolls, clips or overlaps a neighboring box. If one formula is wider than the cap, shorten the root equation instead of shrinking the font. The same holds for the local mind maps' root.
   - The root keeps a clear gap to the section boxes (at least 20 px at 1360 px wide).
2. **Lecture/chapter sections** (numbered)
   - **local mind maps** may be added inside a section when they make the content easier to understand (e.g. classifying system types, connecting the forms of a law, comparing two cases); same visual style as the overview map, compact and always open, leaves may carry math and links to equation numbers
   - use them only where they help; don't add one to every section
3. **Ending sections**, in this order:
   1. **Equation Sheet**: opens with a **Physical Constants** list, then **Key Equations** (every yellow-edge equation, each number linking back to its derivation)
      - the Key Equations list is grouped by edge style (a stable sort, with the intro line saying so), in this order: **red** (key definitions) together at the top, then **yellow** (final results and governing equations), then **green** (definitions); within a group, equations follow the guide's order
      - when an equation is moved out of the lecture flow (for example into a "Beyond the lecture" fold because it is not on the slides), it is also removed from the Key Equations list
      - constants are listed in rows like the Key Equations list: name on the left, then the symbol, value and units in parentheses, and a ? note on what it does physically
      - the units are written inside the math, in the same style as units in the equations, e.g. \(e = 1.602\times10^{-19}\ (\mathrm{C})\)
      - a guide that computes with no physical constants (pure math, or ħ = 1 throughout) has no constants list
      - constants are not boxed (red and black edge boxes are only for equations), and carry no "used in" list
      - constant symbols are hoverable like equation variables (description, units, dimensions)
      - the values are the ones every number in the guide is computed with (slide values where the guide uses them, marked as such)
   2. **Errata**: errors in the user's lecture notes, the course slides, and the textbook, grouped by source
   3. **Quiz** (last)

## Assumptions List

A guide whose course relies on recurring assumptions has an **Assumptions List**. The **most frequently used assumptions** are set in a **white box** (a white surface box with its own border, in dark mode a light box that keeps readable text), so they stand out from the rest of the list; the less common ones stay as plain list items. Each assumption links to the sections that use it. Typically about 5 to 7 of roughly 15 to 20 rows are boxed, chosen as the assumptions that most examples, homework and exam problems rely on (for example TPG, closed system, adiabatic, Maxwellian, hard spheres). The box goes around the assumption name only (2 px border in the ink color, white in dark mode and dark in light mode, radius 5 px), and the intro line says "A boxed name marks an assumption that is used most often."

## "In Short" Box for Abstract Sections

When a section or subsection is **abstract** (definitions, formal set-up, derivation-heavy theory with no obvious physical picture), put a short box at its very top, before any equation.

1. The box is **folded by default** (see rule 6) and always has the same three labeled lines: **The point** (one or two plain sentences on what the section is trying to say), **Why it matters** (where the result is used next in the chapter), and **Keep for the exam** (what to memorize and what only to recognize).
2. Plain words in the guide's own wording, not copied from slides. The detailed text below stays unchanged.
3. Only for abstract sections, not concrete or numerical ones; confirm with the user which sections get one.
4. Suggested markup: `div.gist` with a `div.gist-h` label and a `dl` of `dt`/`dd` pairs.
5. **Indented under sub-titles**: "The point", "Why it matters" and "Keep for the exam" are sub-titles, so the paragraph under each is indented (for example `.gist dd{margin:0 0 2px 1.5em}`). This generalizes: whenever a bold title sits on its own line above a paragraph inside a box, indent the paragraph under it.
6. **Folded by default**: build the box as `details`/`summary` (summary text "In short"), closed on load and opened automatically for print. (This replaces "always open" in rule 1.) Keyword underlines apply inside these boxes (see Keyword Underlines).

## Model Assumption Callout

When a whole section rests on one model (hard spheres, rigid rotor, thermally perfect gas, pure condensed phase), put **one callout at the top of the section**, after the source line and the "In short" box, in the form `<div class="callout"><b>Model assumption: NAME.</b> what is assumed, what result it buys, and where it fails, with a pointer to the section that relaxes it.</div>`.

1. Three to five sentences, no new equations.
2. It names the model, what it fixes (a constant cross-section, the free-path formula), what stays general, and where real behavior departs from it.
3. Only for sections that truly rest on one model.

## Numerical Examples

1. **One worked numerical example at the end of each applicable section** (sections that are purely conceptual or cross-references get none).
2. **Taken from the lecture slides.** If the slides have one, use it; if they have two or more, use the most important one.
3. If the slides have none for that section, a constructed example may be used, clearly tagged *constructed* (slide examples are tagged *from slides*), with a source line naming the slide.
   - **Every section example practises the lecture's content**: the equations and ideas the lecture slides for that section actually use. A constructed example is built from the lecture's own equations and may not rest on a result the lecture does not cover (for example a textbook-only equation such as a one-way flux formula the slides never mention).
   - Textbook-only results go in a clearly marked **Beyond the lecture** fold, never in the main examples, quiz, closed-book list or equation sheet.
   - Every example carries one of the two tags, *from slides* or *constructed*.
4. **Folded by default** (click to open); printed unfolded.
5. Same math rules as the notes: boxed equations, numbered (E5.1), (E5.2)…, final answer in a yellow box, units in parentheses, variable hover.
6. **System diagrams are interactive and animated** where that makes the example easier to understand: sliders or toggles for the given values, a button to run the process, live readouts that match the solution. Animations run only while the example is open and on screen, and respect reduced-motion settings.
7. **The system diagram sits at the top right of the example box**, with the problem statement beside it; the worked solution starts full width below. On phones the diagram stacks above the problem statement.

### Questions From the Slides (Foldable Boxes)

A question that appears on a lecture slide is shown as a standard **foldable Question box**, the same in every chapter of every course.

1. **Markup**: `<details class="callout note fold slideq"><summary><span class="fq"><span class="sqtag">Question</span> QUESTION TEXT</span></summary><div class="fbody">ANSWER</div></details>`. The tag reads "Question", not "Slide question".
2. **Closed**, it shows a small uppercase pill, the bold question text and a ▸ marker that rotates when open, in a gray left-bordered callout. **Answers are in the guide's own words**, never copied slide text.
3. **CSS**: `details.fold{padding:0 14px}`, summary `cursor:pointer;list-style:none;font-weight:600;padding:6px 0` with the default marker hidden, `.fq::after` the ▸ (rotated 90° when `[open]`, transition .15 s, muted color), `.fbody{padding:0 0 8px}`, `details.fold .eqb{margin:10px 0}`, `.sqtag` a small uppercase bordered pill; in print the ▸ is removed.
4. **Scripts**: the `beforeprint` and `afterprint` handler includes `details.fold` (open for print), and the hash opener uses `closest('details.deriv, details.fold')` so a link into a folded answer opens it.
5. The same box is used for every chapter of a course; when the format changes, all chapters are rebuilt.

### Guided Mode (Interactive Steps)

Every numerical worked example has a second, interactive **Guided** mode next to the normal solution.

1. **Mode switch**: inside the example body, above the solution, a segmented control **Guided** (default) and **Worked solution**. Worked solution is the existing solution, unchanged; only one pane is visible at a time.
2. **Step 1 tests the assumptions, without listing them first**: a numerical example does not show its assumptions list up front. In Guided mode the assumptions list is hidden, and the first guided question tests which assumptions apply, worded as a hint (for example "The gas is at rest and in equilibrium in a box. Which statements about f and the mean velocity can you use here?"), so the quiz question itself guides the student. The full Assumptions list appears only in Worked solution mode, shown once at the top of the solution (and in print). After the right pick the chosen assumptions are shown as written text, not an equation box. Implementation: the guided engine moves the static Assumptions heading and list into the worked-solution pane at start-up, so the page source keeps the same example layout.
3. **Method steps are multiple choice**: each step asks one question about the method (which equation, which quantity, which unit conversion, what the result should look like) or a simple calculation. Three or four options, one correct, and every option carries a short reason shown after the choice. The wrong options are real student mistakes.
4. **The tool does the hard math**: after the right pick, the step shows the arithmetic as a boxed equation with substituted numbers and result, numbered (E5.1), (E5.2)…. The student never runs a calculator. A **Show me this step** button reveals a step without penalty.
5. **One step in view, in the same space**: finished steps are not stacked below and the example does not grow. Answering swaps the content in place and **Next step ▸** moves on.
6. **Progress bar changes color only** (done, current): equal-width segments with "Step n of N", always the same height; they never grow, shrink or move. Guided-mode classes are prefixed (`g-`) so no dashed border, spacing or other style leaks in from a similarly named class.
7. **Wrong answers**: the option is marked, its reason shown, and the student tries again. No scoring.
8. **Finish**: the final answer in a yellow-edge box with units in parentheses, a **Restart this example** button, and the Worked-solution toggle stays available.
9. **Math** follows the usual rules (LaTeX in options, reasons and boxes, `\vec` for vectors, units in parentheses with a center dot). Option order rotates per step and example, and reasons never refer to an option by position.
10. **Every step of the worked solution has its own guided step** (a missing step, such as a force-correction step, breaks the example); check that the guided steps cover the worked solution step for step.
11. **Same content in both modes**: every number is computed once in code and matches the worked solution; the worked pane also lists the assumptions. Printing shows only the worked solution.
12. **Data format**: `{id, steps:[{tag, q, o:[[text, 1|0, reason], ...], done, plain?}], final}`. Escape every backslash in the JS strings; `tag` is plain text. **Never escape apostrophes in JSON data blocks** (Guided steps, lab tutorial steps, quiz data, any JSON in a script tag, and any text that goes through a JS string into the page): write `'` plainly, as in "A's" or "van't Hoff". Writing `\\'` is read as a literal backslash followed by an apostrophe and shows a stray backslash on the page. Before delivery, search each guide for backslash-apostrophe and doubled-backslash-apostrophe, and confirm in the rendered page that no step title, question, option or hint shows a backslash before an apostrophe.
13. **Build notes** (fixes the "Next step" glitch where old equations stayed or broke): clear the old equations before the new step renders, re-typeset one batch at a time (serialized), turn the MathJax font cache off so equations do not share glyph definitions, and call `typesetClear` before re-typesetting a re-rendered pane; name the finished-state class `g-fin`, not `done`.
14. Applies to every example of a guide, and to all guides of a course when the rule is added.

## Derivations (Chapter and Lecture Notes)

1. **Optional folded blocks**: the derivation of every important (yellow-edge) equation goes in the notes as a folded "✎ Derivation · optional · title" block (dashed left border, italic muted summary, a pencil icon), placed directly under the equation it derives. It is closed by default, opens when a link or hash points inside it, and opens for print.
2. **Which equations**: governing equations and final results whose derivation is in the lecture or is the standard route (definitions that are only stated, tables and data values get none). A derivation the lecture skips is still written when it is short and needed to trust the result.
3. **Build**: start from equations already numbered in the notes and link them; each step is one boxed equation with a black edge and a local label (a), (b), …; the last step names the numbered equation (yellow-edge, with its number, stays in the main text). Say what each step uses, one short sentence between boxes. No new notation: keep the chapter's symbols, hats and bars.
4. **Checks before delivery**: every expression parses in a LaTeX checker, math is not wider than the page at 390 (px), and the folds do not change the numbering or the table of contents.
5. **All notes of a course**: when the rule is added to a course, every chapter or lecture page gets the blocks, not only the one being edited, and {{REPUBLISH}} with the downloadable zip regenerated.

## Labs

1. **Named by section number**, for every course: `Section x.x Lab`. If one section has more than one lab: `Section x.x Lab 1`, `Section x.x Lab 2`, … (in page order).
2. Every reference to a lab in the text, errata or examples uses the same name.

## Interactive Tools (Labs, Example Diagrams, Plots)

Everything that moves or reads out is held to the same rules as the notes, and is checked by looking at it, not only by parsing it.

### Math in Interactive Elements

1. **All math is LaTeX everywhere in an interactive element** (a quantity such as \(v_e\) is a real subscript, never `v_e` with an underscore): lab titles and descriptions, slider labels, **button and toggle labels** (a transfer-function selector shows \(\frac{1}{s(s+1)(s+2)}\), not `1/[s(s+1)(s+2)]`), readouts, axis titles, legends, canvas labels, tooltips and quiz options. No Unicode math as plain text: Greek letters (ω, ζ, σ), subscripts (ω₀, G₀), superscripts (s², e^{−t}), `⁄`, `≈`, `≥`, `°` inside a formula. A bare word such as "open loop" stays text.
2. **A readout is a sentence with LaTeX inside**: write `\(y_{ss} = 0.9000\)`, `\(\zeta = 1.118\)`, `\(\angle L(s_0) = -180^\circ\)`, not `y_ss = 0.9000`. Numbers computed in JavaScript are inserted into the LaTeX string, then typeset after every update.
3. **No `/` for division** in any of these, including slider labels and button labels; use `\frac{}{}`. Units in tool text follow the Units rules: (rad·s⁻¹) written in math as \((\mathrm{rad}\cdot\mathrm{s}^{-1})\).
4. **Pitfalls that broke guides**: `%` inside `\text{}` must be `\%`; write `<` and `>` as `\lt` and `\gt` inside JavaScript strings (never `&lt;` or `&gt;`); a label drawn on a canvas goes through the same LaTeX path as the page (no separate unconverted string); a string that still shows a literal `\(` on the page is a failure.
   - **No `<`, `>` or `&` in math strings, in any form.** Inside any math span in script text (lab readout strings, lab notes, tooltips, guided-step data, quiz and speed-round banks, tutorial JSON), never write `&lt;`, `&gt;`, `&amp;` or a bare `<` or `>`: write `\lt` and `\gt` with a trailing space (`\\lt` and `\\gt` in JSON). Readouts set from a script string reach MathJax without passing the HTML parser, so an entity prints "Misplaced &"; a string set with `innerHTML` loses a bare `<` before a letter, because the browser reads it as a tag. Entities are only safe in math that sits in the HTML body.
5. After a build, **scan the rendered page for plain-text math** in controls, readouts and labels (Greek letters, `_`, `^`, `⁄`, ` = ` between single letters outside `\(...\)`); every hit is converted.
6. **Canvas labels use LaTeX too**, never pseudo-text such as `T_o`, `Q₂` or `W_max`. Load a small canvas-TeX patch that makes `ctx.fillText` and `ctx.measureText` render any `\( … \)` run through MathJax `tex2svg` and draw it as an image, so lab code just writes `'\\(T_{o}\\)'` in canvas strings (the label guard and label-overlap checks still apply).

### Controls and Spacing

1. **Every control row has the same inset as the slider rows** (at least 12 px from the lab box border on every side). A row of buttons or a segmented selector never touches or overhangs the box border, at any width.
2. Buttons in a row have the same height; LaTeX inside a button is vertically centred and does not change the row height between selections; the row wraps onto a second line instead of overflowing.
3. Slider labels, values and buttons never overlap each other or the plot above them.

### Readouts Stay Inside Their Boxes

1. **Nothing in a readout, control label or simulation readout extends past its own box.** Typeset math does not wrap, so a long label or value (for example a long check equation) spills into the neighboring area. Keep readout labels short; move a long identity into the value or into the lab description.
2. **Guard script**: every guide includes a small script that, after math is typeset and on resize, checks each readout cell and lets an overflowing cell span two grid columns, or the whole row if it still does not fit.
3. **Check before delivery with MathJax actually loaded** (not blocked), at desktop and phone width, with all folds open: compare each readout cell's box with the right edge of the math inside it; none may stick out. A check with the math library blocked cannot see this bug, because untypeset TeX wraps like text.

### Labels and Overlaps

1. **Nothing is drawn on top of anything else that carries meaning.** Vector and phasor labels sit just beyond the arrow tip, along the arrow's direction; angle labels sit on the opposite side of the pole or point from the line they describe, never on the line or on the axis; labels of different objects never overlap each other.
2. **Collision handling**: every canvas that places several labels runs a simple placement pass (compare bounding boxes, push a colliding label along the arrow direction or up or down by one line height, repeat a few times). A label near an axis or arrow keeps a halo or opaque background so the line does not run through the text.
3. **Block diagrams**: every box and summing junction is filled opaquely (surface color under the tint) so wires never show through a label such as \(H = 1\); wires end at the box edge; a feedback wire does not cross a label.
4. **Plot limits** keep every marker, label and arrow inside the plot area at the default slider values and at both slider extremes; overlaps are checked at the extreme slider values too.
5. **Canvas labels never overlap or spill past the canvas edge**, at desktop, tablet and phone widths: put readout text in short separate lines, and shrink-to-fit any caption wider than its space. Verify by hooking `fillText` in a Playwright scan at 1200, 700 and 390 px, flagging text boxes outside the canvas width and pairwise overlaps. A small drop-in guard script placed right after `<head>` can do this automatically: wrap `fillText` on every canvas, shrink or wrap text wider than the canvas, keep labels inside the edges, and move a label that would sit on another label to the nearest free line. Limits: such a guard can't see text drawn over shapes (check those by eye), and busy apparatus drawings get a min-width inside a sideways-scrolling wrapper (`.cvwide{overflow-x:auto}`) on phones rather than being squeezed.
6. **Curve labels at a shared x** (for example a family of lines all labeled at x = 4.7) are stacked at least 11 px apart and clamped inside the plot top. A label on a reference curve sits above one neighboring curve and below the other, never on a line.
7. **Canvas warnings or status notes beside an arrow label** go on their own lines, left-aligned after the label, and stay inside any drawn boundary box at 390 px.

### Continuous Traces

1. **A curve that is physically continuous is drawn continuous.** Root loci, Nyquist and Bode curves, phase portraits, trajectories and any parametric trace are sampled adaptively: where two consecutive samples differ by more than a small fraction of the plot size, insert more samples between them (bisect the parameter, up to a depth limit) until the jump is small. Matching branches between neighboring samples is by nearest root with a global assignment, not by sorted order, so branches never swap or kink.
2. **A kink, gap or straight chord across a curve is a bug.** Check the plot where branches meet the real axis, at break-in and break-away points, at crossings of the imaginary axis, and near poles.
3. **Numerical check**: compute the largest jump between consecutive samples of each trace (in plot units) and fail the build above a small threshold, except at a true discontinuity, which is drawn as separate segments.

### Interactive Models, Plots and Labs for Engineering and STEM

For engineering and STEM courses, **use interactive visuals wherever they help understanding**, not only where the lecture happens to show a figure.

1. **3D interactive and animated models** (rotatable, with play/pause where motion matters) whenever the geometry or motion is easier to grasp in 3D: orbits, flows, fields, mechanisms, structures, thrusters, anatomy. Same controls and rules as Rotatable 3D Figures.
2. **As many interactive plots and labs as help visualize the content**: sliders for the parameters of an equation, live readouts, and plots that update. Prefer adding one to leaving a key equation, trend or effect as text.
3. Use them where they teach something (a dependence, a limit, a trade-off, a mechanism); skip decoration. Every one follows Interactive Tools (LaTeX math, spacing, overlaps, plots and charts, light and dark) and is viewed before delivery.

### Figures

1. **Every figure is a detailed, anatomically or physically accurate original drawing**, never a box-and-arrow placeholder. Use shading, real shapes and leader-line labels.
2. **Checked against the course textbook's matching figure, never traced from it.** If the textbook figure itself is wrong, log it in Errata instead of copying the mistake.
3. Every labeled part is clickable, and a **Test me** mode hides its name.
4. No "My textbook figure" upload button.

### Rotatable 3D Figures

1. Any figure that shows a 3D structure (planes, cutaways, layered solids) can be rotated: drag the figure, or use the arrow buttons, view presets (Front, Side, Top) and Reset.
2. A drag never triggers a part click.
3. With reduced motion set, the figure still works with no JavaScript motion.

### Plots and Charts

1. **Every plotted curve has its own distinct color**, different from every other series and from any field line, axis or reference line already in the figure.
2. **Every multi-curve plot has a legend**; a key written only in the caption or in colored text is not enough. **The legend shows a line sample matching each curve's dash style** and wraps onto several lines on phones.
   - **Concise legend**: one short row of colored line or marker samples (matching dash style), each followed by a 1 to 3 word name (for example "Kn = 1", "Kn = 0.01", "your p, T"), never sentences like "red: Kn = 1 (free molecule)" and never a separate block.
   - **Best placement**: choose the plot corner or margin strip that stays clear of the curves and markers, keep the legend inside the axes or just above them, and never cover an axis, title, curve, marker or label. Check at the default values and at the slider extremes. On narrow screens it wraps to two rows or moves above the plot so it is never clipped or covering data.
   - Applies to every plot in every guide of every course.
3. **Bars and fills never turn black or too dark in dark mode**: do not reset fills in a way that wipes the series color; check every chart in dark mode.

### Interactive 3D Next to Key Equations

When the geometry of a key equation benefits from it (for example a beam divergence angle), put a rotatable 3D interactive tool next to that equation, with the same controls and rules as Rotatable 3D Figures.

### Labs: Sliders, Geometry and Regime Bars

1. **Every slider visibly changes the plot.** If an input only changes the readouts, add a marker or line on the plot for the chosen state (for example a violet line at the chosen p, T).
   - **Normalized axes hide the effect.** If a lab has a T, p or gas control but the axes are scaled by the same quantity (for example C divided by \(\sqrt{\frac{2kT}{m}}\)), the curve is identical at every setting and only the readouts change. Plot in real units with axes that stay fixed for the chosen gas, and add a faint dashed reference curve (for example the same gas at 300 K) so the shift is easy to see.
   - **Never label several nearby points with text next to the points.** When markers can sit close together (most probable, mean and rms speed), draw each as a colored dot with a dotted drop line to the axis and put the names in the legend. Check at the extreme slider settings and at phone width that nothing overlaps.
2. **When a formula's geometry is not obvious** (for example why the collision cross-section is \(\pi d^{2}\) and not \(\pi\left(\frac{d}{2}\right)^{2}\)), add a small interactive figure that shows it, with a drag control and a Monte Carlo check where one fits.
3. **Process diagrams mark the quantities the equations use**: a collision picture shows the impact parameter \(b\), the deflection angle, and the velocity vectors before and after with the lecture's symbols (\(c\), \(z\), \(g\) and primes), and the drawn directions agree with the lecture's sign convention (for example \(g = z - c\)).
4. **Regime parameters** (Knudsen number, Reynolds number, Mach number) use the draggable log-scale **regime bar** (for example a Knudsen-number bar), with the regimes labeled along the scale.

### Lab Tutorial (Popup Step Guide)

1. **No long description paragraph in a lab.** The lab gets a small button labeled **Tutorial** (that exact short label) with a step count next to it. The old description stays in the HTML as a hidden paragraph that shows only when printing.
2. **Popup boxes guide the user step by step.** Each step highlights one part of the lab (canvas, a slider, a readout, a button) and explains it in one to three sentences. A step can set slider values or press a lab button itself so the user sees the effect. The popup has Back, Next/Done, progress dots and a close button.
3. **Keyboard**: Left and Right arrow keys go to the previous and next step, Esc closes. Arrows stay with a slider when the user reached it by Tab.
4. **The last step is always Takeaways**, after the steps that move the sliders: a short bullet list of what the lab teaches, tied to the equations.
5. **Steps are written by hand** for each lab, in the order a student would explore it, not auto-split from the old paragraph.
6. **No overlap**: if a lab already has its own "Step 1, Step 2..." panel or Prev/Next step buttons that say the same thing as the tutorial, move those steps into the tutorial and remove the original panel from the screen, so nothing is shown twice. The lab then shows the full picture by default.
7. **Lab explanations go in a circled ? helper icon, not in paragraphs.** Short notes about a figure or readout (what a bar, curve or color means; caveats such as which losses are lumped together) open from a small circled **?** on the lab instead of staying as prose beside or under it. **The ? never overlaps drawn content**: it does not float over the canvas, a bar, a caption or a readout. Give it its own strip (a row below the figure, right-aligned), and check at 1200, 700 and 390 px that its box touches no drawn label or shape.
8. **The tutorial highlight never crosses the lab border.** When a highlighted target is within 8 px of any edge of its `.lab` (full-width canvases, either half of a side-by-side figure), add class `tour-in` with `.tour-hl.tour-in{outline-offset:-3px}` so the outline is drawn inside the target, and remove `tour-in` together with `tour-hl` on the next step or close. Check: step through every tutorial at 1100 and 390 px and confirm the target rect plus the outline extent stays inside the `.lab` rect.
9. **Step data** per lab: a JSON array in `<script type="application/json" class="tourdata">`; each step has `t` (selector inside the lab), `h` (html), and optionally `set` (`{inputId: value}`), `click` (button id) and `ev` (`[eventName, detail]`). Apostrophes are written plainly, never as a backslash plus apostrophe (a stray backslash showed in "Sutherland's"); the check in Layout Checks searches all rendered text for it.

### Lab Layout and Content Conventions

1. **Same layout order in every lab**: title row, description, optional step panel, picture, controls, readouts, questions; nothing touches the lab border.
2. **Question boxes inside a lab** get the same side gap as the rest of the lab content (16 px) and space above and below (`.lab>details.fold{margin:14px 16px}`), so they never touch the lab border.
3. **Every 3D view rotates and zooms**: buttons, pinch, Ctrl plus scroll wheel, and a **Reset view** button.
4. **Derivations and labs cover the equations on the lecture slides.** Extra textbook material goes in a closed "Beyond the lecture" fold, not in the main flow.
5. **Labs with plots and an animation or 3-D model**: stack the plots vertically in the left column and put the animation on the right; the two columns have the same height and their box edges line up.
6. **Real photos of the hardware** (when the source has them) go in the animation panel behind a **3-D model / Real photos** toggle, not in a separate figure in the prose.
7. **Long captions and drag/zoom hints** move into a circled **?** helper at the bottom right of the animation.
8. **Control buttons** sit in one full-width row, spread evenly with no blank space on the left; on a phone, a compact grid with small labels that do not wrap.
9. **Unit names written out in labels are capitalized** (Ampere, Volt, Ohm, Farad, Henry, Tesla); symbols keep their own case.
10. **Side by side, not stacked**: one canvas plus a readout puts the animation or plot in the left half and the readout (a dashboard) in the right half; an animation plus a second plot go left and right at equal height; three parts become a 1x3 row. Below about 760 px everything stacks. Controls stay in a full-width row.
11. **Readouts**: never put `display:flex` or grid on a readout that holds inline MathJax (each math run becomes its own line); keep it `display:block`. Show one quantity per line, label and value together, with no "·" chains and no redundant second line.
12. **Alignment**: center the drawing on the element beside it and line up box edges.
13. **Canvas legends** sit in a corner (top left by default), stacked vertically, never in a row across the top over the drawing.
14. **Process-path plots** (p-V, T-S): each leg gets W and Q arrows crossing it, pointing into the shaded area for into the system and away for out, with LaTeX in/out subscripts; a zero W or Q shows no arrow and no "= 0".
15. **Prefer one merged visual lab** that condenses a family of relations (for example a thermodynamic square with Maxwell and cyclic chains) over several small checker labs, and remove a lab that another one makes redundant.
16. **A named formula the text only mentions in words** is written out as a numbered key equation (a suffix such as 7.6a avoids renumbering) and added to the Equation Sheet.
17. Check the alignment with screenshots before delivering.

### ResizeObserver Errors

Prevent the uncaught error "ResizeObserver loop completed with undelivered notifications" (it happens when a ResizeObserver callback resizes the observed element, or its child canvas, in the same frame):

1. **Every ResizeObserver callback defers its work to `requestAnimationFrame`**, cancelling any pending frame first: `let raf=0; new ResizeObserver(()=>{cancelAnimationFrame(raf); raf=requestAnimationFrame(fit);}).observe(el)`. Never resize synchronously inside the callback.
2. **Checks listen for window `error` events** whose message contains "ResizeObserver", because Playwright's `pageerror` does not catch them; zero such events on every page.

### Derivation and Process Labs

1. **Slide 3D figures become 3D labs**: when a lecture slide has a 3D geometric figure that a derivation rests on (a slanted flux cylinder, a solid angle and plane of collision), rebuild it as a rotatable, zoomable 3D lab with the same labels as the slide.
2. **Step-by-step derivation lab**: when an equation's derivation is asked for, pair the figure with a short stepper (Back, Next step, "Step k of n"). Each step has a one-line title, two or three plain sentences and at most one equation, and the picture adds the matching piece at each step. The steps end at the lecture's equation. All step text is in the page from the start and only shown or hidden, so the math is typeset once.
3. **Every cross-section or interaction model named in the lecture gets a visual**: a fan of trajectories for evenly spaced impact parameters, plus the resulting angular pattern, with the model selectable.
4. **Processes described only in words and equations** (inelastic collisions, capture) get an animated collision lab with energy bookkeeping bars showing where the energy goes.

### Animated Simulations

Particle and motion simulations (speeds, collisions, gases) must not glitch at high speed or temperature: reflect particles off walls with **mirror reflection** and **sub-step the motion** so a fast particle cannot jump through a wall, instead of clamping positions (clamping makes particles pile up on a wall). Check the simulation at the maximum speed and temperature sliders.

**Long-running animations stay smooth**: do not rewrite DOM or style attributes on every frame when the value has not changed (this causes lag after about 30 seconds). Cache the last value, update only on change, and keep per-frame work small.

### Looking at It

1. Every lab and example diagram of a new guide is **rendered and viewed** at 1360 and 390 (px), light and dark, at default values and with sliders at both extremes; a glitch found by eye is fixed on every guide of the same type.
2. Screenshots are taken after the math has finished rendering, not before.

## Math

1. **LaTeX** for all math and equations.
2. **No `/` for division**: use `\frac{}{}`.
3. **Vectors** always carry an arrow: `\vec{u}`, `\vec{F}`.
4. **Every equation is boxed**
   - black edge: regular equations
   - yellow edge: key equations, meaning final results of derivations and governing equations needed for exams (definitions are marked separately, see below)
   - **Four box styles** (importance and definition are independent; not every definition is key and not every key equation is a definition):
     - **yellow edge**: final results and governing equations to know for the exam (key equations), lemon yellow, light `#EFD200`, dark `#FFF159`, as a token on `:root`
     - **green edge**: a definition, written with \(\triangleq\); the left side is being named and nothing is derived (mint green, light `#2FA77A`, dark `#5BD6A8`)
     - **red edge**: a definition that is also a key equation
     - **black edge**: a regular equation
     These colors are confirmed.
     Suggested implementation: tokens `--mint` (`#2FA77A` light, `#5BD6A8` dark) and `--lemon` (`#EFD200` light, `#FFF159` dark), red is the existing accent; classes `.eqb.key` yellow, `.eqb.def` green, `.eqb.key.def` red, plain `.eqb` black; equation-number labels use a darker tone in light mode (`#7A6700` yellow, `#1C7F5B` green) so they stay readable on white.
   - **Existing \(\equiv\) used for definitions becomes \(\triangleq\)**; \(\equiv\) stays only for true identities (for example \(f \equiv 0\)).
   - **Definition symbol**: use \(\triangleq\) where an equation names or defines a quantity (for example \(m^{*} \triangleq \frac{m_{A}m_{B}}{m_{A}+m_{B}}\)), keep \(\equiv\) only for identities that hold for all values, and plain \(=\) for derived results; in a chained equation only the defining equals sign changes.
   - **One kind per box**: a box never mixes a definition with non-definition equations; split them into separate boxes, the new box taking the number with a "b" (for example 6.4 and 6.4b). The first kind in the box keeps the number and help button, the other part becomes "N.Nb" with id `eq-N-Nb`, and the Equation Sheet gets one row per box.
   - **The legend names every style** in the How to Use section as a bullet list, one line per style with the explanation in parentheses on the same line (no new line): "yellow edge (final results and governing equations to know for the exam)", "green edge (a definition, written with ≜; the left side is being named, nothing is derived)", "red edge (a definition that is also a key equation)", "black edge (a regular equation)". Every legend, tooltip or caption that names a color is updated whenever a color changes.
5. **Equation numbering** by section, e.g. (3.2), so text, errata, and quiz can reference them.
6. **Variable hover**: hovering any variable in an equation highlights it and shows its meaning and units. The top paragraph of a guide does **not** include a sentence explaining this (such as "Hover any variable in a boxed equation to see what it means, and hover the ? buttons for helper notes"); the hover features stay, only the sentence goes.
7. **Closed integrals use `\oint`**, never `\oiint` (or `\oiiint`): MathJax does not render them. For a closed surface integral write `\oint_{S}`.
8. **Braces on every subscript and superscript**: write `C_{n}H_{m}`, `C_{n}H_{2n+2}`, `x_{i}^{2}`, never `C_nH_m` or a bare `_` or `^` chained after another. KaTeX accepts the bare form but MathJax 3 fails with "Double subscripts" or "Double exponent".
9. **Check every formula with real MathJax 3** (the same version the page loads, not KaTeX alone) before delivering; any math error shown on the page is fixed on every chapter of the course.
10. **Wide math never makes the page scroll sideways.** Every page adds the CSS `mjx-container[display="true"]{overflow-x:auto;overflow-y:hidden;max-width:100%}` and a small script that runs after MathJax typesets, on every `details` toggle and on resize: any inline math (`\( \)`) wider than its block becomes its own block that scrolls sideways. The script sets styles with `style.setProperty(..., 'important')`, so a page rule like `mjx-container:not([display="true"]){overflow:visible!important}` cannot win, and it skips tables, svg, mind maps and `data-tip` helpers. Check: no page scrolls sideways at 390 px with all folds open.
11. **Red text in math is a failure, so scripts never glue TeX together.** MathJax prints an unknown macro as red text, not as an error node, so a check that only counts `mjx-merror` misses it. (a) When a script rewrites or joins TeX (stripping wrapper macros, concatenating strings, filling templates), keep a space or braces between a control word and a following letter: `\cdot\vr{dS}{d\vec S}` must never become `\cdotd\vec S`, and `2\pi\vr{r}{r}` never `2\pir`. (b) Before delivery, list every control word (backslash plus letters) in all math on the page, including script strings, JSON and folded sections, and fail on any that is not a known MathJax macro. (c) In the rendered check with real MathJax, open every fold and fail on red output as well as error nodes: any `mjx-merror`, any `[data-mjx-error]`, and any math node with `fill="red"` or `mathcolor="red"`.

## Units and Dimensions

1. **Units in parentheses**, e.g. (m), (kg).
2. **Multiplied units use a center dot**: (Pa·s), (N·m), (kg·m⁻³).
3. **Dimensions in square brackets**: [L] length, [T] time, [M] mass.
4. **One sign convention per course** for work and heat (and any other signed quantity), used on every page: guides, labs, examples, quizzes and homework or exam pages. State it once near the top (for example: \(W\) and \(Q\) positive into the system). A slide or textbook that uses the opposite sign gets an Errata or Convention row noting the difference, never a second convention inside the page.

## Text Style

1. **Headers and section titles** use APA title-case capitalization.
2. **All helper text is lowercase**: hover helper boxes, circled ? helper popups and tooltips. Exceptions keep their normal capitals: proper nouns and anything else English always capitalizes, such as names of people, titles, places, regions, days, months, holidays, languages, organizations, nationalities, brands and named laws or effects (Newton, Hall effect, NASA, Monday, English), plus acronyms, math symbols, element symbols and case-sensitive units.
3. **Bullet points** where they make content easier to understand: lists of conditions, properties, cases or steps, and dense multi-point paragraphs. Keep connected reasoning (derivations, explanations) as prose.
4. **Readable prose, no walls of paragraphs.** A paragraph of more than about 80 words, or two long paragraphs in a row, is restructured, and every fact, number and key term is kept. Pick the form that fits the content:
   - **Bullets**: open with a bold lead term, with sub-bullets for details. Use for descriptive text.
   - **Small mind map**: a root node with a connector spine to 2 to 5 child cards, each with a title, a short key phrase and bullets. Use for content that splits into categories or comparisons. Each card collapses on click, and a **Hide details** button collapses every card to its heading for self-testing.
   - **Interactive summary**: a tabbed panel, or a numbered stepper for sequences, with Prev/Next, a position counter, arrow-key navigation and a **Show all** toggle. Use for parallel items (cell types, hormones, a disease's cause, risk, diagnosis and treatment) and for multi-step processes.
   - Short flow strips (box → box) can show a pathway or lineage.
   - **A paragraph that leads into a list of factors, causes or conditions** is laid out in three parts: the intro sentence ends with a colon, the items follow as bullets, and the closing sentence is its own line at the same indent as the intro. Example: "Diffusion is the transport of a property (mass, momentum, energy) by random molecular motion. A molecule carries its properties until a collision ends that journey, so the rate of diffusion should depend on:" then the bullets "how far a molecule goes between collisions (mean free path)" and "how often collisions happen (collision frequency)", then, as a separate line at the intro's indent, "The hard-sphere model gives both." Applies to every course.
   - **Be concise**: lead with the point, cut restated context and hedges, and split lists into bullets.
   - Every panel shows when printed.
   - After restructuring, check automatically that no number or bold term from the original text is missing.
5. **Capitalization rules never change case-sensitive tokens.** Uppercase table headers, tags, pills and other labels (`text-transform: uppercase`) and the Title Case rule do not apply to element symbols (Li, Na, Ar) or units (eV, mN, s, m·s⁻¹, kW), which keep their exact case. Wrap the token in `<span class="nc">` with `.nc{text-transform:none}` placed after the main styles.
6. **US English spelling everywhere** on the page (text, labels, legends, helper text, quiz, alt text): color, gray, center, labeled, modeling, behavior, neighbor, analyze, memorize, memorizing, organization, meter and liter, never the British forms (colour, grey, centre, labelled, modelling, behaviour, neighbour, analyse, memorise, organisation, metre, litre). Proper names and quoted titles keep their own spelling. Before delivery, scan each page's visible text for the British forms and fix every hit.

## Quiz

1. **Conceptual multiple-choice questions only.**
2. **Based on the lecture slides.** Textbook material or textbook problems are used only when that content is worth a lot, and those questions are tagged *textbook*.
3. **Every slide-based subsection gets at least 1 question**, up to 3 depending on its importance and length. Textbook-only subsections get a question only under rule 2.
4. Instant feedback with a short explanation of the correct answer.
5. **Each question is labeled** with the subsection it tests.
6. **Hint button** on every question: reveals a nudge without giving the answer away.
7. **Check notes button** on every question: jumps to the subsection it tests, and a floating **Back to quiz question N** button returns to the question.
8. **Help use is recorded**
   - per question: "hint used" and "notes checked ×n" tags, marked "after answering" if used after the answer
   - results panel: answered, correct, correct with no help, hints used, notes checked
   - review list linking to subsections that were missed or needed help
   - saved in the browser so it survives reloads; a Reset button clears it
9. **Answer options are shuffled**, so the correct answer is spread evenly across positions (never mostly the same letter). Each question keeps a fixed order between visits, so saved answers and results still line up. Explanations and hints never refer to an option by its position ("option B").

### Three-Part Quiz Layout

The quiz section is three parts, in this order, and the page states the total time (about 18 minutes):

1. **Part 1, untimed conceptual quiz**: about 12 conceptual multiple-choice questions (about 8 minutes), one or two per core section, following all the Quiz rules above. Textbook extras are dropped.
2. **Part 2, speed round**: 90 seconds, with its own question bank of 13 to 14 items sharing **no question with Part 1**, 3 options each, auto-advance and a timer. Missed questions are reviewed at the end with the answer and the reason; misses come back first next time, and the best score is saved in the browser (`localStorage`, key per course and chapter, inside `try/catch`).
3. **Part 3, guided numerical practice**: two numerical problems per chapter in Guided mode, each with a **Why this one** line naming the homework or exam problem it mirrors (or the lecture example, if none).

For courses with no numerical content (for example language or humanities), Part 3 is dropped and the layout is two parts.

## Highlighter

1. **Select text, pick a color**: a small bar appears above any selection with four colors (yellow, green, pink, blue). Clicking an existing highlight lets you recolor it or remove it (✕).
2. **Highlights panel** (bottom left): every highlight in page order, labeled with its subsection or example; click to jump there (folded examples open); **Clear all** button.
3. **Works on** notes, definitions, tables, errata, examples, and whole equations (an equation is highlighted as one piece); a selection can span several paragraphs or list items.
4. **Not on** labs, interactive diagrams, the quiz, the mind map, or the table of contents.
5. **Saved in the browser, per guide**, and restored when the page is reopened. It turns on once the math has finished rendering, so positions are measured on the final page. Highlights in a paragraph whose wording changes in a later version are dropped; all others stay.
6. Highlights print in color; the highlighter controls are hidden when printing.

## Homework and Exam Pages

Applies to every course. The page types below are separate HTML files, built in the same visual style as the study guides (same colors, fonts, table of contents, dark mode and printing rules).

### Page Types and Naming

1. **Homework**: `<COURSE> Homework n Grades` (grade explanation) and `<COURSE> Homework n Helper` (before the due date).
2. **Exams**: `<COURSE> Midterm n Grades` or `<COURSE> Final Exam Grades` (grade explanation only, **no helper page for the graded exam**; a practice exam has its own Practice Helper and Practice Solutions pages), then `<COURSE> Midterm n Reflection`.
3. **Upcoming exams**: `<COURSE> Midterm n Preparation` and `<COURSE> Final Exam Preparation`, one per exam listed in the course.
4. **Naming convention** (full table in `hw_exam_pages_prompt.md`, File Naming): `<COURSECODE> Homework N Helper|Grades`, `<COURSECODE> Midterm N Grades|Reflection|Preparation|Practice Helper|Practice Solutions`, and the final exam as `<COURSECODE> Final Exam Grades|Reflection|Preparation|Practice Helper|Practice Solutions`; flat folder, no A/B suffixes.
5. Course and number are written without a space, as in the guide names (e.g. `PHYS101 Homework 1 Grades`).
6. **Delivery**: one zip per course; homework grade and helper pages go together.
7. **Cross-links**: every page links to the matching sections of the chapter notes and to its sibling pages (grades, reflection, preparation).

### Homework Helper Pages

1. **Before You Start: Lessons From Graded Work** lists only the lessons from earlier graded homework (and exams) that apply to the current homework’s content. Drop any lesson the problems cannot trigger (for example a sign-convention lesson when there is no heat or work), and reword the examples to the current problems.
2. The lessons are a compact checklist, one tick-box row per lesson (no tiles or cards), saved in the browser. Each lesson keeps its source tag (for example `HW1 P4a`); the lede says only applicable lessons are shown and which of them matter most, without numbering them.
3. The first homework of a course, with no graded work yet, has no such section.
   - Helpers carry no AI-policy box (the reader app shows it), and all helpers of a course share one format.
4. Each problem card has hints that reveal one step at a time, a “done” checkbox per part, and links to the matching chapter-note sections, worked examples and key equations.

### Compact and Folded

1. Compact spacing, sized for a phone-width study app.
2. **Every expandable block is folded by default** (score by part, what you wrote, why points were lost, correct solution, notes links, hints); everything opens when printing.
3. Tiles, tables and the part list stay open; only detail is folded.

### Grade Explanation Pages

1. **Header**: total score, one line on where the points went, and a scoreboard with one tile per problem (score and bar).
2. **One card per problem**, in this order:
   - score pill
   - score by part, one row per part: ✓ full, ◐ partial, ✗ none, with points earned out of the part maximum
   - grader comments, one numbered card each, quoting the grader and the place on the paper
   - what you wrote
   - why points were lost
   - correct solution (boxed equations, yellow edge for final results)
   - notes links to the matching chapter-note sections
   - takeaway
3. **Ending sections**: homework pages end with Patterns to Carry Forward and Notes on the Posted Solution; exam pages end with Notes on the Exam Statement. Class comparison and patterns for exams go on the Reflection page.
4. **Solutions**: use the posted solution when there is one. When there is none (exams), work out your own solution, check every number by computing it, and say so in the footer.
5. **Errors in the source** (posted solution, exam statement, tables) are listed in the notes section with the check that exposed them; they never change the grade shown.
6. **Per-part maxima** and grader marks come from the graded paper or the course software; when they disagree with your reading, the course software wins.

### Reflection Pages

1. **At a Glance** table: exam, score, class mean and spread, where I stand, each problem, homework versus exam.
2. **By Part** table: score, class mean, score versus mean, standard deviation, top score (students), what happened, with a bar chart of score minus mean per part.
3. **Where the points went, by cause** (misread term, unfinished numbers, missing link, reasoning), with points and share.
4. **The Pattern**.
5. **Predicted vs Actual**: compare the problems the exam actually asked with the predicted problems of the exam’s Preparation page, one row per predicted type: evidence, the actual problem, result (Hit, Partial, Miss) and exam points. Then list what the prediction missed (the angle on a known topic, reasoning versus computing, overweighted topics) and state whether the points were lost to surprise or to execution.
   - Also compare the **mock exam** of the Preparation page with the real exam, problem by problem and part by part: match (strong, partial, none), point weights per part, what the mock covered and what it missed. A mock should match the real point weights per part, not only the topics; fix the mock when the comparison shows a gap.
   - If the Preparation page was written after the exam, say its predictions and mock are not an independent test.
   - If no prediction was written before the exam, run a **backtest** from only what existed before it (earlier homework and lectures), say plainly that it is a backtest and not a real prediction, and never use the exam itself as evidence for the ranking.
   - End with the next exam’s predicted types in a table with empty “Actual problem” and “Result” columns, to be scored after that exam.
6. **Carried to the Next Exam**, a short pointer only. A Reflection is a record of one exam. Anything useful for the next exam goes into that exam's Preparation page instead: the fixes (a table of habit, rule on the exam, and the points it was worth, placed in the Preparation page's rules section), and the empty tables for scoring the next exam's predicted types and mock exam (a final section, "Score After the Exam"). Do not duplicate them in the Reflection.
5. **Provenance chips**: *stated* for numbers read from the course software or slides, *estimate* for anything inferred (percentile, a missing part's class mean). Never invent class statistics; missing cells show a dash and a note.
6. Merge the course software's own reflection when it is provided; keep its numbers and wording where they are right, and condense the rest.

### Preparation Pages

1. **Coverage map**: topic, links to the chapter notes, the homework it ties to, and a priority (High or Medium) marked as your ranking.
2. **Rules From the Last Exam** first, drawn from the reflection.
3. **Equation sheet**: every equation boxed with a yellow edge, grouped by chapter, each label linking to its derivation. Within each chapter group, equations are ordered red, then yellow, then green (key definitions, key results, definitions).
4. **Problem patterns**, folded: trigger, recipe, the trap that cost points, and a number to check yourself (computed, not remembered). The patterns come from an analysis of the past exams, practice exams and homework problems the course provides (rule 5), not from the notes alone.
5. **Past work analysis**: analyze every past exam, practice exam and homework problem in the covered material, and show the result in a table of problem types: where it appeared (exam, practice, homework and problem number), how often, the points at stake, and where points were lost. Say which sources were available; if there is no practice exam, say so and do not invent one.
6. **Predicted problems**: a ranked list of the problem types most likely to appear, each with the evidence for it (which past problems and homework it repeats, which lecture emphasis) and a likelihood marked as your judgment, not a fact. Include one or two lower-likelihood “wildcards”.
7. **Mock exam**: a full set of problems in the format of the real exam (same number of problems, point split, open-book rules and time), mixing the predicted types and using new numbers. Solutions are folded, worked with computed numbers, with the points per part and the trap each part tests. Constructed data is tagged *constructed*; slide or homework data is tagged by its source.
8. **Numbers to sanity-check** table, then a **conceptual self-test** (question visible, answer folded, link to the notes section).
9. **Study plan** as a checklist of sessions with suggested lengths, ending with a timed run of the mock exam; ticks saved in the browser only.
10. When the coverage or date is not listed, state the assumption in the header and say it needs updating.
11. Section order: Overview, Rules From the Last Exam, Coverage Map, Equation Sheet, Problem Patterns, Past Work Analysis, Predicted Problems, Mock Exam, Numbers to Sanity-Check, Self-Test, Study Plan.

## Layout Checks (Every Guide, Before Delivery)

1. **Short inline chips never split across lines**: legend samples (yellow edge / black edge / green edge / red edge), the ? button, type pills, quiz tags, example tags, equation numbers. Long labels (section names, source chips) are allowed to wrap.
2. **Header paragraphs share one width**, so there is no ragged empty block beside the legend.
3. **No sideways scrolling** at any width; wide content (tables, equations, the mind map) scrolls inside its own box.
4. **Only wide display equations may scroll horizontally, never inline math.** A CSS rule that sets overflow on math containers must target display equations only; inline math never gets a scroll bar . Checked by measuring every inline math element for a scroll width larger than its width.
5. **Math always renders at text size**, including inside diagrams, sliders and readouts: layout rules for drawings never apply to the math engine's own output. The check drops a test formula into every kind of container and fails if it renders oversized.
6. Checked automatically at 1360, 1100, 768 and 390 (px) wide, light and dark, with all examples unfolded. Any failure is fixed before the file is sent.
7. A formatting issue found on one page is fixed on every page of the same type, not just the one where it was noticed.
8. **Guided mode**: click through every step of every example with no page errors; no stray backslash before an apostrophe in any step text; the Worked-solution toggle shows the original solution; the progress bar never changes size.
9. **Measured, not assumed**, in the same run:
   - the mind-map root box: no equation wider than its box, a gap to the section boxes, no inner scrollbar
   - every control row in a lab: left inset at least 12 px
   - plain-text math in controls, readouts and labels: zero hits (see Interactive Tools)
   - literal `\(` or `\[` visible on the page: zero
   - math errors in labs and diagrams: zero. (1) A static scan of every script block for math spans containing `&lt;`, `&gt;`, `&amp;` or `<` before a letter. (2) A dynamic scan with MathJax really loaded that selects every option, moves every slider to both ends and presses every button in each lab and example diagram, then looks in readouts for `mjx-merror`, "Misplaced", raw `\(` or `\frac`, NaN and undefined. Cover every option of every select: a single option can hold the only error in a whole course.
   - a backslash directly before an apostrophe ("Sutherland\'s") in any rendered text, tutorial step, Guided step, quiz item, tooltip or other string content: zero (see the apostrophe rule in Guided Mode and Lab Tutorial)
   - largest jump between consecutive samples of every continuous trace (see Continuous Traces)
   - readouts: no cell's math sticks out of its box, measured with MathJax loaded, with all folds open
   - canvas labels: no two label boxes overlap, none overlaps an arrow tip, in the default state of every lab
   - plot legends: concise, fully visible and overlapping no curve or data at about 390 px and 1100 px wide, at default and extreme slider values
10. **Recompute and integrity scan before delivery**: recompute every example, guided practice and numeric quiz value with a script, and scan the guides for duplicate ids, broken links, equation number gaps, and citations of missing equations, examples or sections.
11. **Order of fixes**: after changing a shared style or script, rebuild every guide of the course and re-run all checks on all of them; send the zip only after that.

## Language Courses: Native Script

For a language course (for example Japanese), **every example, term, phrase and sentence in the target language shows its native script next to the romanization**: kanji where a native writer would use it, kana otherwise. This covers prose, bold terms, interlinear glosses, drills, quiz options, guided-example options and widget text.

Applies to any language with its own writing system (Japanese, Chinese, Korean and others). For Japanese, use kanji wherever a native writer would, and kana otherwise.

1. Bare particles and affixes quoted inside an explanation, and English, stay romanization-only, except in sections that are about those particles.
2. Keep a per-chapter map (romanization to native script) in the build source and add the script from it automatically, including in widgets at runtime; new romanization needs a new map line.
3. Run a coverage check that clicks every widget and lists unmapped romanization; only particles and English may remain.
4. Do not reconstruct native-script text for in-copyright literary quotations that the source gives only in romanization; leave those romanized.

## Keyword Underlines

In any paragraph or list item that is long (more than 2 sentences, or about 30 words or more), **underline the one to three keywords or short key phrases that carry the point**, so a skimming reader can catch them. The same applies inside "In short" boxes.

The same underline style is used on homework, exam prep, grades and reflection pages (see the hw/exam prompt), where prose is also kept concise: a paragraph, note box or table cell rarely passes about 35 words, and the underlines mark key rules, numbers to remember, the trap in each item and the verdict of a check.

1. **Markup**: `<u class="kw">phrase</u>`, CSS `u.kw{text-decoration:underline;text-decoration-thickness:1.5px;text-underline-offset:3px}`.
2. Underline phrases of 1 to 6 words, never a whole sentence, and never across math or another tag.
3. **Not in** quiz instructions, problem statements, numbered solution steps, errata or source notes: body explanation text only.
4. **Bold** stays for run-in titles and first-use terms; underline is only for the skim keywords.

## Content Beyond the Slides and Errors in Sources

1. **Guide content is lecture-focused.** Everything in the main flow comes from the lecture slides. Include extra material ("Beyond the lecture") **only when it is really necessary to help the reader understand the lecture content**; if the lecture is understandable without it, leave it out. When included, present it as **supplemental** (the gray callout or a closed "Beyond the lecture" fold below), never as part of the lecture's derivation, examples, quiz or equation sheet. Example: if a slide gives only \(\frac{1}{2}\epsilon_{0}E_{acc}^{2}\) for the electrostatic force and never mentions the momentum flux, the guide does not present momentum flux as lecture content.
2. **When content beyond the lecture is moved or deleted, update everything that rests on it in the same pass**: the quiz questions (Part 1 and the speed round), the guided practice problems (Part 3), and worked examples with their guided steps. Any question or step that tests or rests on the removed content is replaced with a slide-based one or cut. No reference to a deleted equation is left behind: equation sheet, "In short" boxes, mind map leaves, lab tutorial takeaways, errata links. **Check against the actual slide PDF before calling a guide lecture-focused.**
3. **Labs and example diagrams use only the quantities the lecture slides give**: the variables, parameters, sliders, readouts and plotted quantities in a lab or example diagram come from the slides' own equations and figures. A quantity the slides never use (for example a textbook-only flux or a derived variable) is not added to a lab or diagram, except as supplemental content under rule 1. Sliders, inputs, readouts, plotted curves and tutorial steps all come from the slides. When content is cut or folded as beyond the lecture, the lab and the example's interactive diagram are tailored in the same pass, so no control or readout rests on a relation the slides do not have. Example: if a slide gives only \(F_{A} = \frac{1}{2}\epsilon_{0}E_{acc}^{2}\) and never \(E = \frac{4}{3}\frac{V}{d}\), the lab and Example 2 take \(E_{acc}\) itself as the input (one slider and a probe showing the slide's integral building up), not voltage and gap, and the Child-Langmuir readouts are removed.
4. **Content added beyond the slides** (extra derivations, textbook material, clarifications) goes in a gray callout labeled **beyond the slides**, so slide content and additions are always distinguishable.
5. **A slide typo or a textbook error is never silently fixed.** The guide uses the correct form, and the error is recorded in the Errata section, grouped by source, with the check that exposed it.

## Sources

**Lecture slides are the main source for every course.** Textbooks are for supporting explanation and for cross-checking content (equations, numbers, notation), not the backbone of the guide.

| Course type | Main source | Supporting / cross-check |
|---|---|---|
| Lecture-based course | Lecture slides (and the user's notes, which may set the structure) | Course textbook(s), supplementary notes and tables the course provides |
| Textbook-only course | The textbook | Other references the user provides |

Any other course follows the same rule: slides first, then textbooks and course notes for cross-checks.
