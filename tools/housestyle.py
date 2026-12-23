"""House style for text the site shows. Two jobs, both done at the point of showing and never in the database:

1. No long dashes. A study's words stay as written; only the punctuation mark changes, by what the dash
   was doing: a label and its explanation take a colon, an aside in a longer sentence takes a comma, a
   range (Angs 4 to 5 written with a dash) takes a plain hyphen, and a dash that opens a line or sits
   beside other punctuation takes nothing. Gurbani lines hold no such dash, so they are never touched.

2. Internal wording is trimmed from studies that have no hand-written plan. A study may mention the files,
   lists and earlier notes it was worked out from. The pages cite "SGGS Ang x" and name nothing else, so a
   sentence that names one of those is left out, whole. Nothing is reworded except a file's page number
   beside an Ang, which is simply dropped. Planned studies do the same thing by hand, in their "replace" list.
"""
import html
import re

EM = "\u2014\u2015\u2E3A\u2E3B"   # em dash, horizontal bar, two- and three-em dashes
EN = "\u2013\u2012"               # en dash, figure dash
ANY_RE = re.compile(f"[{EM}{EN}]")


def _strip(c, owner):
    """c: list of characters; owner: for each, which piece of text it came from. Returns the same two lists
    with every long dash replaced. Replacement characters belong to the piece the dash was in."""
    n = len(c)

    def space(i):
        return i < 0 or i >= n or c[i].isspace()

    def em(i):
        return c[i] in EM

    def en(i):
        return c[i] in EN

    def breaks(i):   # a dash standing between words as punctuation, not inside a range such as 8-9
        return em(i) or (en(i) and (space(i - 1) or space(i + 1)))

    def ends(i):     # a clause ends at . ! ? before a space, at a semicolon, or at a table bar
        return c[i] in "|;" or (c[i] in ".!?" and space(i + 1))

    def label(a, b):  # a quoted Gurbani phrase before the dash names what follows, however many words it has
        letters = [ch for ch in c[a:b] if ch.isalpha()]
        gur = [ch for ch in letters if "\u0A00" <= ch <= "\u0A7F"]
        return bool(letters) and len(gur) * 5 >= len(letters) * 3

    out, own, i = [], [], 0
    while i < n:
        if en(i) and not breaks(i):
            out.append("-")
            own.append(owner[i])
            i += 1
            continue
        if not (em(i) or en(i)):
            out.append(c[i])
            own.append(owner[i])
            i += 1
            continue
        start = i - 1
        while start >= 0 and not ends(start):
            start -= 1
        end = i + 1
        while end < n and not ends(end):
            end += 1
        in_clause = sum(1 for k in range(start + 1, end) if (em(k) or en(k)) and breaks(k))
        words_before = sum(1 for w in "".join(c[start + 1:i]).split() if any(ch.isalnum() for ch in w))
        b = i - 1
        while b >= 0 and c[b].isspace():
            b -= 1
        a = i + 1
        while a < n and c[a].isspace():
            a += 1
        opens = all(ch.isspace() or ch in "#>*_+-" for ch in c[:i])
        if not opens:
            while out and out[-1].isspace():
                out.pop()
                own.pop()
        if opens or a >= n:
            rep = ""
        elif b >= 0 and c[b] in "([{\u201C\u2018\"":
            rep = ""
        elif c[a] in ",.;:!?)]}":
            rep = ""
        elif b >= 0 and c[b] in ":;,.!?":
            rep = " "
        elif in_clause >= 2 or (words_before > 6 and not label(start + 1, i)):
            rep = ", "
        else:
            rep = ": "
        for ch in rep:
            out.append(ch)
            own.append(owner[i])
        i = a
    return out, own


def no_long_dashes(text):
    """The same words without long dashes, for a plain or Markdown string."""
    if not isinstance(text, str) or not ANY_RE.search(text):
        return text
    lines = []
    for line in text.split("\n"):
        if ANY_RE.search(line):
            c = list(line)
            line = "".join(_strip(c, [0] * len(c))[0])
        lines.append(line)
    return "\n".join(lines)


