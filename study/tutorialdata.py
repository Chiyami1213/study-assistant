"""The getting-started tutorial without any widget (moved out of `views/tutorial.py`, which imports it under the same names): the seven steps of the checklist, the entries of the guided tours,
what the student has done so far (counted from their own data) and the saved state of the tutorial."""
from core import crud, settings

# (key, title, what it is for, button label, short name for the chain)
STEPS = [
    ("courses", "Add Your Courses", "Courses hold your files, homework, exams and notes. Add the ones you take this term.", "Add a Course", "Courses"),
    ("term", "Set Up Your Term", "Enter the first and last day of classes, your wake-up time and your breaks. The planner counts your free time from them.", "Set Up the Term", "Term"),
    ("meetings", "Add Your Class Times", "Tell the Calendar when each class meets (Edit Schedule), so study sessions are planned around your classes.", "Add Class Times", "Class Times"),
    ("files", "Add Your Files", "Put slides, textbooks, homework and exams in the Library: one file, a zip or a whole folder. Your own files are only copied, never changed.", "Add Files", "Files"),
    ("guides", "Make Study Guides With AI", "Library > Import > Prompt for AI writes the prompt for Claude, ChatGPT or Gemini. Paste it in a chat with your slides, download the HTML guide it makes and import it here.", "Make a Prompt", "AI Guides"),
    ("tasks", "Add Your Tasks", "Task List > Import From Syllabus reads the homework and exams of your courses, and Import From Calendar brings in Canvas, Brightspace, Google Calendar or Shovel. Or add a task yourself.", "Open the Task List", "Tasks"),
    ("schedule", "Build Your Study Schedule", "Auto-Plan suggests study sessions for your free time, spread over the days before each deadline; you tick the ones you want on your calendar, and the cushion shows whether your work fits.", "Open the Calendar", "Schedule"),
]


