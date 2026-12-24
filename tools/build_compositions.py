#!/usr/bin/env python3
"""Build the Compositions section from a snapshot of the Akhar composition studies.

    python3 tools/build_compositions.py SNAPSHOT.sqlite [--only ID ...] [--text REFERENCE.sqlite]

SNAPSHOT is an "Akhar Composition Veechaar" database. It is opened read-only, never changed and never
copied into this folder. For each composition the study the snapshot shows first is built, when it is a
study in words alone: one saved in the reader ("Reader"), a short study ("Akhar study") or a note
("Veechaar"). A composition whose first study is an illustrated one ("GMSP") is left out and counted:
those rest on other translations and on pictures the snapshot does not hold.

A study becomes an inquiry path under c/<composition id>/, one page per section of the study, in the
study's own order and its own words:

  * a line of Gurbani standing on its own becomes a verse block, checked against the snapshot's text
    (or against REFERENCE, a database with a source_rows table, for lines the snapshot does not hold);
  * a line such as "ਮਃ ੫ · Ang 318 · Second Salok with Pauri ੩" becomes the caption of the verse beside it,
    cited as "SGGS Ang 318";
  * a section that closes on a question hands that closing paragraph to the page's pause box; nothing is
    written for a page that asks none;
  * "Q122" (a question's place in the queue) becomes a link to that question's pages here, under the
    number this site gives it (studies/maps/queue.json, written by build_studies.py); "(reader r16716)"
    becomes a link to that composition's pages here;
  * a sentence that names the working reader or its catalogue is left out, and counted in the summary
    (--trim-report FILE lists them; keep that file out of this folder);
  * a closing "Study status" section is not a page: what is left of it stands on the last page.

A short study gives the whole composition first and then a title and a paragraph for each part. Each
part is a page. Its copy of the text is checked against the snapshot's and not shown twice: the fold
holds the composition. Where a title names its lines ("Rahao", "Verse 2", "3 · ...", "Salok 1",
"Pauri 14"), those lines are set at the head of the page from the snapshot's text, by the composition's
own Rahao and verse marks. A status line naming how a study was drafted is left out.

Two things are added to a study, and said to be added: above each page the whole composition can be
opened, with the lines that page reads marked; and a study of many parts (Jap) gets a contents list on
the page before its first part, with the whole composition folded on that page and on page 1 only.
The lines set at the head of a short study's pages are the third addition.

Writes c/<id>/<n>.html, assets/lib-compositions.js and assets/lib-clinks.js (the few links from
composition studies to question pages, which is all a question page needs). --only builds the named compositions and leaves
the others out of the index.
"""
import argparse
import hashlib
import html
import json
import pathlib
import re
import sqlite3
import urllib.parse

import housestyle

ROOT = pathlib.Path(__file__).resolve().parent.parent
GUR = "\u0A00-\u0A7F\u200c\u200d"
GLINE_RE = re.compile(rf"[{GUR} ॥]+")
LOC_RE = re.compile(r"(?P<head>.+?) · Ang (?P<ang>\d+(?:\s*[–-]\s*\d+)?)(?: · (?P<tail>.+))?")
TERM_RE = re.compile(rf"(?P<g>[{GUR}][{GUR} ]*(?:(?: and | or |, )[{GUR}][{GUR} ]*)*) · (?P<e>.+)", re.S)
INLINE_RE = re.compile(r"\*\*(.+?)\*\*|(?<![*\w])\*(?!\s)([^*]+?)(?<!\s)\*(?![*\w])|\bQ(\d{1,4})\b|\[([^\]]+)\]\((https?://[^)\s]+)\)")
GLOSS_H = re.compile(r"glossary|living words", re.I)
STATUS_H = re.compile(r"study status", re.I)
BOLD_TERM_RE = re.compile(r"\*\*(?P<g>[^*]+)\*\*\s*(?:[\u2012-\u2015-]\s*)?(?P<e>.+)", re.S)
ANG_TAIL_RE = re.compile(r"\s+·\s+Ang (\d+(?:\s*[\u2013-]\s*\d+)?)\s*$")
ANG_PIECE_RE = re.compile(r"Ang (\d+(?:\s*[\u2013-]\s*\d+)?)\.?")
# words that point at the working reader rather than at the Bani; a sentence holding one is left out
WORK_RE = re.compile(r"\bReader heading\b|\breader[\u2019']s page\b|\breader source\b|\bcatalogue[\u2019']s\b|\bas catalogued\b"
                     r"|\bcatalogue heading\b|\bpinned\b|\bAI-authored\b|\bhuman review\b|\bThe queue\b", re.I)
AT_ROW_RE = re.compile(r"\s+at row \d{3,}")                              # a place in the working reader, inside a sentence that stays
ROWS_RE = re.compile(r",?\s+rows (\d{3,})\s*[\u2013-]\s*(\d{3,})")          # the same in a title; it also says which lines are meant
SOURCES = ("Reader", "Akhar study", "Veechaar")                          # studies in words alone
SRC_LINE_RE = re.compile(r"Ang \d+\s+(.*)")
ANG_NOTE_RE = re.compile(r"\s*\(ਅੰਗ [੦-੯\u2013-]+\)\s*$")
MARK_RE = re.compile(r"॥\s*([੦-੯]+)\s*॥")
SOURCE_H = re.compile(r"complete source", re.I)
ORDINALS = {"first": 0, "second": 1, "third": 2, "fourth": 3, "opening": 0, "final": -1}
DEFAULT_STATUS = "Provisional reading: still open to correction"
READER_ID_RE = re.compile(r"\s*\(reader (r\d+)\)")
SENT_RE = re.compile(r"(?<=[.?!])\s+(?=[A-Z\u0A00-\u0A7F\u201c\"(])")
FONTS = ("https://fonts.googleapis.com/css2?family=Literata:ital,opsz,wght@0,7..72,400..700;1,7..72,400..600"
         "&family=Noto+Serif+Gurmukhi:wght@400..700&family=Tiro+Gurmukhi&display=swap")
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
OPEN_LINES = 30       # a composition this short stands open above page 1
LONG_LINES = 80       # a composition longer than this is folded on page 1 and the contents page only
LIFT_MAX = 280        # a closing paragraph longer than this stays where it is
CONTENTS_FROM = 20    # a study with more pages than this, and parts that name their Ang, gets a contents list

warnings = []
cut = []              # (composition, section, sentence left out)
left_out = []         # compositions whose first study is an illustrated one
ALL_HEADS = set()     # every heading in the snapshot, without dandas or spaces
text_notes = []       # (composition, what differs between the study's copy of the text and the snapshot's)