INLINE_TAGS = {"b", "i", "em", "strong", "span", "a", "code", "sup", "sub", "small", "q", "mark", "u", "cite", "abbr", "bdi", "wbr"}
TAG_RE = re.compile(r"(<[^>]*>)")
TAG_NAME_RE = re.compile(r"</?\s*([a-zA-Z0-9]+)")


def html_no_long_dashes(doc, esc):
    """The same page without long dashes. Words that run through inline tags (bold, links) are read as one
    stretch, so a label in bold before a dash still gets its colon. Scripts and styles are left alone."""
    if not ANY_RE.search(doc):
        return doc
    toks = TAG_RE.split(doc)
    run, skip = [], None

    def flush():
        nonlocal run
        if run and any(ANY_RE.search(toks[k]) for k in run):
            c, owner = [], []
            for k in run:
                t = html.unescape(toks[k])
                c.extend(t)
                owner.extend([k] * len(t))
            out, own = _strip(c, owner)
            buf = {k: [] for k in run}
            for ch, k in zip(out, own):
                buf[k].append(ch)
            for k in run:
                toks[k] = esc("".join(buf[k]))
        run = []

    for k, t in enumerate(toks):
        if k % 2 == 0:
            if skip is None and t:
                run.append(k)
            continue
        m = TAG_NAME_RE.match(t)
        name = m.group(1).lower() if m else ""
        closing = t.startswith("</")
        if skip:
            if closing and name == skip:
                skip = None
            continue
        if name in ("script", "style") and not closing:
            flush()
            skip = name
            continue
        if name not in INLINE_TAGS:
            flush()
        if ANY_RE.search(t):     # a dash inside an attribute (a label read aloud, a tooltip)
            t = re.sub(rf"(?<=\S)[{EN}](?=\S)", "-", t)
            toks[k] = re.sub(rf"\s*[{EM}{EN}]\s*", ", ", t)
    flush()
    return "".join(toks)


# ---------------------------------------------------------------- internal wording

SENT_END = re.compile(r"[.!?][\"\u201D\u2019)\]*]*\s+(?=[A-Z\u201C\"\u2018(\[*\u0A00-\u0A7F])")

# Names of working files, lists and earlier notes. Case matters for the first group: "akhar" is also the
# Gurbani word for a letter, and "C12" is a note number only when written so.
DROP_CS = re.compile(
    r"SGGS-VER|\bVER-\d|\biPhone\b|\bstd \d|"
    r"\bAkhar(?:\u2019s|'s)?\s+(?:iPhone|PDF|SGGS|conversion|transcription|Question|witness|corpus|std|app)\b|"
    r"\bGAT-\d|\bC\d{1,2}\b|\bAQ-[0-9a-f]{4}|\bSTUDY-|"
    r"\bCodex\b|\bClaude\b|ChatGPT|\bAI\b|\bLLM\b")
DROP_CI = re.compile(
    r"sri\s*granth|gurbani\s*school|https?://|www\.|archiv|\bretained study|\bqueue[ds]?\b|\buser\b|"
    r"\bstud(?:y|ies) \d+\b|evidence records?|language model", re.I)
# A sentence that only makes sense beside a dropped one about two copies of the text.
FOLLOW = re.compile(r"\bwitness(?:es)?\b|\bquot(?:e|ation|ations)\b[^.]*\bfollows?\b", re.I)
COPIES = re.compile(r"SGGS-VER|\bVER-\d|\biPhone\b|\bstd \d|\bAkhar(?:\u2019s|'s)?\s|sri\s*granth", re.I)