# The guided tour: one entry for each thing it points at. `main`: the step of the chain it belongs to; `page` (and `cal_page`): where to be; `open`: the window to have open (courses_view,
# planner_ui, calendar_view and library_view ask `wants(name)`); `target`: what to point at (css:..., label:<text of a field>, button:<text>); `advance`: a count of `facts` that moves the tour on
# by itself when it grows.
TOUR = [
    dict(main=None, page="Home", target="", title="Welcome to Study Assistant", text="This short tour shows you where to click for the first things to do: add a course, set up your term, add your files, make study guides with AI and plan your study time. Use Next to go on, or Close Tutorial at any time."),
    dict(main="courses", page="Courses", target="css:.st-key-add_course_open button", title="Add a Course", text="Courses hold your files, homework, exams and notes. Click Add Course here (or press Next and it opens for you)."),
    dict(main="courses", page="Courses", open="add_course", target="label:Name", title="The Name", text="Type the name of the course, for example Linear Algebra."),
    dict(main="courses", page="Courses", open="add_course", target="label:Course Number", title="The Course Number", text="Type its number, for example MATH 101. A self-study course does not need one."),
    dict(main="courses", page="Courses", open="add_course", target="button:Add Course", advance="courses", title="Save the Course", text="Click Add Course. The tour goes on by itself when the course is saved (or press Next to skip this)."),
    dict(main="term", page="Calendar", cal_page="Calendar", target="css:.st-key-cal_term", title="Your Terms", text="This list switches the term the Calendar shows; its last entry, Manage Terms, adds and changes terms. Press Next and the window to add a term opens."),
    dict(main="term", page="Calendar", cal_page="Calendar", open="new_term", target="label:Classes Start", title="The Dates", text="Enter the first day of classes, the last day of classes and the end of the exam period."),
    dict(main="term", page="Calendar", cal_page="Calendar", open="new_term", target="label:Wake-Up Time", title="Wake-Up Time and Bedtime", text="Study sessions are planned only between these two times, on every day of the term."),
    dict(main="term", page="Calendar", cal_page="Calendar", open="new_term", target="button:Add Term", advance="terms", title="Save the Term", text="Click Add Term. The tour goes on by itself when it is saved."),
    dict(main="meetings", page="Calendar", cal_page="Calendar", target="css:.st-key-edit_schedule_open button", title="Edit Schedule", text="This is where the weekly class times are added. Press Next and the window opens."),
    dict(main="meetings", page="Calendar", cal_page="Calendar", open="schedule", target="label:Course", title="Choose the Course", text="Choose the course this class time is for. (You need an active course first.)"),
    dict(main="meetings", page="Calendar", cal_page="Calendar", open="schedule", target="label:Days", title="Days and Times", text="Pick the days the class meets, then its start and end time and, if you like, the room."),
    dict(main="meetings", page="Calendar", cal_page="Calendar", open="schedule", target="button:Add Class Time", advance="meetings", title="Save the Class Time", text="Click Add Class Time. The Calendar will plan your study around it."),
    dict(main="files", page="Library", target="css:.st-key-lib_import_box button", title="The Import Menu", text="Everything you bring into the Library goes through Import: Add Files (one file, many, or a zip), or Update From Folder (it reads a folder of your files; a file the Library has already is replaced or kept, as you choose), or Remove Files for many at once. Your originals are never changed."),
    dict(main="files", page="Library", open="add_file", target="label:Files", title="Add Files", text="Choose a PDF or an HTML page (or several, or a zip): slides, a textbook, homework, an exam or a note. The app guesses its type and title; check them and add the file."),
    dict(main="guides", page="Library", open="prompt", target="label:AI Assistant", title="Make a Prompt for Your AI", text="Choose the AI assistant you use: Claude, ChatGPT or Gemini. Only the way the finished page is handed over differs."),
    dict(main="guides", page="Library", open="prompt", target="label:Page", title="What to Make", text="Choose a study guide, a homework helper, a grade explanation, or an exam reflection or preparation page, then its number."),
    dict(main="guides", page="Library", open="prompt", target="css:[data-testid=stDialog] [data-testid=stCode]", title="Copy the Prompt", text="Copy this prompt into a chat with your AI together with your slides. Download the HTML page it makes and import it with Add a File."),
    dict(main="tasks", page="Calendar", cal_page="Task List", target="css:.st-key-tk_import_open button", title="Import From Syllabus", text="Reads the homework and exams of your courses (their course pages and syllabus files) and adds them as tasks for you to check."),
    dict(main="tasks", page="Calendar", cal_page="Task List", target="css:.st-key-tk_cal_open button", title="Import From Calendar", text="Paste the private calendar link of Canvas, Brightspace, Google Calendar or Shovel, or import an .ics file; the tasks and events stay up to date."),
    dict(main="schedule", page="Calendar", cal_page="Calendar", target="css:.st-key-cal_autoplan button", title="Auto-Plan", text="Click Auto-Plan and it suggests study sessions in your free time before each deadline. Tick the box at the bottom right of a session to add it to your calendar. The banner warns you when work does not fit."),
    dict(main="done", page="Quiz", target="", title="Quiz Yourself", text="The Quiz page quizzes you on your study guides: up to four quizzes a chapter, and View opens the finished attempts of each one. On a course's Exams tab, Edit an exam to set what it covers (Fill From Preparation reads its preparation page): the exam then shows how ready you are, and Auto-Plan plans its study time from it."),
    dict(main="done", page="Note Reader", target="", title="Read With the Sources", text="The Note Reader shows a study guide next to its slides or textbook. Hold Shift and click an equation in the guide: its lecture slide or textbook page opens in a window at the right, with a box around the equation. A slide number in the guide opens that slide."),
    dict(main="done", page="Home", target="", title="You Are Ready", text="That is everything to get started. Home shows what is due, the exam countdown and, for each exam, how far your review has come (Exam Preparation, colored from red to green), next to your homework progress. You can start this tour again from Home any time."),
]


