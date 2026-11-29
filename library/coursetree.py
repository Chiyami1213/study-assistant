"""The Courses page as a tree of knowledge (Courses > All > Tree): every course is a leaf on a branch, and similar fields grow from the same branch.

Levels, like the levels of the tree of life: Domain (Engineering, Natural Sciences, ...) > Field (Aerospace Engineering, Physics, ...) > Topic (Fluids and Aerodynamics,
Propulsion and Energy, ...) > Course. The field comes from the course's category when it has one, else from the letters of its course number (AE, PHYS, MATH ...); the topic from
words in its name. `build_tree` and `layout` are pure; the native tree page (`qtui/pages/tree_page.py`) draws them."""
import math
import re


# letters of a course number -> field; a category the student typed is matched by the words in FIELD_WORDS
PREFIX_FIELD = {"AE": "Aerospace Engineering", "AAE": "Aerospace Engineering", "AERO": "Aerospace Engineering", "ASE": "Aerospace Engineering", "MAE": "Mechanical Engineering",
                "ME": "Mechanical Engineering", "NUCL": "Nuclear Engineering", "NRE": "Nuclear Engineering", "ECE": "Electrical and Computer Engineering",
                "EE": "Electrical and Computer Engineering", "CE": "Civil Engineering", "CHE": "Chemical Engineering", "CS": "Computer Science", "CSE": "Computer Science",
                "COMP": "Computer Science", "PHYS": "Physics", "PHY": "Physics", "CHEM": "Chemistry", "BIOL": "Biology", "MATH": "Mathematics", "MA": "Mathematics",
                "STAT": "Statistics", "ISYE": "Industrial Engineering", "ECON": "Economics", "ENGL": "Humanities", "HIST": "Humanities", "PHIL": "Humanities"}
FIELD_WORDS = (("aero", "Aerospace Engineering"), ("mechanical", "Mechanical Engineering"), ("nuclear", "Nuclear Engineering"), ("electr", "Electrical and Computer Engineering"),
               ("civil", "Civil Engineering"), ("chemical", "Chemical Engineering"), ("computer", "Computer Science"), ("physics", "Physics"), ("chem", "Chemistry"),
               ("bio", "Biology"), ("math", "Mathematics"), ("stat", "Statistics"), ("econ", "Economics"), ("human", "Humanities"))
FIELD_DOMAIN = {"Aerospace Engineering": "Engineering", "Mechanical Engineering": "Engineering", "Nuclear Engineering": "Engineering", "Electrical and Computer Engineering": "Engineering",
                "Civil Engineering": "Engineering", "Chemical Engineering": "Engineering", "Industrial Engineering": "Engineering", "Physics": "Natural Sciences",
                "Chemistry": "Natural Sciences", "Biology": "Natural Sciences", "Mathematics": "Mathematics and Computing", "Statistics": "Mathematics and Computing",
                "Computer Science": "Mathematics and Computing", "Economics": "Humanities and Social Sciences", "Humanities": "Humanities and Social Sciences"}
# a course without a course number (self-study) is placed by the words in its name
NAME_FIELDS = ((("anatom", "physiolog", "biolog", "genetic", "neuro", "medic", "cell "), "Biology"), (("chem", "pyro", "molecul"), "Chemistry"),
               (("econom", "financ", "accounting", "market"), "Economics"), (("calculus", "algebra", "statistic", "probab", "geometry", "topology", "math"), "Mathematics"),
               (("music", "tonal", "piano", "guitar", "violin", "harmony", "singing", "choir", "drum"), "Music"), (("quantum", "physics", "relativity", "optics", "thermodynamic"), "Physics"),
               (("orbit", "rocket", "aerodynam", "propulsion", "flight", "aerospace", "aircraft", "spacecraft"), "Aerospace Engineering"),
               (("program", "python", "algorithm", "computer", "software", "machine learning", "data science", "coding"), "Computer Science"),
               (("language", "japanese", "english", "spanish", "chinese", "french", "history", "philosoph", "psycholog", "literature", "writing"), "Humanities"))
FIELD_DOMAIN["Music"] = "Humanities and Social Sciences"
SELF_STUDY, OTHER_DOMAIN, OTHER_FIELD, GENERAL = "Self-Study", "Other Subjects", "Other", "General"