def warn(msg):
    warnings.append(msg)


def esc(s):
    return html.escape(str(s), quote=True)


def gnum(n):
    return "".join(chr(0x0A66 + int(d)) if d.isdigit() else d for d in str(n))


def squash(s):
    return re.sub(r"\s+", "", s)


def bare(s):
    """A heading or a line without its dandas, for comparing."""
    return re.sub(r"\s+", " ", s.replace("॥", " ")).strip()


def body_of(s):
    """A line up to its first danda: what a text stored without markers holds."""
    return re.sub(r"\s+", " ", s.split("॥")[0]).strip()


# ---------------------------------------------------------------- the snapshot

class Comp:
    pass


def connect(path):
    p = pathlib.Path(path).resolve()
    c = sqlite3.connect("file:" + urllib.parse.quote(str(p)) + "?mode=ro&immutable=1", uri=True)
    c.row_factory = sqlite3.Row
    return c


def load(db, only):
    c = connect(db)
    comps = []
    rows = c.execute("select s.*, c.section, c.ang_start, c.ang_end, c.heading, c.opening, c.reader_page, c.lines_sha256 "
                     "from studies s join compositions c using(composition_id) where s.display_order=1 "
                     "order by c.reader_page").fetchall()
    for r in rows:      # the study the snapshot shows first for each composition
        cid = r["composition_id"]
        if r["source"] not in SOURCES:
            left_out.append(cid)
            continue
        if only and cid not in only:
            continue
        if hashlib.sha256(r["body"].encode()).hexdigest() != r["body_sha256"]:
            raise SystemExit(f"{cid}: the study text does not match its checksum.")
        lines = c.execute("select line_no, ang, heading_before, pangti, is_rahao, has_marker from pangtis "
                          "where composition_id=? order by line_no", (cid,)).fetchall()
        packed = json.dumps([[x["pangti"], int(x["is_rahao"]), x["ang"], x["heading_before"], bool(x["has_marker"])] for x in lines],
                            ensure_ascii=False, separators=(",", ":"))
        if hashlib.sha256(packed.encode()).hexdigest() != r["lines_sha256"]:
            raise SystemExit(f"{cid}: the composition's lines do not match their checksum.")
        k = Comp()
        k.id, k.body, k.rev, k.saved = cid, r["body"], r["revision"] or 1, r["saved_utc"] or ""
        k.source = r["source"]
        k.study_title = ""
        k.plain = not re.search(r"(?m)^##\s", k.body)       # a short study: the text, then a title and a paragraph for each part
        k.section, k.heading, k.opening, k.order = r["section"], r["heading"], r["opening"], r["reader_page"]
        k.ang_start, k.ang_end = r["ang_start"], r["ang_end"]
        k.lines = [dict(x) for x in lines]
        structure(k)
        comps.append(k)
    missing = set(only or []) - {k.id for k in comps}
    if missing:
        raise SystemExit("No study in words alone for: " + ", ".join(sorted(missing)))
    # every line the snapshot holds, for checking quoted lines and finding their Ang
    canon, loose = {}, {}
    for x in c.execute("select composition_id, line_no, ang, pangti from pangtis"):
        canon.setdefault(x["pangti"].strip(), (x["ang"], x["composition_id"], x["line_no"]))
        loose.setdefault(squash(x["pangti"]), (x["ang"], x["composition_id"], x["line_no"]))
    heads = {bare(x[0]) for x in c.execute("select heading from compositions")} | \
            {bare(x[0]) for x in c.execute("select distinct heading_before from pangtis where heading_before<>''")}
    heads.discard("")
    ALL_HEADS.update(squash(h) for h in heads)
    return comps, canon, loose, heads


def load_reference(path):
    """A fuller text, stored without markers: {line up to its danda: ang}."""
    if not path:
        return {}
    c = connect(path)
    return {re.sub(r"\s+", " ", r["text"]).strip(): r["ang"] for r in c.execute("select text, ang from source_rows")}


def find_line(text, env):
    """Where a quoted line stands: (ang, composition id, line number) or None. A part of a line counts,
    with no line number."""
    s = text.strip()
    hit = env["canon"].get(s) or env["loose"].get(squash(s))
    if hit:
        return hit
    b = body_of(s)
    if b in env["ref"]:
        return (env["ref"][b], None, None)
    key = squash(s)
    if "॥" not in s and len(key) >= 4:
        for full, where in env["loose"].items():
            if key in full:
                return (where[0], where[1], None)
    return None


# ---------------------------------------------------------------- reading a study

def classify(line, heads):
    s = line.strip()
    if s.startswith(">"):
        s = s[1:].strip()
    if ANG_NOTE_RE.search(s) and GLINE_RE.fullmatch(ANG_NOTE_RE.sub("", s)):
        s = ANG_NOTE_RE.sub("", s)
    if GLINE_RE.fullmatch(s):
        return ("h" if bare(s) in heads else "v", s)
    m = LOC_RE.fullmatch(s)
    if m and len(s) <= 160 and s[-1] not in ".?!":
        return ("loc", m.groupdict())
    m = re.match(r"\d+[.)]\s+(.*)", s)
    if m:
        return ("ol", m.group(1))
    m = re.match(r"[-*+]\s+(.*)", s)
    if m:
        return ("ul", m.group(1))
    if s.startswith("###"):
        return ("h3", s.lstrip("#").strip())
    return ("t", s)


def keep_line(line, where):
    """The line without any sentence that names the working reader; such sentences are noted in cut.
    A place in the working reader given inside a sentence ("at row 3432") is taken out of the sentence."""
    if AT_ROW_RE.search(line):
        cut.extend((where[0], where[1], m.group(0).strip()) for m in AT_ROW_RE.finditer(line))
        line = AT_ROW_RE.sub("", line)
    if not WORK_RE.search(line):
        return line
    kept = []
    for sent in SENT_RE.split(line.strip()):
        if WORK_RE.search(sent):
            cut.append((where[0], where[1], sent))
        else:
            kept.append(sent)
    return " ".join(kept)