# The tour of one new course (offered when a course is added, and from the course page): the syllabus (the overview page is built from it), the course's files (homework, exams, resources) and the
# pages an AI writes for it (helpers, grade explanations). Same engine and same entries as TOUR; `tab` is the tab of the course page to have open.
COURSE_STEPS = [
    ("syllabus", "Add the Syllabus", "The syllabus pdf is read: what each part of the grade is worth, the letter-grade cutoffs, the instructor and the outline. The Overview page is built from it.", "Add the Syllabus", "Syllabus"),
    ("files", "Bring In the Course Files", "Update Files reads the folder where you keep this course's homework, exams, notes and readings, and imports the new ones with their type guessed from the name.", "Import the Files", "Files"),
    ("helpers", "Make Helpers and Grade Pages", "Prompt for AI writes the prompt that has your own AI make a homework helper, a grade explanation or an exam page for this course.", "Make a Prompt", "AI Pages"),
    ("exams", "Set Up the Exams", "Edit an exam to say what it covers (or fill it from its preparation page); its review progress, its equation sheet and Auto-Plan follow from it.", "Open the Exams", "Exams"),
    ("quiz", "Quiz Yourself", "Each study guide has up to four quizzes; their scores show how ready you are for each exam.", "Open the Quiz", "Quiz"),
]