# topics inside a field, by words in the course name (the first group that matches wins)
TOPICS = (("Space and Orbits", ("orbit", "space", "astrodynamic", "satellite", "spacecraft", "planetary", "launch")),
          ("Fluids and Aerodynamics", ("fluid", "aerodynamic", "viscous", "boundary", "gas dynamic", "compressible", "hydrodynamic", "flow")),
          ("Propulsion and Energy", ("propulsion", "rocket", "engine", "combustion", "thermo", "heat", "energy", "kinetics", "plasma", "power")),
          ("Structures and Materials", ("structur", "material", "stress", "solid", "composite", "elastic")),
          ("Dynamics and Control", ("control", "dynamics", "vibration", "stability", "flight", "navigation", "guidance", "robot")),
          ("Quantum and Modern Physics", ("quantum", "relativity", "atomic", "nuclear", "particle", "optics", "electromagnet")),
          ("Mathematics and Methods", ("calculus", "differential", "linear algebra", "equation", "numerical", "statistic", "probability", "analysis", "optimization")),
          ("Computing and Data", ("comput", "program", "data", "algorithm", "software", "machine learning", "signal")),
          ("Design and Systems", ("design", "systems", "introduction", "intro ", "project", "laboratory", "lab ")))


def field_of(course):
    """The field of a course: its category when that names a known field (or else the category itself), else the field of its course number, else Self-Study / Other."""
    category = (course.get("category") or "").strip()
    if category:
        low = category.lower()
        for word, field in FIELD_WORDS:
            if word in low:
                return field
        return category
    code = (course.get("code") or "").strip()
    if not code:
        name = f" {(course.get('name') or '').lower()} "
        for words, field in NAME_FIELDS:
            if any(w in name for w in words):
                return field
        return SELF_STUDY
    letters = re.match(r"[A-Za-z]+", code)
    return PREFIX_FIELD.get(letters.group().upper(), letters.group().upper()) if letters else OTHER_FIELD


def domain_of(field):
    return FIELD_DOMAIN.get(field, SELF_STUDY if field == SELF_STUDY else OTHER_DOMAIN)


def topic_of(course):
    name = f" {(course.get('name') or '').lower()} "
    for topic, words in TOPICS:
        if any(w in name for w in words):
            return topic
    return GENERAL


def build_tree(courses):
    """[(domain, [(field, [(topic, [course])])])] with the domains, fields and topics in alphabetical order (Self-Study and the unnamed ones last), and the courses by number."""
    tree = {}
    for c in courses:
        field = field_of(c)
        tree.setdefault(domain_of(field), {}).setdefault(field, {}).setdefault(topic_of(c) if field != SELF_STUDY else GENERAL, []).append(c)   # (self-study only when no field fits)
    last = lambda name: (name in (SELF_STUDY, OTHER_DOMAIN, OTHER_FIELD, GENERAL), name.lower())
    out = []
    for domain in sorted(tree, key=last):
        fields = []
        for field in sorted(tree[domain], key=last):
            topics = [(t, sorted(cs, key=lambda c: ((c.get("code") or c.get("name") or "").lower(), c["id"]))) for t, cs in sorted(tree[domain][field].items(), key=lambda kv: last(kv[0]))]
            fields.append((field, topics))
        out.append((domain, fields))
    return out


def count(node_children):
    return sum(len(cs) for _, cs in node_children)


def _hue(i, n):
    """The colors of the domains run around the color wheel, like the levels of the tree of life."""
    return round(210 + 300 * i / max(1, n)) % 360


# ---------------------------------------------------------------- the mind map: a bubble in the middle, bubbles for the branches around it, and a white bubble for each course
RADII = {0: 112, 1: 96, 2: 82, 3: 70, 4: 60}            # center, domain, field, topic, course
MIN_WEIGHT = {1: 3.4, 2: 3.0, 3: 2.5}
STRETCH = 1.15                                          # how much wider than tall the map is drawn (a fan that opens upward is already wide)                    # room a branch takes on its ring, in courses (so a branch with one course is not squeezed)


def _lines(text, width, limit=3):
    """Break a label into lines of about `width` characters (a long word stays whole; the last line ends with ... when the text is too long for 3 lines)."""
    words, out, cur = (text or "").split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        out.append(cur)
    if len(out) > limit:
        out = out[:limit]
        out[-1] = out[-1][:max(1, width - 3)] + "..."
    return out