def parse_blocks(text, heads, where):
    """Blocks of one section: ["verse", [(h|v, line)...], loc], ["p", text], ["ol"|"ul", [items]],
    ["h3", text], ["loc", {head, ang, tail}]."""
    blocks = []
    for para in re.split(r"\n\s*\n", text.strip()):
        items = [classify(ln, heads) for ln in (keep_line(x, where) for x in para.split("\n")) if ln.strip()]
        i = 0
        while i < len(items):
            kind = items[i][0]
            j = i
            if kind in ("h", "v"):
                while j < len(items) and items[j][0] in ("h", "v"):
                    j += 1
                blocks.append(["verse", items[i:j], None])
            elif kind == "t":
                j = i + 1       # the studies write one thought to a line: each prose line is its own paragraph
                blocks.append(["p", items[i][1]])
            elif kind in ("ol", "ul"):
                while j < len(items) and items[j][0] == kind:
                    j += 1
                blocks.append([kind, [v for _, v in items[i:j]]])
            else:
                j = i + 1
                blocks.append([kind, items[i][1]])
            i = j
    return blocks


def attach_locators(blocks):
    """A locator line names the verse before it, or failing that the verse after it."""
    out = []
    for i, b in enumerate(blocks):
        if b[0] != "loc":
            out.append(b)
            continue
        if out and out[-1][0] == "verse" and out[-1][2] is None:
            out[-1][2] = b[1]
        elif i + 1 < len(blocks) and blocks[i + 1][0] == "verse" and blocks[i + 1][2] is None:
            blocks[i + 1][2] = b[1]
        else:
            out.append(b)
    return out


def take_ident(text, heads):
    """The line near the top that says which composition this is, such as
    "ਗਉੜੀ ਕੀ ਵਾਰ ਮਹਲਾ ੫ · Ang 318 · Saloks ੧ and ੨ with Pauri ੨" or "# ਜਪੁ · Provisional complete study · Ang 1–8":
    ({label, part, ang} or None, the text without that line). It goes to the head of every page."""
    lines = text.split("\n")
    for i, raw in enumerate(lines):
        s = raw.strip()
        if not s:
            continue
        t = re.sub(r"^#\s+", "", s)
        t = re.sub(r"^\*\*(.+)\*\*$", r"\1", t)
        pieces = [p.strip() for p in t.split(" · ")]
        angs = [p for p in pieces if ANG_PIECE_RE.fullmatch(p)]
        if len(angs) == 1 and len(t) <= 160 and len(pieces) <= 5:
            rest = [p for p in pieces if p is not angs[0]]
            label = next((bare(p) for p in rest if GLINE_RE.fullmatch(p)), "")
            said = [q for p in rest if not GLINE_RE.fullmatch(p) for q in p.rstrip(".").split(". ")]
            part = " · ".join(q for q in said if not re.match(r"provisional\b|study draft\b", q, re.I))   # the status line says so on every page
            ident = {"label": label, "part": part, "ang": ANG_PIECE_RE.fullmatch(angs[0]).group(1)}
            return ident, "\n".join(lines[:i] + lines[i + 1:])
        if GLINE_RE.fullmatch(s) and bare(s) in heads:
            continue        # the composition's own heading may stand above that line
        break
    return None, text


def parse_study(k, heads):
    """Sections of the study: [{title, blocks}]. Text before the first heading joins the first section."""
    parts = re.split(r"(?m)^##\s+(.+?)\s*$", k.body)
    lead = re.sub(r"(?m)^#\s+.*$", "", parts[0]).strip()
    if len(parts) < 3:
        raise SystemExit(f"{k.id}: the study has no sections.")
    k.ident, lead = take_ident(lead, heads)
    if not k.ident:
        k.ident, parts[2] = take_ident(parts[2], heads)
    # a short study may carry a title of its own above everything ("# Writing as the shaping of attention")
    own = re.search(r"(?m)^#\s+(.+?)\s*$", parts[0])
    if own and k.source != "Reader" and re.search(r"[A-Za-z]{3}", own.group(1)) and not ANG_PIECE_RE.search(own.group(1)):
        k.study_title = own.group(1)
    secs = []
    for i in range(1, len(parts), 2):
        title = parts[i].strip()
        if SOURCE_H.fullmatch(title):       # the study's own copy of the composition: checked, and left to the fold
            check_copy(k, parts[i + 1].split("\n"))
            continue
        secs.append({"title": title, "blocks": parse_blocks(parts[i + 1], heads, (k.id, title))})
    if lead:
        secs[0]["blocks"] = parse_blocks(lead, heads, (k.id, secs[0]["title"])) + secs[0]["blocks"]
    for s in secs:
        s["blocks"] = attach_locators(join_headings(s["blocks"], k))
        quotes = any(b[0] == "verse" for b in s["blocks"])
        s["named"] = [] if quotes or k.source == "Reader" else named_lines(s["title"], k)
    return secs


def norm_line(t):
    """A line for comparing two copies of the text: no dandas, no spaces."""
    return squash(t.replace("॥", ""))


def check_copy(k, lines):
    """A short study opens with its own copy of the composition. The pages show the snapshot's text, so the
    copy is only compared with it, line for line; a difference is noted."""
    mine = []
    for raw in lines:
        t = raw.strip().lstrip(">").strip()
        m = SRC_LINE_RE.fullmatch(t)
        t = norm_line(m.group(1) if m else t)
        if t:
            mine.append(t)
    own = [norm_line(x["pangti"]) for x in k.lines]
    heading = norm_line(k.heading)
    inner = {norm_line(x["heading_before"]) for x in k.lines if x["heading_before"]}
    # a piece of this composition's heading, or the heading of the Vaar it belongs to, is not one of its lines
    body = [t for t in mine if t in own or not (t in heading or t in inner or t in ALL_HEADS)]
    if body == own:
        return
    short = [t for t in own if t not in body]
    extra = [t for t in body if t not in own]
    if short or extra:
        text_notes.append((k.id, f"{len(short)} of the composition's {len(own)} lines are not in the study's copy as the text has them; "
                                 f"{len(extra)} lines of the copy are not in the text as written"))
    else:
        text_notes.append((k.id, "the study's copy holds the composition's lines in another order or number"))