SUBS = [
    (re.compile(r"\s+on (?:unnumbered )?PDF pages? \d+(?: and \d+)?"), ""),
    (re.compile(r",\s*PDF pages? \d+(?: and \d+)?,\s+(?=[a-z])"), " "),
    (re.compile(r",?\s*\(?PDF pages? \d+(?: and \d+)?\)?"), ""),
    (re.compile(r",?\s*records? p\d{3,4}-v\d{3,4}(?:[\u2013-](?:p\d{3,4}-v)?\d{3,4})?"), ""),
    (re.compile(r"\s+from the Akhar SGGS witness"), ""),
    # the scanned printing is "the printed text" on the pages, whatever a study calls its file
    (re.compile(r"\bthe PDF forms\b"), "the printed forms"),
    (re.compile(r"\b(its|the) PDF page\b"), r"\1 file page"),
    (re.compile(r"\b([Tt])he local PDF prints\b"), r"\1he printed text has"),
    (re.compile(r"\b((?:[Tt]he|[Tt]his|a single)\s+)(?:pinned |supplied |local )?PDF\b"), r"\1printed text"),
    (re.compile(r"\bpinned (?=print|witness|corpus)"), ""),
    (re.compile(r"\bthe Akhar question\b"), "the question"),
]
BOLD_ONLY = re.compile(r"\*\*[^*]+\*\*[.:]?")


def flagged(text):
    """The first internal name in a piece of shown text, or None."""
    m = DROP_CS.search(text) or DROP_CI.search(text)
    return m.group(0) if m else None


def _sentences(p):
    out, last = [], 0
    for m in SENT_END.finditer(p):
        out.append(p[last:m.end()])
        last = m.end()
    out.append(p[last:])
    return [s for s in out if s]


def scrub_paragraph(p, dropped):
    """One paragraph, list item or single value, without the sentences that name internal files."""
    for rx, new in SUBS:
        p = rx.sub(new, p)
    if not flagged(p):
        return p
    lead = re.match(r"\s*(?:[-*]\s+|\d+\.\s+)?", p).group(0)
    sents = _sentences(p[len(lead):])
    copies = any(COPIES.search(s) for s in sents if flagged(s))
    kept = []
    for s in sents:
        if flagged(s) or (copies and FOLLOW.search(s)):
            dropped.append(s.strip())
        else:
            kept.append(s)
    body = "".join(kept).strip()
    if BOLD_ONLY.fullmatch(body):     # a bare label whose sentence has gone
        dropped.append(body)
        body = ""
    return (lead + body) if body else ""


def scrub_text(text, dropped):
    """A study's Markdown, or any other shown text, line by line. Table rows and headings are not cut up:
    a name left in one of them is reported by the builder, to be handled in that study's "replace" list."""
    if not isinstance(text, str) or not text:
        return text
    out = []
    for line in text.split("\n"):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("|"):
            if s.startswith("|"):
                for rx, new in SUBS:
                    line = rx.sub(new, line)
            out.append(line)
            continue
        new = scrub_paragraph(line, dropped)
        if new or not s:
            out.append(new)
    return "\n".join(out)


# Which values an entry of each structured list cannot do without. If one of them is trimmed away the
# entry goes; any other emptied value is simply left out of the entry.
NEEDED = {
    "grammatical_alternatives": ("reading",), "living_glossary": ("term", "here"),
    "objections": ("objection",), "voice_map": ("unit", "voice"),
    "misreads_and_guards": ("misread",), "verse_dependencies": (),
}
ANSWERS = ("reply", "response", "test")


def scrub_list(key, items, dropped):
    if not isinstance(items, list):
        return items
    out = []
    for it in items:
        if isinstance(it, str):
            t = scrub_paragraph(it, dropped)
            if t:
                out.append(t)
        elif isinstance(it, dict):
            new = {}
            for k, v in it.items():
                new[k] = scrub_paragraph(v, dropped) if isinstance(v, str) else v
            need = [k for k in NEEDED.get(key, ()) if k in it]
            if key == "objections":
                need += [k for k in ANSWERS if k in it]
            if any(not new.get(k) for k in need):
                dropped.extend(str(v) for k, v in new.items() if v and isinstance(v, str))
                continue
            out.append({k: v for k, v in new.items() if v or not isinstance(it[k], str) or not it[k]})
        else:
            out.append(it)
    return out