COURSE_TOUR = [
    dict(main="syllabus", page="Courses", tab="Overview", target='css:[class*="st-key-syl_add_"] button', title="Add the Syllabus", text="Add Syllabus reads the syllabus pdf of the course: what each part of the grade is worth, the letter-grade cutoffs, the instructor, and the topic list the outline is built from. Press Next and the window opens."),
    dict(main="syllabus", page="Courses", tab="Overview", open="add_syllabus", target="label:Syllabus", title="Choose the Syllabus", text="Choose the syllabus pdf of this course. Your file is only copied into the Library; the original is never changed."),
    dict(main="syllabus", page="Courses", tab="Overview", open="add_syllabus", target="button:Add and Read", advance="syllabi", title="Add and Read", text="Click Add and Read. The tour goes on by itself when the syllabus is added (or press Next to skip this)."),
    dict(main="syllabus", page="Courses", tab="Overview", target='css:[class*="st-key-syl_edit_"] button', title="Check What Was Read", text="The Overview now shows the grading, the letter grades and the instructor. Nothing is final: Edit Syllabus changes anything that was read wrongly, and the Outline tab builds the course outline from the syllabus topics."),
    dict(main="files", page="Courses", tab="Overview", target="css:.st-key-course_update_files button", title="Bring In the Course Files", text="Update Files reads the folder where you keep this course's files and lists the new and the changed ones. Press Next and the window opens."),
    dict(main="files", page="Courses", tab="Overview", open="course_folder", target="button:Choose Folder", title="Choose the Folder", text="Choose the folder of this course (or one that holds it): the homework, the exams, the solutions, the notes and any readings. The app only reads it; your files there are never changed."),
    dict(main="files", page="Courses", tab="Overview", open="course_folder", target="css:[data-testid=stDialog]", title="Check the List", text="Every pdf and html file is listed with a type guessed from its name (Homework, Homework Solution, Exam, Textbook ...), a title, the lecture or homework number and the course. Change what is wrong, untick what you do not want, and use Select All or Deselect All."),
    dict(main="files", page="Courses", tab="Overview", open="course_folder", target="css:.st-key-imp_go button", advance="books", title="Import", text="Click Import. Homework and exams then show on the course page and on Home, and a helper or a grade page is paired with its homework by its file name."),
    dict(main="helpers", page="Library", open="prompt", target="label:Course", title="Pick the Course", text="Prompt for AI makes the prompt your own AI assistant (Claude, ChatGPT or Gemini) needs to write a page for this course in the format this app reads. Choose the course here."),
    dict(main="helpers", page="Library", open="prompt", target="label:Page", title="Which Page", text="A Homework Helper is for before the due date, a Grade Explanation for after grading, and there are Exam Reflection and Exam Preparation pages. Choose the page and its number or exam; a Study Guide is made from your slides."),
    dict(main="helpers", page="Library", open="prompt", target="css:[data-testid=stDialog] [data-testid=stCode]", title="Paste It in Your AI Chat", text="Copy the prompt into a chat with your AI and attach the files listed above the box (the homework pdf, the graded paper, your notes ...). Download the page it makes and import it with Library > Import > Add Files: the app pairs it with its homework or exam by the file name."),
    dict(main="exams", page="Courses", tab="Exams", target="", title="Set What Each Exam Covers", text="Edit on an exam opens its window: the grade, notes of your own and What It Covers: the homework, the study guides (Ch 3.1, Lec 5 ...) and the lecture slides it covers, in lists to tick. Fill From Preparation ticks them for you from the coverage map of the exam's preparation page."),
    dict(main="exams", page="Courses", tab="Exams", target="", title="Review Progress", text="Once its scope is set, an upcoming exam shows how far your review has come: the study guide quizzes taken, a bar from Not Started to Ready, and the chapters to review first. Home shows the same for every exam of its countdown, under Exam Preparation, and Auto-Plan uses the same quizzes to plan the exam's study time and what each session reviews."),
    dict(main="exams", page="Courses", tab="Exams", target="", title="Equation Sheets", text="Choose Notes opens the list of notes with an equation sheet, with the exam's scope ticked to start with. Build Sheet puts their equations on one printable page, each in the box its study guide gives it: red key definitions, yellow key results, green definitions."),
    dict(main="quiz", page="Quiz", target="", title="Quiz Yourself", text="The Quiz page lists the course's study guides; a chapter in parts is one box with a box for each part. Each guide has up to four quizzes (conceptual questions, a speed round, guided practice, a closed-book round). View opens the finished attempts of one quiz, and the trash can clears them. The Overview's Understanding shows every score."),
    dict(main="done", page="Courses", tab="Overview", target="", title="The Course Is Set Up", text="The syllabus, the files and the AI pages are in. The Overview shows what is coming up and your grades, the Homework and Exams tabs hold the papers with their helpers, grade explanations, review progress and equation sheets, and the Quiz page quizzes you on the notes. You can start this tour again from the course page."),
]


def facts():
    """What the student has done so far, counted from their own data."""
    from planner import session_store, task_store
    books = crud.list_books()
    return {"courses": len(crud.list_courses(section=None)), "terms": len(settings.list_terms()) + (1 if settings.semester_set() and not settings.list_terms() else 0),
            "meetings": len(crud.list_meetings()), "books": len(books), "syllabi": sum(1 for b in books if b["kind"] == "Syllabus"),
            "guides": sum(1 for b in books if b["kind"] in ("Notes", "Lecture Notes") and str(b["pdf_path"]).lower().endswith((".html", ".htm"))),
            "tasks": len(task_store.list_tasks()), "sessions": len(session_store.list_sessions())}


def done_flags(f):
    """{step key: done} from the counts of `facts`."""
    return {"courses": f["courses"] > 0, "term": f["terms"] > 0, "meetings": f["meetings"] > 0, "files": f["books"] > 0, "guides": f["guides"] > 0, "tasks": f["tasks"] > 0, "schedule": f["sessions"] > 0}


def ensure_state():
    """The first time: a student with no course is new (the tutorial starts); one who already has data is not (it stays off). Returns the state."""
    state = settings.get_tutorial()
    if state is None:
        settings.set_tutorial(mode="active" if not crud.list_courses(section=None) else "dismissed", welcomed=False)
        state = settings.get_tutorial()
    return state