def parse_plain(k, heads):
    """Sections of a short study: its copy of the text first (checked, not shown), then a title line and a
    paragraph for each part."""
    paras = [[ln.strip() for ln in p.split("\n") if ln.strip()] for p in re.split(r"\n\s*\n", k.body.strip())]
    paras = [p for p in paras if p]
    names_it = re.compile(rf"[{GUR} ]+ · Ang \d+(?:\s*[\u2013-]\s*\d+)?")      # "ਸਿਰੀਰਾਗੁ · Ang 18" above the text
    is_text = lambda p: all(SRC_LINE_RE.fullmatch(ln) or GLINE_RE.fullmatch(ln) or names_it.fullmatch(ln) for ln in p)
    n = 0
    while n < len(paras) and is_text(paras[n]):
        n += 1
    if not n:
        warn(f"{k.id}: the study does not open with the composition's text")
    check_copy(k, [ln for p in paras[:n] for ln in p if not names_it.fullmatch(ln)])
    k.ident = None
    secs = []
    for p in paras[n:]:
        title = p[0]
        if len(p) < 2 or len(title) > 110 or title.endswith((".", "!")):
            if not secs:
                raise SystemExit(f"{k.id}: the study's first part has no title.")
            secs[-1]["text"] += "\n\n" + "\n".join(p)     # a paragraph without a title continues the part before it
            continue
        secs.append({"title": title, "text": "\n".join(p[1:])})
    if not secs:
        raise SystemExit(f"{k.id}: the study has no sections.")
    base = int(k.id[1:]) if re.fullmatch(r"r\d+", k.id) else None
    for s in secs:
        rows = ROWS_RE.search(s["title"])
        if rows and base is not None:     # "rows 5787–5794" counts lines of the working reader from this composition's first
            cut.append((k.id, s["title"], rows.group(0).strip(", ")))
            s["title"] = ROWS_RE.sub("", s["title"])
            a, b = int(rows.group(1)) - base + 1, int(rows.group(2)) - base + 1
            s["named"] = [x["line_no"] for x in k.lines if a <= x["line_no"] <= b]
        else:
            s["named"] = named_lines(s["title"], k)
        s["blocks"] = parse_blocks(s.pop("text"), heads, (k.id, s["title"]))
    return secs


def structure(k):
    """How the composition is marked: k.groups (a new one at each heading inside it, with its verses by
    their closing number) and k.rahaos (each run of Rahao lines)."""
    k.groups, k.rahaos, cur, run = [], [], None, []
    for x in k.lines:
        if cur is None or x["heading_before"]:
            h = x["heading_before"]
            kind = "pauri" if re.search(r"ਪਉੜੀ|ਪਵੜੀ", h) else "salok" if re.search(r"ਸਲੋਕ|ਮਃ|ਡਖਣ", h) else "main"
            if run:
                k.rahaos.append(run)
                run = []
            cur = {"kind": kind, "lines": [], "verses": {}, "twice": set(), "open": []}
            k.groups.append(cur)
        cur["lines"].append(x["line_no"])
        if x["is_rahao"]:
            run.append(x["line_no"])
            continue
        if run:
            k.rahaos.append(run)
            run = []
        cur["open"].append(x["line_no"])
        m = MARK_RE.search(x["pangti"])
        if m:
            n = int("".join(str(ord(ch) - 0x0A66) for ch in m.group(1)))
            if n in cur["verses"]:
                cur["twice"].add(n)
            cur["verses"].setdefault(n, cur["open"])
            cur["num"] = n
            cur["open"] = []
    if run:
        k.rahaos.append(run)


def named_lines(title, k):
    """The lines a title names, by the composition's own marks: "Rahao", "Second Rahao", "Verse 2", "3 · ...",
    "Stanza ੪", "੯–੧੦", "Salok 1", "Second salok", "Pauri 14". [] when the title names none, or not plainly."""
    head = re.split(r" · | [\u2012-\u2015] |: ", title)[0]
    low = "".join(str(ord(ch) - 0x0A66) if "੦" <= ch <= "੯" else ch for ch in head).lower().strip()
    got = []
    m = re.search(r"\b(?:(first|second|third|fourth|final|opening)\s+)?(?:rahao\b|ਰਹਾਉ)", low)
    if m and "rahao duja" not in low and not re.match(r"(two|three|four|five|six)\b", low):
        i = ORDINALS.get(m.group(1) or "")
        if len(k.rahaos) == 1 and i in (None, 0):
            got += k.rahaos[0]
        elif len(k.rahaos) > 1 and i is not None and -1 <= i < len(k.rahaos):
            got += k.rahaos[i]
        else:
            return []
    m = re.match(r"(?:(verse|stanza)s?\s+)?(\d+)(?:\s*[\u2013-]\s*(\d+))?(?=$|\s)", low)
    if m and (m.group(1) or re.fullmatch(r"\d+(\s*[\u2013-]\s*\d+)?(\s+and\s+.*rahao.*)?", low)):
        big = [g for g in k.groups if len(g["verses"]) > 1]
        g = k.groups[0] if len(k.groups) == 1 else big[0] if len(big) == 1 else None
        for n in range(int(m.group(2)), int(m.group(3) or m.group(2)) + 1):
            if g is None or n not in g["verses"] or n in g["twice"]:
                return []
            got += g["verses"][n]
    m = re.match(r"(?:(first|second|third|fourth|opening)\s+salok|salok\s+(\d+))", low)
    if m:
        pool = [g for g in k.groups if g["kind"] != "pauri"]
        if len(k.groups) < 2:
            return []
        if m.group(1):
            i = ORDINALS[m.group(1)]
            if i >= len(pool):
                return []
            got += pool[i]["lines"]
        else:
            n = int(m.group(2))
            byn = [g for g in pool if g.get("num") == n]
            if len(byn) == 1:
                got += byn[0]["lines"]
            elif not byn and n <= len(pool):
                got += pool[n - 1]["lines"]
            else:
                return []
    if re.match(r"pauri\b", low):
        pauris = [g for g in k.groups if g["kind"] == "pauri"]
        if len(pauris) != 1:
            return []
        got += pauris[0]["lines"]
    return sorted(set(got))


def join_headings(blocks, k):
    """A heading standing alone belongs to the verse under it. The composition's own heading is the one
    exception: it stays apart unless the verse under it is the composition's opening."""
    out = []
    first = squash(k.lines[0]["pangti"]) if k.lines else ""
    for b in blocks:
        prev = out[-1] if out else None
        if prev and b[0] == "verse" and prev[0] == "verse" and all(kind == "h" for kind, _ in prev[1]):
            own_head = any(bare(t) == bare(k.heading) for _, t in prev[1])
            opens = next((squash(t) for kind, t in b[1] if kind == "v"), "") == first
            if not own_head or opens:
                b[1] = prev[1] + b[1]
                out[-1] = b
                continue
        out.append(b)
    return out


# ---------------------------------------------------------------- words on the page

def q_label(q):
    return ("Question " if q["kind"] == "central" else "Follow-up ") + q["n"]


GRUN_RE = re.compile(rf"[{GUR}]+(?:[ ॥]+[{GUR}]+)*")


def words(text):
    """Escaped running text, with each run of Gurmukhi marked as Punjabi so it can be set at its own size."""
    out, pos = [], 0
    for m in GRUN_RE.finditer(text):
        out.append(esc(text[pos:m.start()]) + f'<span lang="pa">{esc(m.group(0))}</span>')
        pos = m.end()
    return "".join(out) + esc(text[pos:])