def layout(courses):
    """The mind map as a list of nodes, each {id, parent, level, label, x, y, r, hue, course, kids} with the center at (0, 0), and its half width and height. Branches share the circle by
    how many courses they hold; the outer ring is as far out as the courses need (one course takes a fixed arc of it)."""
    tree = build_tree(courses)
    nodes = []
    counter = [0]

    def make(level, parent, label, **extra):
        counter[0] += 1
        node = {"id": f"n{counter[0]}", "parent": parent, "level": level, "label": label, "kids": 0, "weight": 1.0, **extra}
        nodes.append(node)
        return node

    root = make(0, None, "All Disciplines", count=len(courses))

    def build(level, parent_node, items, hue_base):
        """The children of a node as [(node, [their children])] and the room they need."""
        total = 0.0
        out = []
        for i, item in enumerate(items):
            hue = _hue(i, len(items)) if level == 1 else (hue_base + 7 * i) % 360
            if level == 4:
                node = make(4, parent_node["id"], item.get("code") or item.get("name") or "Course", course=item, hue=hue_base)
                out.append((node, []))
                total += 1.0
                continue
            label, children = item
            if level == 3:
                node = make(3, parent_node["id"], label, hue=hue, count=len(children))
                sub, w = build(4, node, children, hue)
            elif level == 2:
                node = make(2, parent_node["id"], label, hue=hue, count=count(children))
                if len(children) == 1 and children[0][0] == GENERAL:         # a field with only the unnamed topic: its courses hang on the field itself (no "General" bubble)
                    sub, w = build(4, node, children[0][1], hue)
                else:
                    sub, w = build(3, node, children, hue)
            else:
                node = make(1, parent_node["id"], label, hue=hue, count=sum(count(t) for _, t in children))
                sub, w = build(2, node, children, hue)
            node["kids"] = len(sub)
            node["weight"] = max(w, MIN_WEIGHT[level])
            total += node["weight"]
            out.append((node, sub))
        return out, total

    top, total = build(1, root, tree, 210)
    root["kids"] = len(top)
    unit = 2 * RADII[4] + 12
    base4 = max(980.0, max(1.0, total) * unit * 1.12 / math.pi)              # the courses share a half circle (the tree grows upward from its root)

    def shares(weights, span, min_share):
        """Angles for siblings: proportional to their weights, none below min_share (water-filling); None when they cannot all fit in the span."""
        n = len(weights)
        if n * min_share > span:
            return None
        fixed = set()
        out = [0.0] * n
        while True:
            free = [i for i in range(n) if i not in fixed]
            room = span - sum(out[i] for i in fixed)
            whole = sum(weights[i] for i in free) or 1.0
            low = [i for i in free if room * weights[i] / whole < min_share]
            if not low:
                for i in free:
                    out[i] = room * weights[i] / whole
                return out
            for i in low:
                out[i] = min_share
                fixed.add(i)

    def place(entries, a0, a1, level, rings):
        """Put the siblings on their ring inside the arc a0..a1; False when they do not fit there (the rings are then moved outward)."""
        radius = RADII[entries[0][0]["level"]]                              # a course keeps its own size, also on the ring next to its field
        angles = shares([e[0]["weight"] for e in entries], a1 - a0, (2 * radius + 30) / rings[level])
        if angles is None:
            return False
        angle = a0
        for (node, sub), share in zip(entries, angles):
            mid = angle + share / 2
            node["x"], node["y"], node["r"] = rings[level] * math.cos(mid), rings[level] * math.sin(mid), radius
            if sub and not place(sub, angle, angle + share, level + 1, rings):
                return False
            angle += share
        return True

    for extra in range(0, 4000, 40):                                  # the rings move outward until every bubble has room
        ring4 = base4 + extra
        rings = {1: max(ring4 - 680, RADII[0] + RADII[1] + 90), 2: ring4 - 400, 3: ring4 - 200, 4: ring4}
        if place(top, -math.pi, 0.0, 1, rings):                       # from the left, over the top, to the right: the root is at the bottom, the branches stem upward
            break
    root.update(x=0.0, y=0.0, r=RADII[0], hue=210)
    for n in nodes:
        n["x"] *= STRETCH                                                    # a window is wider than tall: the rings become ellipses, the bubbles stay circles (and move apart, never closer)
    low, high = min(n["y"] - n["r"] for n in nodes), max(n["y"] + n["r"] for n in nodes)
    mid = (low + high) / 2
    for n in nodes:
        n["y"] -= mid                                                        # the map is centered in its box; the root ends up at the bottom
    where = {n["id"]: (n["x"], n["y"]) for n in nodes}
    for n in nodes:
        n["px"], n["py"] = where.get(n["parent"], (0.0, 0.0))
    return nodes, (max(abs(n["x"]) + n["r"] for n in nodes) + 30, max(abs(n["y"]) + n["r"] for n in nodes) + 30)


def border_line(dx, dy, r_from, r_to):
    """The two ends (x1, y1, x2, y2) of the line from a bubble to its parent at (dx, dy), pulled back to the borders of both circles; None when the circles touch."""
    length = math.hypot(dx, dy)
    if length <= r_from + r_to + 1:
        return None
    ux, uy = dx / length, dy / length
    return ux * r_from, uy * r_from, dx - ux * r_to, dy - uy * r_to