def named(text, env):
    """The text without "(reader r16716)"; the composition it names is remembered for a link card."""
    def take(m):
        env["named"].setdefault(m.group(1), True)
        return ""
    return READER_ID_RE.sub(take, text)


def inline(text, env):
    out, pos = [], 0
    text = named(text, env)
    for m in INLINE_RE.finditer(text):
        out.append(words(text[pos:m.start()]))
        if m.group(1) is not None:
            out.append(f"<strong>{inline(m.group(1), env)}</strong>")
        elif m.group(2) is not None:
            out.append(f"<em>{words(m.group(2))}</em>")
        elif m.group(3) is not None:
            q = env["qmap"].get(m.group(3))
            if q:
                env["asked"].setdefault(m.group(3), q)
                out.append(f'<a href="../../q/{esc(q["id"])}/1.html">{esc(q_label(q))}</a>')
            else:
                warn(f'{env["id"]}: {m.group(0)} is not a question on this site; left as written')
                out.append(esc(m.group(0)))
        else:
            warn(f'{env["id"]}: a link to {m.group(5)} was dropped; pages cite SGGS Ang only')
            out.append(words(m.group(4)))
        pos = m.end()
    out.append(words(text[pos:]))
    return "".join(out)


def plain(text, env):
    """The same words without marks, for titles, prompts and the index."""
    def sub(m):
        if m.group(1) is not None:
            return plain(m.group(1), env)
        if m.group(2) is not None:
            return m.group(2)
        if m.group(3) is not None:
            q = env["qmap"].get(m.group(3))
            if q:
                env["asked"].setdefault(m.group(3), q)
            return q_label(q) if q else m.group(0)
        return m.group(4)
    return INLINE_RE.sub(sub, named(text, env))


def ang_words(ang):
    """("ਅੰਗ ੩੧੮", "SGGS Ang 318") from "318" or "1–2"."""
    nums = [int(x) for x in re.findall(r"\d+", str(ang))]
    nums = sorted(set(nums))
    if not nums:
        return "", ""
    g = "ਅੰਗ " + "-".join(gnum(n) for n in ([nums[0], nums[-1]] if len(nums) > 1 else nums))
    e = "SGGS Ang" + ("s " if len(nums) > 1 else " ") + "-".join(str(n) for n in ([nums[0], nums[-1]] if len(nums) > 1 else nums))
    return g, e


def resolve(run, k, env, page):
    """Where each quoted line of a verse stands: [(ang, composition id, line number) or None]. A line this
    composition holds more than once (a refrain) is taken where it continues the lines quoted with it,
    or nearest the lines this page has already read."""
    texts = [t for kind, t in run if kind == "v"]
    keys = [squash(t) for t in texts]
    seq = [squash(x["pangti"]) for x in k.lines]
    here = lambda i: (k.lines[i]["ang"], k.id, k.lines[i]["line_no"])
    anchor = min(page["own"]) if page["own"] else None
    near = lambda idxs, to: min(idxs, key=lambda i: abs(k.lines[i]["line_no"] - to)) if to is not None else idxs[0]
    starts = [i for i in range(len(seq) - len(keys) + 1) if seq[i:i + len(keys)] == keys] if keys else []
    if starts:
        i = near(starts, anchor)
        return [here(i + j) for j in range(len(keys))]
    out = []
    for key, t in zip(keys, texts):
        idxs = [i for i, x in enumerate(seq) if x == key]
        if idxs:
            last = next((f[2] for f in reversed(out) if f and f[1] == k.id and f[2]), anchor)
            out.append(here(near(idxs, last)))
        else:
            out.append(find_line(t, env))
    return out


def caption(block, k, env, page, found):
    """The citation under a verse. Lines of the composition being read are cited once on a page."""
    run, loc = block[1], block[2]
    for (kind, t), f in zip([x for x in run if x[0] == "v"], found):
        if f is None:
            warn(f"{k.id}: page {page['n']}: this line was not found in the text and is shown unchecked: {t}")
    if loc:
        g, e = ang_words(loc["ang"])
        tail = f'{esc(loc["tail"])} · ' if loc.get("tail") else ""
        return f'<figcaption><b>{esc(loc["head"])}, {g}</b><span>{tail}{e}</span></figcaption>'
    angs = sorted({f[0] for f in found if f})
    own = bool(found) and all(f and f[1] == k.id for f in found)
    if not angs:
        return ""
    g, e = ang_words("-".join(str(a) for a in angs))
    if own:
        if page["cited"]:
            return ""
        page["cited"] = True
        return f'<figcaption><b>{esc(identity(k)[0])}, {g}</b><span>{e}</span></figcaption>'
    return f"<figcaption><b>{g}</b><span>{e}</span></figcaption>"


def verse_html(block, k, env, page):
    found = resolve(block[1], k, env, page)
    cap = caption(block, k, env, page, found)
    for f in found:
        if f and f[1] == k.id and f[2]:
            page["own"].add(f[2])
    n = sum(1 for kind, _ in block[1] if kind == "v")
    if n == 0:      # a heading shown on its own
        body = "".join(f"<p>{esc(t)}</p>" for _, t in block[1])
        if any(bare(t) == bare(k.heading) for _, t in block[1]):
            g, e = ang_words(k.ang_start)
            cap = f'<figcaption><b>{esc(identity(k)[0])}, {g}</b><span>{e}</span></figcaption>'
        return f'<figure class="verse sm"><blockquote lang="pa">{body}</blockquote>{cap}</figure>'
    body = "".join(f'<p class="vh">{esc(t)}</p>' if kind == "h" else f"<p>{esc(t)}</p>" for kind, t in block[1])
    return f'<figure class="verse{" sm" if n > 8 else ""}"><blockquote lang="pa">{body}</blockquote>{cap}</figure>'


def term_html(m, env):
    """One glossary entry: "ਚੇਤਾ and ਚੇਤਿ · text" or "**ਸਚੁ / ਸਚਿ** text"."""
    head = re.sub(r"( and | or |, | / )", lambda x: f"<small>{esc(x.group(1))}</small>", esc(m.group("g").strip()))
    text = m.group("e").strip()
    text = text[0].upper() + text[1:]
    return f'<div class="word"><h3 lang="pa">{head}</h3><div><p>{inline(text, env)}</p></div></div>'


def glossary_html(text, env):
    """A glossary paragraph: one entry, or several that each open on a word in bold."""
    parts = re.split(r"\s+(?=\*\*[^*]+\*\*)", text) if text.startswith("**") else [text]
    out = []
    for part in parts:
        m = BOLD_TERM_RE.fullmatch(part) or TERM_RE.fullmatch(part)
        out.append(term_html(m, env) if m else f"<p>{inline(part, env)}</p>")
    return "".join(out)


def render_blocks(blocks, k, env, page, glossary):
    out = []
    for b in blocks:
        kind = b[0]
        if kind == "verse":
            out.append(verse_html(b, k, env, page))
        elif kind == "p":
            out.append(glossary_html(b[1], env) if glossary else f"<p>{inline(b[1], env)}</p>")
        elif kind in ("ol", "ul"):
            out.append(f"<{kind}>" + "".join(f"<li>{inline(x, env)}</li>" for x in b[1]) + f"</{kind}>")
        elif kind == "h3":
            out.append(f"<h3>{inline(b[1], env)}</h3>")
        elif kind == "loc":
            g, e = ang_words(b[1]["ang"])
            tail = f' · {esc(b[1]["tail"])}' if b[1].get("tail") else ""
            out.append(f'<p class="loc"><span lang="pa">{esc(b[1]["head"])}</span>{tail} · {e}</p>')
    return "".join(out)


def lift_prompt(blocks, last_page, glossary):
    """The paragraph a section closes on, if it closes on a question: (prompt text, blocks without it).
    A page that is only a list of questions keeps them all; so does the last page."""
    if last_page or glossary or not blocks or blocks[-1][0] != "p":
        return "", blocks
    paras = [b[1] for b in blocks if b[0] == "p"]
    text = blocks[-1][1].strip()
    if not text.endswith("?") or (len(paras) > 1 and all(p.strip().endswith("?") for p in paras) and len(paras) == len(blocks)):
        return "", blocks
    if len(text) > LIFT_MAX or len(paras) < 2:
        return "", blocks       # a part that is one paragraph keeps it: the page would stand empty
    return text, blocks[:-1]


def whole_html(k, page):
    """The whole composition, folded, with the lines this page reads marked. An addition to the study."""
    marks, body = [], [f'<p class="vh">{esc(k.heading)}</p>'] if k.heading else []
    for x in k.lines:
        on = x["line_no"] in page["own"]
        if x["heading_before"]:
            body.append(f'<p class="vh">{esc(x["heading_before"])}</p>')
        body.append(f'<p><span class="hl">{esc(x["pangti"])}</span></p>' if on else f'<p>{esc(x["pangti"])}</p>')
        cls = " ".join(c for c, yes in (("on", on), ("g", bool(x["heading_before"])), ("r", bool(x["is_rahao"]))) if yes)
        marks.append(f'<i class="{cls}"></i>' if cls else "<i></i>")
    _, e = ang_words(f"{k.ang_start}-{k.ang_end}")
    strip = f'<span class="cm" aria-hidden="true">{"".join(marks)}</span>' if len(k.lines) <= LONG_LINES else ""
    said = (f"{len(page['own'])} of its {len(k.lines)} lines are read on this page and are marked. The marking is an addition to the study."
            if page["own"] else f"{len(k.lines)} lines. This page quotes none of them in full. This fold is an addition to the study.")
    is_open = " open" if page["n"] == 1 and len(k.lines) <= OPEN_LINES else ""
    return (f'<details class="whole"{is_open}><summary><b>The whole composition</b>{strip}'
            f'<small>{e}. {said}</small></summary>'
            f'<figure class="verse sm"><blockquote lang="pa">{"".join(body)}</blockquote></figure></details>')


def named_html(k, nums, page):
    """The lines a part's title names, set at the head of its page from the snapshot's text. An addition."""
    body = []
    for x in k.lines:
        if x["line_no"] in nums:
            if x["heading_before"]:
                body.append(f'<p class="vh">{esc(x["heading_before"])}</p>')
            body.append(f'<p>{esc(x["pangti"])}</p>')
    page["own"].update(nums)
    page["cited"] = True
    g, e = ang_words("-".join(str(a) for a in sorted({x["ang"] for x in k.lines if x["line_no"] in nums})))
    return (f'<figure class="verse set{" sm" if len(nums) > 8 else ""}"><blockquote lang="pa">{"".join(body)}</blockquote>'
            f'<figcaption><b>{esc(identity(k)[0])}, {g}</b><span>{e}</span></figcaption></figure>')


def short_label(title):
    return title.split(" · ")[0].strip()


def status_text(k):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", k.saved)
    if not m:
        return DEFAULT_STATUS       # a study the snapshot gives no version or date for
    day = f" of {int(m.group(3))} {MONTHS[int(m.group(2)) - 1]} {m.group(1)}"
    return f"Provisional reading, version {k.rev}{day}: still open to correction"


def identity(k):
    """("ਗਉੜੀ ਕੀ ਵਾਰ ਮਹਲਾ ੫", "Saloks ੧ and ੨ with Pauri ੨", "SGGS Ang 318"). A study that does not name
    its bani is given the composition's own heading, as far as its Mahala."""
    _, e = ang_words(f"{k.ang_start}-{k.ang_end}")
    m = re.match(r"(.*?ਮਹਲਾ [੧-੯])", k.heading)
    short = m.group(1) if m else bare(k.heading)
    if k.source != "Reader" and len(bare(k.heading)) <= 60:
        short = bare(k.heading)         # a short study is known by the whole heading the composition stands under
    if k.ident:
        return k.ident["label"] or short, k.ident["part"] or k.study_title, ang_words(k.ident["ang"])[1]
    return short, k.study_title, e


def contents_html(metas, here):
    """The parts of a long study under the Ang each begins on, then its other pages. An addition."""
    item = lambda n, t: f'<li><a href="{n}.html"><small>{n}</small><span>{words(t)}</span></a></li>'
    groups = {}
    for n, (title, ang) in enumerate(metas, 1):
        if ang:
            groups.setdefault(int(re.match(r"\d+", ang).group(0)), []).append((n, title))
    out = ['<section class="sec"><h2>Contents</h2><p class="loc">Each part has a page of its own, listed under the Ang '
           'it begins on. The number is the page. This list is an addition to the study.</p>']
    for ang in sorted(groups):
        out.append(f'<h3 class="toch">SGGS Ang {ang}</h3><ol class="toc">' + "".join(item(n, t) for n, t in groups[ang]) + "</ol>")
    rest = [(n, t) for n, (t, a) in enumerate(metas, 1) if not a and n != here]
    out.append('<h3 class="toch">The other pages of the study</h3><ol class="toc">' + "".join(item(n, t) for n, t in rest) + "</ol></section>")
    return "".join(out)


def split_title(raw, env):
    """("Pauri 3 · Many voices, inexhaustible giving", "1-2") from a title that ends "· Ang 1–2"."""
    m = ANG_TAIL_RE.search(raw)
    return plain(raw[:m.start()] if m else raw, env), (re.sub(r"\s*[–-]\s*", "-", m.group(1)) if m else "")


def card(heading, items):
    return f'<section class="sec"><h2>{heading}</h2><ul class="kidlist">' + "".join(items) + "</ul></section>"


def build(k, env):
    env.update({"id": k.id, "asked": {}, "named": {}})
    secs = parse_plain(k, env["heads"]) if k.plain else parse_study(k, env["heads"])
    # a closing note on the state of the study is not a page of its own
    closing = [s for s in secs if STATUS_H.fullmatch(s["title"])]
    secs = [s for s in secs if not STATUS_H.fullmatch(s["title"])]
    label, part, ang = identity(k)
    long = len(k.lines) > LONG_LINES
    scratch = dict(env, asked={}, named={})
    metas = [split_title(s["title"], scratch) for s in secs]
    units = [i + 1 for i, (_, a) in enumerate(metas) if a]
    contents = units[0] - 1 if len(secs) > CONTENTS_FROM and units and units[0] > 1 else 0
    added = ("The fold on the first page and on the contents page, holding the whole composition, and the contents list are additions to the study."
             if long else "The fold above each page, showing the whole composition with that page's lines marked, is an addition to the study.")
    if any(s.get("named") for s in secs):
        added = ("Two things are added to the study: the lines at the head of a page, set there from the composition by the name the study "
                 "gives them (its Rahao, its second verse), and the fold above each page, showing the whole composition with that page's lines marked.")
    st = status_text(k)
    pages, docs, links = [], [], []
    for i, s in enumerate(secs):
        n, last = i + 1, i == len(secs) - 1
        page = {"n": n, "own": set(), "cited": False}
        glossary = bool(GLOSS_H.search(s["title"]))
        prompt, blocks = lift_prompt(s["blocks"], last, glossary)
        seen_q, seen_c = set(env["asked"]), set(env["named"])
        title, unit_ang = split_title(s["title"], env)
        body = (named_html(k, set(s["named"]), page) if s.get("named") else "") + render_blocks(blocks, k, env, page, glossary)
        prompt = plain(prompt, env)
        if unit_ang and page["own"]:
            there = sorted({x["ang"] for x in k.lines if x["line_no"] in page["own"]})
            if "-".join(str(a) for a in ([there[0], there[-1]] if len(there) > 1 else there)) != unit_ang:
                warn(f"{k.id}: page {n}: the title says Ang {unit_ang}, its lines stand on Ang {there[0]} to {there[-1]}")
        cards = ""
        asked = [q for key, q in env["asked"].items() if key not in seen_q]
        if asked:
            links.extend({"q": q["id"], "p": n} for q in asked)
            cards += card("The question study named on this page", [
                f'<li><a href="../../q/{esc(q["id"])}/1.html"><small>{esc(q_label(q))}</small>'
                f'{esc(re.sub(r"^Q[0-9.]+:[ ]*", "", q["title"]))}</a></li>' for q in asked])
        others = [c for c in env["named"] if c not in seen_c]
        there = [env["comps"][c] for c in others if c in env["comps"] and c != k.id]
        for c in others:
            if c not in env["comps"]:
                warn(f"{k.id}: page {n} names the composition {c}, which is not built here; the name was dropped with no link")
        if there:
            links.extend({"c": o.id, "p": n} for o in there)
            cards += card("The composition study named on this page", [
                f'<li><a href="../../c/{esc(o.id)}/1.html"><small>Composition, {esc(ang_words(f"{o.ang_start}-{o.ang_end}")[1])}</small>'
                f'<span lang="pa">{esc(o.opening)}</span></a></li>' for o in there])
        tail = ""
        if n == contents:
            tail += contents_html(metas, n)
        if last:
            for c in closing:
                text = render_blocks(c["blocks"], k, env, page, False)
                if text:
                    tail += f'<section class="sec"><h2>{esc(plain(c["title"], env))}</h2>{text}</section>'
            tail += ('<section class="sec"><h2>Your thoughts along the way</h2><p>What you wrote at each pause, gathered in one place. '
                     'It stays in this browser only.</p><div class="mynotes" id="mynotes"></div>'
                     f'<p class="status">{esc(st)}</p></section>')
        fold = whole_html(k, page) if not long or n in (1, contents) else ""
        main = (f'<main class="band gut"><div class="col">{fold}<section class="sec">{body}</section>{cards}{tail}'
                '<div class="pause" id="pause"></div><nav class="pnav" id="pnav" aria-label="Turn the page"></nav></div></main>')
        docs.append(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="claude:viewport-fit-sides" content="cover">
<title>{esc(k.opening)}, page {n}: {esc(title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{esc(FONTS)}" rel="stylesheet">
<link rel="stylesheet" href="../../assets/site.css">
</head>
<body data-c="{esc(k.id)}" data-p="{n}" data-root="../../">

<header class="head">
  <div class="gut"><div class="col">
    <div class="crumbs"><a href="../../index.html">Gurbani Study</a><span id="qnum">Composition</span></div>
    <ol class="steps" id="steps" aria-label="Pages of this composition"></ol>
    <h1>{words(title)}</h1>
    <p class="qline"><b>The composition:</b> <span lang="pa">{esc(label)}</span>{" · " + words(part) if part else ""} · {esc(ang)}</p>
  </div></div>
</header>

{main}

<footer class="band gut"><div class="col">
  <p>Gurbani from Sri Guru Granth Sahib (SGGS); each citation gives its Ang. The study text is a {esc(st[0].lower() + st[1:])}. {added}</p>
</div></footer>
<script src="../../assets/lib.js" charset="utf-8"></script>
<script src="../../assets/lib-compositions.js" charset="utf-8"></script>
<script src="../../assets/site.js" charset="utf-8"></script>
</body>
</html>
""")
        pages.append({"s": short_label(title), "t": title, "prompt": prompt, "note": not last})
    asks = metas[0][0].split(" · ", 1)[1].strip() if " · " in metas[0][0] else ""
    entry = {"id": k.id, "kind": "c", "title": k.opening, "label": label, "part": part, "ang": ang, "group": k.section,
             "asks": asks, "status": st, "order": k.order, "links": links, "pages": pages}
    entry["_named"] = sum(1 for s in secs if s.get("named"))
    if contents:
        entry["contents"] = contents
    return docs, entry


def map_deep(v, fn):
    if isinstance(v, str):
        return fn(v)
    if isinstance(v, list):
        return [map_deep(x, fn) for x in v]
    if isinstance(v, dict):
        return {key: map_deep(x, fn) for key, x in v.items()}
    return v


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("db")
    ap.add_argument("--only", nargs="+", metavar="ID", help="build only these compositions (their ids in the snapshot, such as r13431)")
    ap.add_argument("--text", metavar="REFERENCE", help="a database with a source_rows table, for checking lines the snapshot does not hold")
    ap.add_argument("--trim-report", metavar="FILE", help="write the sentences left out to this file (keep it outside this folder)")
    args = ap.parse_args()
    comps, canon, loose, heads = load(args.db, args.only)
    qfile = ROOT / "studies" / "maps" / "queue.json"
    qmap = json.loads(qfile.read_text(encoding="utf-8")) if qfile.exists() else {}
    if not qmap:
        warn("studies/maps/queue.json is missing: run tools/build_studies.py first, or question numbers stay unlinked")
    env = {"canon": canon, "loose": loose, "heads": heads, "ref": load_reference(args.text), "qmap": qmap,
           "comps": {k.id: k for k in comps}}
    lib, written, changed, named = [], 0, 0, 0
    for k in comps:
        docs, entry = build(k, env)
        named += entry.pop("_named")
        out = ROOT / "c" / k.id
        out.mkdir(parents=True, exist_ok=True)
        for n, doc in enumerate(docs, 1):
            doc = housestyle.html_no_long_dashes(doc, esc)
            shown = html.unescape(re.sub(r"<[^>]+>", " ", doc.split("</head>", 1)[1]))
            if housestyle.ANY_RE.search(doc):
                warn(f"{k.id}: page {n} still shows a long dash")
            m = re.search(r"sri\s*granth|https?://|www\.|chatgpt|\bAI\b|claude", shown, re.I)
            if m:
                warn(f"{k.id}: page {n} names a website or a tool ({shown[max(0, m.start() - 60):m.end() + 40]!r})")
            dest = out / f"{n}.html"
            if not dest.exists() or dest.read_text(encoding="utf-8") != doc:
                dest.write_text(doc, encoding="utf-8")
                changed += 1
            written += 1
        for old in out.glob("*.html"):
            if old.stem.isdigit() and int(old.stem) > len(docs):
                old.unlink()
        lib.append(entry)
    lib = map_deep(lib, housestyle.no_long_dashes)
    # the index every composition page and the home page read: one composition to a line, nothing said twice
    clinks = [dict(l, **{"from": e["id"], "title": e["title"], "t": e["pages"][l["p"] - 1]["t"]}) for e in lib for l in e["links"]]

    def slim(e):
        o = {key: e[key] for key in ("id", "title", "label", "ang", "group", "order")}
        o.update({key: e[key] for key in ("part", "asks", "links", "contents") if e.get(key)})
        if e["status"] != DEFAULT_STATUS:
            o["status"] = e["status"]
        o["pages"] = [({"t": pg["t"], "prompt": pg["prompt"]} if pg["prompt"] else pg["t"]) for pg in e["pages"]]
        return o

    dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    js = ("/* Built by tools/build_compositions.py from a snapshot of the Akhar composition studies. Do not edit by hand:\n"
          "   run the builder again. Text only; site.js escapes every value. A page given as words alone has no prompt;\n"
          "   its short name is its title up to the first middle dot; every page but a study's last has a notes box. */\n"
          "(function(){var L=window.LIB=window.LIB||{questions:[],terms:[],threads:[]};var S=" + dump(DEFAULT_STATUS) + ";var list=[\n"
          + ",\n".join(dump(slim(e)) for e in lib) + "\n];\n"
          "list.forEach(function(c){c.kind='c';c.part=c.part||'';c.asks=c.asks||'';c.status=c.status||S;c.links=c.links||[];\n"
          "c.pages=c.pages.map(function(p,i){if(typeof p==='string')p={t:p};p.s=p.t.split(' \u00b7 ')[0].trim();p.prompt=p.prompt||'';"
          "p.note=i<c.pages.length-1;return p})});\n"
          "L.compositions=(L.compositions||[]).concat(list);})();\n")
    (ROOT / "assets" / "lib-compositions.js").write_text(js, encoding="utf-8")
    (ROOT / "assets" / "lib-clinks.js").write_text(
        "/* Built by tools/build_compositions.py: the pages of composition studies that take up a question or another\n"
        "   composition. A question page reads this small list instead of the whole index of compositions. */\n"
        "(function(){var L=window.LIB=window.LIB||{questions:[],terms:[],threads:[]};L.clinks=[\n"
        + ",\n".join(dump(l) for l in clinks) + "\n];})();\n", encoding="utf-8")
    total = sum(len(e["pages"]) for e in lib)
    print(f"{written} pages written for {len(lib)} composition{'s' if len(lib) != 1 else ''} ({changed} new or changed).")
    if named:
        print(f"{named} of the {total} pages carry at their head the lines their title names.")
    if left_out and not args.only:
        print(f"{len(left_out)} composition{'s were' if len(left_out) != 1 else ' was'} left out: the study the snapshot shows first "
              f"for {'them' if len(left_out) != 1 else 'it'} is an illustrated one.")
    if text_notes:
        print(f"In {len(text_notes)} stud{'ies' if len(text_notes) != 1 else 'y'} the study's own copy of the text differs from the "
              f"snapshot's; the pages show the snapshot's text.")
        for cid, what in text_notes[:12]:
            print(f"  text: {cid}: {what}")
    if cut:
        print(f"{len(cut)} sentence{'s' if len(cut) != 1 else ''} naming the working reader or its catalogue "
              f"{'were' if len(cut) != 1 else 'was'} left out of {len({c[0] for c in cut})} "
              f"stud{'ies' if len({c[0] for c in cut}) != 1 else 'y'}.")
    if args.trim_report:
        dest = pathlib.Path(args.trim_report).resolve()
        if ROOT == dest or ROOT in dest.parents:
            raise SystemExit("Write the trim report outside the site folder: it holds working names.")
        dest.write_text("".join("\t".join(x) + "\n" for x in cut), encoding="utf-8")
    for w in warnings[:60]:
        print("  note:", w)
    if len(warnings) > 60:
        print(f"  and {len(warnings) - 60} more notes.")


if __name__ == "__main__":
    main()
