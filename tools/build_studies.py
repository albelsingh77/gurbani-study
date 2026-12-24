#!/usr/bin/env python3
"""Build Gurbani Study question pages from the Akhar question-studies database.

    python3 tools/build_studies.py /path/to/akhar_question_studies.sqlite
    python3 tools/build_studies.py /path/to/db.sqlite --outline   # list each study's sections, to write a plan from

The database is opened read-only and is never changed. For every answered question the
builder writes q/<slug>/1.html … n.html and the index assets/lib-studies.js.

How a study is cut into pages comes from a plan in studies/<slug>.json. A study with no
plan still gets pages, cut automatically at its headings. Study text and Gurbani are
taken from the database as they stand; nothing is retyped.
"""
import argparse, hashlib, html, json, pathlib, re, sqlite3, sys
import xml.etree.ElementTree as ET

import housestyle
import visuals

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLANS = ROOT / "studies"
GUR = "਀-੿‌‍"
VERSE_RE = re.compile(rf"^[{GUR} ]+॥(?:[੦-੯]+॥)*(?: ?ਰਹਾਉ(?: ਦੂਜਾ)? ॥)?$")
GONLY_RE = re.compile(rf"[{GUR} ./…]+")
GWORD_RE = re.compile(rf"[{GUR}]+")
FONTS = ("https://fonts.googleapis.com/css2?family=Literata:ital,opsz,wght@0,7..72,400..700;1,7..72,400..600"
         "&family=Noto+Serif+Gurmukhi:wght@400..700&family=Tiro+Gurmukhi&display=swap")
warnings = []


def warn(msg):
    warnings.append(msg)


def esc(s):
    return html.escape(str(s), quote=True)


def gnum(n):
    return "".join(chr(0x0A66 + int(d)) for d in str(n))


def ang_cite(angs):
    """Citation as the pages give it: "SGGS Ang 4", or "SGGS Angs 1–2". No website is named."""
    angs = sorted({int(a) for a in angs})
    return "SGGS Ang" + ("s " if len(angs) > 1 else " ") + "–".join(str(a) for a in angs)


# ---------------------------------------------------------------- markdown

INLINE_RE = re.compile(r"\*\*(.+?)\*\*|\[([^\]]+)\]\((https?://[^)\s]+)\)|(?<![*\w])\*(?!\s)([^*]+?)(?<!\s)\*(?![*\w])")


def inline(text):
    out, pos = [], 0
    for m in INLINE_RE.finditer(text):
        out.append(esc(text[pos:m.start()]))
        if m.group(1) is not None:
            out.append(f"<strong>{inline(m.group(1))}</strong>")
        elif m.group(2) is not None:
            out.append(f'<a href="{esc(m.group(3))}">{esc(m.group(2))}</a>')
        else:
            out.append(f"<em>{esc(m.group(4))}</em>")
        pos = m.end()
    out.append(esc(text[pos:]))
    return "".join(out)


def is_verse(line):
    return bool(VERSE_RE.match(line.strip()))


def parse_md(md):
    """Return (lead_blocks, sections). A block is (kind, value): p, verse, ul, h3, quote, table."""
    lead, sections = [], []
    cur = lead
    para, items = [], []

    def flush():
        nonlocal para, items
        if para:
            cur.append(("p", " ".join(para)))
            para = []
        if items:
            cur.append(("ul", items))
            items = []

    lines = md.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        if not s:
            flush()
            i += 1
            continue
        if s.startswith("# ") and not sections and not lead and not para:
            i += 1
            continue
        if s.startswith("## "):
            flush()
            cur = []
            sections.append({"h": s[3:].strip(), "blocks": cur})
            i += 1
            continue
        if s.startswith("### "):
            flush()
            cur.append(("h3", s[4:].strip()))
            i += 1
            continue
        if s.startswith(">"):
            flush()
            q = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q.append(lines[i].strip()[1:].strip())
                i += 1
            q = [x for x in q if x]
            if q and all(is_verse(x) for x in q):
                cur.append(("verse", q))
            elif q:
                cur.append(("quote", " ".join(q)))
            continue
        if s.startswith("|") and s.endswith("|") and len(s) > 2:
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            if rows:
                cur.append(("table", rows))
            continue
        if is_verse(s):
            flush()
            v = []
            while i < len(lines):
                t = lines[i].strip()
                if is_verse(t):
                    v.append(t)
                    i += 1
                elif not t:
                    j = i
                    while j < len(lines) and not lines[j].strip():
                        j += 1
                    if j < len(lines) and is_verse(lines[j].strip()):
                        i = j
                    else:
                        break
                else:
                    break
            cur.append(("verse", v))
            continue
        if s.startswith("- "):
            if para:
                flush()
            items.append(s[2:].strip())
            i += 1
            continue
        if items:
            flush()
        para.append(s)
        i += 1
    flush()
    return lead, sections


SOURCE_LINE_RE = re.compile(r"(?m)^Source: https?://\S+[ \t]*\n?")
SOURCE_LINK_RE = re.compile(r"\[Primary text\]\(https?://[^)]+\)\.?\s*")


def scrub_sources(md):
    """A study may note the web page each passage was read from. The pages cite "SGGS Ang x"
    and name no website, so those notes are dropped before the text is cut into pages."""
    return SOURCE_LINK_RE.sub("", SOURCE_LINE_RE.sub("", md))


P_RE = re.compile(r"(?<![A-Za-z0-9])P(\d{1,2})(?![A-Za-z0-9])")


def expand_p(text):
    """Some studies write "P31" for pauri 31. A plan can ask for the word to be written out."""
    def sub(m):
        before = text[:m.start()]
        if before.endswith("/"):
            return m.group(1)
        return ("Pauri " if not before.strip() or before.rstrip()[-1] in ".:?!" else "pauri ") + m.group(1)
    return P_RE.sub(sub, text)


def deep_map(v, fn):
    if isinstance(v, str):
        return fn(v)
    if isinstance(v, list):
        return [deep_map(x, fn) for x in v]
    if isinstance(v, dict):
        return {k: deep_map(x, fn) for k, x in v.items()}
    return v


def clean_heading(h):
    return re.sub(r"^\d+\.\s*", "", h).strip()


LABEL_RE = re.compile(r"[^.!?]*\bAng\s*\d+[^.!?]*:?")


def is_label(text):
    t = text.replace("**", "").strip()
    return len(t) < 140 and bool(LABEL_RE.fullmatch(t))


# ---------------------------------------------------------------- study

class Study:
    pass


def load_studies(db):
    c = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
    c.row_factory = sqlite3.Row
    qs = c.execute("select * from questions order by queue_order").fetchall()
    kids = {}
    for q in qs:
        if q["question_kind"] == "followup":
            kids.setdefault(q["source_entry_id"], []).append(q["question_id"])
    canon = {}
    for r in c.execute("select text_gurmukhi, ang, pauri_no, composition_id from src_text_lines"):
        canon.setdefault(r["text_gurmukhi"].strip(), (r["ang"], r["pauri_no"], r["composition_id"]))
    comps = {r["id"]: r["title_gurmukhi"] for r in c.execute("select id, title_gurmukhi from src_compositions")}
    studies = []
    for q in qs:
        s = c.execute("select * from current_answers where question_id=?", (q["question_id"],)).fetchone()
        if not s:
            continue
        st = Study()
        st.qid, st.kind, st.question = q["question_id"], q["question_kind"], q["question_text"].strip()
        st.entry, st.parent_qid = q["source_entry_id"], q["parent_question_id"]
        st.queue = q["queue_order"]
        m = re.search(r"(\d+)", st.entry)
        st.entry_n = int(m.group(1)) if m else q["queue_order"]
        st.n = str(st.entry_n) if st.kind == "central" else f"{st.entry_n}.{kids[st.entry].index(st.qid) + 1}"
        st.title, st.rev, st.status = s["title"], s["revision_no"], s["resolution_status"]
        st.agreed, st.present = bool(s["user_agreed"]), s["present_understanding"].strip()
        st.payload = json.loads(s["payload_json"])
        st.md = scrub_sources(s["answer_markdown"])
        st.lead, st.sections = parse_md(st.md)
        st.evidence = []
        for e in c.execute("select * from study_evidence where study_id=? order by sequence_no", (s["study_id"],)):
            if hashlib.sha256(e["text_gurmukhi"].encode()).hexdigest() != e["text_sha256"]:
                raise SystemExit(f"Checksum mismatch in evidence {e['evidence_id']}: the stored verse text has changed.")
            st.evidence.append({"label": e["location_label"], "ang": e["ang"], "comp": e["composition_label"],
                                "role": e["evidence_role"],
                                "lines": [x.strip() for x in e["text_gurmukhi"].split("\n") if x.strip()]})
        il = c.execute("select * from illustrations where study_id=? order by created_at desc limit 1", (s["study_id"],)).fetchone()
        st.figure = None
        if il and il["mime_type"] == "image/svg+xml":
            st.figure = {"title": il["title"], "caption": il["caption"], "alt": il["alt_text"],
                         "guard": il["interpretive_guard"], "svg": bytes(il["content_blob"]).decode("utf-8")}
        st.followups = [r[0] for r in c.execute("select question_text from followup_questions where study_id=? order by sequence_no", (s["study_id"],))]
        studies.append(st)
    meta = {
        "central": sum(1 for q in qs if q["question_kind"] == "central"),
        "followups": sum(1 for q in qs if q["question_kind"] == "followup"),
        "studied": len(studies),
    }
    vocab = set()
    for t in canon:
        vocab.update(GWORD_RE.findall(t))
    for st in studies:
        vocab.update(GWORD_RE.findall(st.md))
        vocab.update(GWORD_RE.findall(json.dumps(st.payload, ensure_ascii=False)))
        for e in st.evidence:
            for ln in e["lines"]:
                vocab.update(GWORD_RE.findall(ln))
    return studies, meta, canon, comps, vocab


# ---------------------------------------------------------------- verses

def find_unit(st, label):
    hits = [e for e in st.evidence if e["label"].lower() == label.lower()]
    if len(hits) != 1:
        hits = [e for e in st.evidence if e["label"].lower().startswith(label.lower())]
    if len(hits) != 1:
        raise SystemExit(f"{st.slug}: verse label {label!r} matches {len(hits)} evidence units: {[e['label'] for e in st.evidence]}")
    return hits[0]


def locate(st, lines, all_studies, canon):
    """Find where a block of verse lines comes from: list of (unit, count) segments."""
    def segs_in(pool):
        segs, i = [], 0
        while i < len(lines):
            best = None
            for u in pool:
                for off, ul in enumerate(u["lines"]):
                    if ul == lines[i]:
                        n = 0
                        while i + n < len(lines) and off + n < len(u["lines"]) and u["lines"][off + n] == lines[i + n]:
                            n += 1
                        if not best or n > best[1]:
                            best = (u, n)
            if not best:
                return None
            segs.append(best)
            i += best[1]
        return segs
    segs = segs_in(st.evidence)
    if not segs:
        segs = segs_in([e for s in all_studies for e in s.evidence])
    if segs:
        return [(u["label"], u["ang"], u["comp"]) for u, _ in segs]
    found = [canon.get(ln) for ln in lines]
    if all(found):
        return [((f"Pauri {p}" if p else ""), a, c) for a, p, c in found]
    return None


def unit_of(lab, comp=""):
    """Which unit a passage belongs to, read from its evidence label: (kind, number)."""
    m = re.search(r"pauri\s+(\d+)", lab, re.I)
    if m:
        return "pauri", int(m.group(1))
    m = re.search(r"ਪਉੜੀ\s+([੦-੯]+)", lab)
    if m:
        return "pauri", int("".join(str(ord(d) - 0x0A66) for d in m.group(1)))
    m = re.search(r"ashtpadi\s+(\d+)", lab, re.I)
    if m:
        return "ashtpadi", int(m.group(1))
    m = re.search(r"ਅਸਟਪਦੀ\s+([੦-੯]+)", comp or "")
    if m:
        return "ashtpadi", int("".join(str(ord(d) - 0x0A66) for d in m.group(1)))
    if "opening salok" in lab.lower():
        return "opening salok", None
    if "salok" in lab.lower() or "ਸਲੋਕੁ" in lab:
        return "closing salok", None
    return "", None


def caption(where, comps):
    if not where:
        return ""
    comp = where[0][2] or ""
    comp = comps.get(comp, comp)
    comp = "ਜਪੁ" if comp.startswith("ਜਪੁ") else "Preamble" if comp == "SGGS preamble" else comp.split(" — ")[0]
    angs = sorted({a for _, a, _ in where})
    pauris = []
    for lab, _, c in where:
        kind, num = unit_of(lab, comps.get(c, c))
        tag = {"pauri": "ਪਉੜੀ", "ashtpadi": "ਅਸਟਪਦੀ"}.get(kind, "ਸਲੋਕੁ" if kind else "") + (" " + gnum(num) if num else "")
        if tag and tag not in pauris:
            pauris.append(tag)
    bits = [comp] + ([pauris[0]] if len(pauris) == 1 else []) + ["ਅੰਗ " + "–".join(gnum(a) for a in angs)]
    return f"<figcaption><b>{esc(', '.join(b for b in bits if b))}</b><span>{esc(ang_cite(angs))}</span></figcaption>"


def line_sources(st, lines, studies, canon, comps):
    """For the lines shown under a question on the home page: where each one belongs,
    and how it sits to the line before it when both come from the same pauri."""
    pool = [e for x in [st] + [y for y in studies if y is not st] for e in x.evidence]

    def tag(lab, comp):
        kind, num = unit_of(lab, comp)
        return kind + (f" {num}" if num else "")

    out, prev = [], None
    for ln in lines:
        u = next((e for e in pool if ln in e["lines"]), None)
        if u:
            lab, ang, comp = u["label"], u["ang"], u["comp"] or ""
        elif ln in canon:
            a, pn, c = canon[ln]
            lab, ang, comp = (f"Pauri {pn}" if pn else ""), a, comps.get(c, c) or ""
        else:
            warn(f"{st.slug}: no source found for the headline line {ln!r}")
            out.append("")
            prev = None
            continue
        name = "Jap" if comp.startswith("ਜਪੁ") else "Sukhmani" if "ਸੁਖਮਨੀ" in comp else comp.split(" — ")[0]
        unit, note = tag(lab, comp), ""
        if prev and unit and prev[1:3] == (unit, name):
            pl, pu = prev[0], prev[3]
            kind = "salok" if "salok" in unit else unit.split(" ")[0]
            if u and pu is u:
                i, j = u["lines"].index(pl), u["lines"].index(ln)
                note = "the next line" if j == i + 1 else (f"later in the same {kind}" if j > i else f"earlier in the same {kind}")
            elif u and pu and pu["lines"][-1] == pl and u["lines"][0] == ln:
                note = "the next line"
        out.append(", ".join(b for b in (name, unit, ang_cite([ang]), note) if b))
        prev = (ln, unit, name, u)
    return out


def mark(line, hl):
    out = esc(line)
    for w in hl or []:
        out = re.sub(rf"(?<![{GUR}]){re.escape(esc(w))}(?![{GUR}])", lambda m: f'<span class="hl">{m.group(0)}</span>', out)
    return out


LINE_ID_RE = re.compile(r"\s+·\s+p\d{3,4}-v\d{3,4}$")


def short_comp(label):
    """A newer study names a composition in a phrase ("Bilaval Mahala 1, Ghar 10, Jat Thiti, Angs 838–840").
    Under a quotation only its name is wanted: the leading parts that are names, not description."""
    t = LINE_ID_RE.sub("", label or "").strip()
    if re.match(r"(?:Japu|Japji|Jap)\b", t):
        return "ਜਪੁ"
    segs = [s.strip() for s in t.split(",") if s.strip()]
    keep = segs[:1]
    for s in segs[1:]:
        words = s.split()
        named = all(w[:1].isupper() or (w.isdigit() and i and words[i - 1][:1].isupper()) for i, w in enumerate(words))
        if not named or len(words) > 3 or words[0] in ("Ang", "Angs", "Rahao"):
            break
        keep.append(s)
    return ", ".join(keep)


def caption_lines(where, lines, env):
    """Caption for lines found in one-line verse records. The unit (pauri) is given only when it is certain:
    for Jap from the canonical lines, elsewhere when the record's label names exactly one pauri."""
    names = []
    for lab, _, comp in where:
        n = short_comp(comp or lab)
        if n and n not in names:
            names.append(n)
    angs = sorted({a for _, a, _ in where})
    tags = set()
    for lab, _, _ in where:
        t = LINE_ID_RE.sub("", lab)
        ps = re.findall(r"\bpauri\s+(\d+)\b", t, re.I)
        plain = len(ps) == 1 and not re.search(r"pauris|salok|through|\bto\b|–|-\d", t, re.I)
        tags.add(int(ps[0]) if plain else None)
    if names == ["ਜਪੁ"] and tags == {None}:
        tags = set()
        for ln in lines:
            hit = env["canon"].get(ln)
            tags.add(hit[1] if hit and (env["comps"].get(hit[2]) or "").startswith("ਜਪੁ") else None)
    num = tags.pop() if len(tags) == 1 else None
    if names == ["ਜਪੁ"]:
        bits = ["ਜਪੁ"] + (["ਪਉੜੀ " + gnum(num)] if num else []) + ["ਅੰਗ " + "–".join(gnum(a) for a in angs)]
    else:
        bits = [" / ".join(names)] + ([f"pauri {num}"] if num else [])
    return f"<figcaption><b>{esc(', '.join(b for b in bits if b))}</b><span>{esc(ang_cite(angs))}</span></figcaption>"


def verse_html(lines, cap, hl=None, heading=None, small=None):
    """lines: verse lines, or a list of groups of lines (passages from one place, shown under one caption)."""
    groups = lines if lines and isinstance(lines[0], list) else [lines]
    count = sum(len(g) for g in groups)
    cls = "verse sm" if (small if small is not None else count > 8) else "verse"
    h = f"<h3>{inline(heading)}</h3>" if heading else ""
    brk = ' class="brk"'
    body = "".join(f"<p{brk if gi and li == 0 else ''}>{mark(ln, hl)}</p>"
                   for gi, g in enumerate(groups) for li, ln in enumerate(g))
    return f'<figure class="{cls}">{h}<blockquote lang="pa">{body}</blockquote>{cap}</figure>'


def verse_part(st, spec, env):
    u = find_unit(st, spec["verse"])
    lines = u["lines"]
    where = [(u["label"], u["ang"], u["comp"])]
    if "join" in spec:
        u2 = find_unit(st, spec["join"])
        lines = lines + u2["lines"]
        where.append((u2["label"], u2["ang"], u2["comp"]))
    if "lines" in spec:
        a, b = spec["lines"]
        lines = lines[a - 1:b]
        if not lines:
            raise SystemExit(f"{st.slug}: empty line range {spec['lines']} for {spec['verse']!r}")
    cap = caption(where, env["comps"])
    return verse_html(lines, cap, spec.get("hl"), spec.get("h"), spec.get("small"))


# ---------------------------------------------------------------- blocks

WORD_RE = re.compile(rf"([{GUR}][{GUR} /]*?)\s*(?:—|:)\s+(.+)", re.S)


def render_blocks(blocks, st, env, style=None):
    out, verses = [], []      # verses: [index of last block, caption, groups, place in out]
    for i, (kind, val) in enumerate(blocks):
        nxt = blocks[i + 1] if i + 1 < len(blocks) else None
        prev = blocks[i - 1] if i else None
        if kind == "p":
            if nxt and nxt[0] == "verse" and is_label(val):
                continue
            if prev and prev[0] == "verse" and "Ang" in val and (val.startswith("—") or is_label(val.rstrip("."))):
                continue
            m = re.match(r"\*\*(.+?)\*\*\s*(.+)", val, re.S)
            w = WORD_RE.match(re.sub(r"^\*\*(.+?):?\*\*:?\s*(?:—\s*)?", r"\1 — ", val)) if style == "words" else None
            if w:
                bits = re.split(r"\s+(Metaphor|Illustrative metaphor|Illustrative analogy|Illustration|Analogy|Guard|State of being|State):\s+", w.group(2))
                body = f"<p>{inline(bits[0])}</p>" + "".join(
                    f"<p><b>{esc(label(k.lower().replace(' ', '_')))}.</b> {inline(t[:1].upper() + t[1:])}</p>" for k, t in zip(bits[1::2], bits[2::2]))
                out.append(f'<div class="word"><h3 lang="pa">{esc(w.group(1))}</h3><div>{body}</div></div>')
            elif style == "ask" and m:
                out.append(f'<details class="ask"><summary>{inline(m.group(1))}</summary><div><p>{inline(m.group(2))}</p></div></details>')
            else:
                out.append(f"<p>{inline(val)}</p>")
        elif kind == "verse":
            where = locate(st, val, env["studies"], env["canon"])
            if not where:
                warn(f"{st.slug}: verse block not found in the evidence or canonical lines: {val[0]}")
            if where and any(LINE_ID_RE.search(lab) for lab, _, _ in where):
                cap = caption_lines(where, val, env)
            else:
                cap = caption(where, env["comps"])
            if env.get("auto") and verses and verses[-1][0] == i - 1 and verses[-1][1] == cap:
                verses[-1][0] = i
                verses[-1][2].append(val)
                out[verses[-1][3]] = verse_html(verses[-1][2], cap)
            else:
                verses.append([i, cap, [val], len(out)])
                out.append(verse_html(val, cap))
        elif kind == "ul":
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in val) + "</ul>")
        elif kind == "h3":
            out.append(f"<h3>{inline(val)}</h3>")
        elif kind == "quote":
            out.append(f'<div class="voice"><p>{inline(val)}</p></div>')
        elif kind == "table":
            cell = lambda c: f'<td class="g" lang="pa">{esc(c)}</td>' if GONLY_RE.fullmatch(c) else f"<td>{inline(c)}</td>"
            out.append('<div class="scroll"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in val[0]) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(cell(c) for c in r) + "</tr>" for r in val[1:]) + "</tbody></table></div>")
    return "".join(out)


def find_section(st, name):
    key = name.lower()
    hits = [s for s in st.sections if clean_heading(s["h"]).lower().startswith(key)]
    if len(hits) != 1:
        raise SystemExit(f"{st.slug}: heading {name!r} matches {len(hits)} sections: {[s['h'] for s in st.sections]}")
    return hits[0]


def select(blocks, part, st, used_key, env):
    idx = list(range(len(blocks)))
    if "paras" in part:
        a, b = part["paras"]
        idx = idx[a:b + 1]
    if not idx:
        raise SystemExit(f"{st.slug}: no blocks selected by {part}")
    env["used"].setdefault(used_key, set()).update(idx)
    out = [blocks[i] for i in idx]
    if "until" in part or "since" in part:
        if len(out) != 1 or out[0][0] != "p":
            raise SystemExit(f"{st.slug}: until/since needs exactly one paragraph: {part}")
        t = out[0][1]
        if "since" in part:
            k = t.find(part["since"])
            if k < 0:
                raise SystemExit(f"{st.slug}: 'since' text not found: {part['since']!r}")
            t = t[k:]
        if "until" in part:
            k = t.find(part["until"])
            if k < 0:
                raise SystemExit(f"{st.slug}: 'until' text not found: {part['until']!r}")
            t = t[:k + len(part["until"])]
        out = [("p", t.strip())]
    return out


# ---------------------------------------------------------------- structured sections

LABELS = {
    "reading": "Reading", "alternatives": "Readings kept open", "alternative": "Another reading",
    "present_preference": "Present preference", "preferred": "Present preference", "confidence": "Confidence",
    "guard": "Guard", "working_understanding": "Working sense", "living_definition": "Living sense",
    "metaphor": "Picture", "state_of_being": "State", "state": "State", "function": "What it does",
    "lines": "Lines", "unit": "Unit", "voice_and_addressee": "Voice and addressee", "voice": "Voice",
    "agents": "Who acts", "agent": "Who acts", "ending_constraint": "What the ending checks",
    "anchor": "Anchor", "addressee": "Addressee", "mood": "Mood", "speaker": "Speaker",
    "from": "From", "to": "To", "relation": "Relation", "relationship": "Relation", "observation": "What is written",
    "pivot": "Closing line", "sense": "Sense", "illustration": "Picture", "analysis": "Reading",
    "stanzas_2_7": "Stanzas 2 to 7", "illustrative_metaphor": "Picture", "illustrative_analogy": "Picture",
    "analogy": "Picture", "experiential_marker": "Marker", "role": "What it does", "agency": "Who acts",
    "definition": "Sense", "reply": "Reply",
}
ORDER = ["observation", "reading", "alternatives", "preferred", "alternative", "present_preference", "confidence", "guard",
         "working_understanding", "living_definition", "metaphor", "state_of_being", "state"]


def as_items(v, head, body):
    """Some studies store a section as {heading: text}; turn that into the usual list of entries."""
    if isinstance(v, dict):
        return [{head: k, body: x} for k, x in v.items()]
    return v


def label(k):
    return LABELS.get(k, k.replace("_", " ").capitalize())


def val_html(v):
    if isinstance(v, list):
        return "<ol>" + "".join(f"<li>{inline(str(x))}</li>" for x in v) + "</ol>"
    return inline(str(v))


def pick(seq, which, st, name):
    if which in ("all", True, None):
        return list(seq)
    try:
        return [seq[i] for i in which]
    except IndexError:
        raise SystemExit(f"{st.slug}: {name} index out of range in {which}; there are {len(seq)} items")


def grammar_html(items):
    out = []
    for it in items:
        if not isinstance(it, dict):
            out.append(f"<div><p>{inline(str(it))}</p></div>")
            continue
        if set(it) == {"basis", "reading"}:      # a named reading and what it rests on
            out.append(f'<div><h4 class="en">{inline(str(it["reading"]))}</h4><p>{inline(str(it["basis"]))}</p></div>')
            continue
        head = next((k for k in ("form", "construction", "expression", "term", "unit") if k in it), None)
        keys = [k for k in ORDER if k in it] + [k for k in it if k not in ORDER and k != head]
        rows = "".join(f"<dt>{esc(label(k))}</dt><dd>{val_html(it[k])}</dd>" for k in keys)
        h4 = '<h4 lang="pa">' + inline(str(it[head])) + "</h4>" if head else ""
        out.append(f"<div>{h4}<dl>{rows}</dl></div>")
    return '<div class="gram">' + "".join(out) + "</div>"


GLOSS_MAIN = ("working_understanding", "living_definition", "living_sense", "sense", "definition", "here")


def glossary_html(items):
    out = []
    for it in items:
        main = next((it[k] for k in GLOSS_MAIN if k in it), "")
        extra = "".join(f"<p><b>{esc(label(k))}.</b> {inline(str(v))}</p>" for k, v in it.items()
                        if k not in ("term", "word") + GLOSS_MAIN)
        out.append(f'<div class="word"><h3 lang="pa">{inline(str(it.get("term") or it.get("word") or ""))}</h3><div><p>{inline(str(main))}</p>{extra}</div></div>')
    return "".join(out)


def misreads_html(items):
    if items and all(isinstance(it, str) for it in items):
        return "<ul>" + "".join(f"<li>{inline(it)}</li>" for it in items) + "</ul>"
    out = []
    for it in items:
        if isinstance(it, dict):
            wrong = it.get("misread") or it.get("objection") or ""
            right = it.get("guard") or it.get("response") or ""
            out.append(f'<div class="struck"><q>{inline(str(wrong))}</q><small>{inline(str(right))}</small></div>')
        else:
            out.append(f"<p>{inline(str(it))}</p>")
    return "".join(out)


def objections_html(items):
    if items and all(isinstance(it, str) for it in items):
        return "<ul>" + "".join(f"<li>{inline(it)}</li>" for it in items) + "</ul>"
    out = []
    for it in items:
        if isinstance(it, dict):
            out.append(f'<details class="ask"><summary>{inline(str(it.get("objection", "")))}</summary><div><p>{inline(str(it.get("response") or it.get("reply") or it.get("test") or ""))}</p></div></details>')
        else:
            out.append(f"<p>{inline(str(it))}</p>")
    return "".join(out)


def pauri_label(x):
    """A bare number, or a range of numbers, names a pauri of Jap."""
    t = str(x).strip()
    if re.fullmatch(r"\d+", t):
        return "Pauri " + t
    if re.fullmatch(r"\d+\s*[–-]\s*\d+", t):
        return "Pauris " + t
    return x


def table_html(v):
    if isinstance(v, dict):
        rows = "".join(f"<tr><th scope=\"row\">{esc(pauri_label(label(k)))}</th><td>{val_html(x)}</td></tr>" for k, x in v.items())
        return f'<div class="scroll"><table class="kv">{rows}</table></div>'
    if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
        keys = list(v[0].keys())
        keys = [k for k in ("unit", "from", "to") if k in keys] + [k for k in keys if k not in ("unit", "from", "to")]
        show = lambda k, x: pauri_label(x) if k in ("unit", "from", "to") else x
        head = "".join(f"<th>{esc(label(k))}</th>" for k in keys)
        rows = "".join("<tr>" + "".join(f"<td>{val_html(show(k, x.get(k, '')))}</td>" for k in keys) + "</tr>" for x in v)
        return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
    if isinstance(v, list):
        return "<ul>" + "".join("<li>" + inline(re.sub(r"^P([0-9]+):", lambda m: "Pauri " + m.group(1) + ":", str(x))) + "</li>" for x in v) + "</ul>"
    return f"<p>{inline(str(v))}</p>"


# ---------------------------------------------------------------- the study's drawing

SVG_NS = "http://www.w3.org/2000/svg"
SHAPES = {"rect", "circle", "ellipse", "polygon", "polyline"}
STROKES = {"path", "line"}
ALLOWED = SHAPES | STROKES | {"svg", "g", "text", "tspan", "title", "desc"}


NAMED = {"white": "ffffff", "black": "000000", "gray": "808080", "grey": "808080", "silver": "c0c0c0",
         "lightgray": "d3d3d3", "lightgrey": "d3d3d3", "darkgray": "a9a9a9", "darkgrey": "a9a9a9",
         "whitesmoke": "f5f5f5", "ivory": "fffff0", "beige": "f5f5dc", "red": "ff0000", "orange": "ffa500",
         "gold": "ffd700", "brown": "a52a2a", "navy": "000080", "blue": "0000ff", "green": "008000",
         "teal": "008080", "currentcolor": "000000"}


def to_hex(col):
    """A 6-digit hex string for a colour written as #rgb, #rrggbb, rgb(r,g,b) or a common name; None if unknown."""
    c = col.strip().lower()
    if c in NAMED:
        return NAMED[c]
    m = re.fullmatch(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+).*\)", c)
    if m:
        return "".join(f"{min(255, int(v)):02x}" for v in m.groups())
    h = c.lstrip("#")
    if len(h) in (3, 4):
        h = "".join(ch * 2 for ch in h[:3])
    h = h[:6]
    return h if re.fullmatch(r"[0-9a-f]{6}", h) else None


def lum(hexcol):
    h = to_hex(hexcol)
    if h is None:
        return None
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def warm(hexcol):
    h = to_hex(hexcol)
    if h is None:
        return False
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    mx, mn = max(r, g, b), min(r, g, b)
    return mx - mn > 0.25 and r >= g >= b


def recolour_svg(svg, alt):
    """Redraw the study's SVG in the site's own colours so it follows light and dark mode."""
    ET.register_namespace("", SVG_NS)
    root = ET.fromstring(svg)
    tag = lambda e: e.tag.split("}")[-1]
    vb = (root.get("viewBox") or "").split()
    if len(vb) != 4:
        vb = ["0", "0", root.get("width", "1000"), root.get("height", "600")]
        root.set("viewBox", " ".join(vb))
    canvas = 1.0
    for e in list(root):
        if tag(e) == "rect" and e.get("width") == vb[2] and e.get("height") == vb[3] and not e.get("x") and e.get("fill"):
            canvas = lum(e.get("fill")) or 1.0
            root.remove(e)
            break

    def has_text(e):
        return any(tag(d) in ("text", "tspan") for d in e.iter())

    def walk(e):
        for ch in list(e):
            if tag(ch) not in ALLOWED:
                e.remove(ch)
                continue
            walk(ch)
        for k in list(e.attrib):
            if k.lower().startswith("on") or "href" in k.lower() or k in ("style", "font-family", "class", "id"):
                del e.attrib[k]
        t = tag(e)
        textish = t in ("text", "tspan") or (t == "g" and has_text(e))
        fill, stroke = e.get("fill"), e.get("stroke")
        if fill and fill != "none":
            L = lum(fill)
            if L is None:
                e.set("fill", "var(--ink)" if textish else "var(--bg)")
            else:
                cr = contrast(L, canvas)
                if textish:
                    e.set("fill", "var(--bg)" if cr < 1.6 else "var(--fline)" if (warm(fill) and cr > 3) else "var(--ink)" if cr >= 5 else "var(--mute)")
                else:
                    e.set("fill", "var(--bg)" if cr < 1.12 else "var(--wash)" if cr < 2.2 else "color-mix(in srgb,var(--ink) 16%,var(--bg))" if cr < 6 else "var(--ink)")
        if stroke and stroke != "none":
            L = lum(stroke)
            if L is None:
                e.set("stroke", "var(--mute)")
            else:
                if t in STROKES:
                    wide = float(e.get("stroke-width", "1") or 1) >= 6
                    e.set("stroke", "var(--field)" if wide else "var(--mute)")
                else:
                    e.set("stroke", "var(--rule)" if contrast(L, canvas) < 3 else "var(--mute)")

    walk(root)
    for k in ("width", "height"):
        root.attrib.pop(k, None)
    root.set("role", "img")
    root.set("aria-label", alt)
    return ET.tostring(root, encoding="unicode")


def figure_html(st):
    f = st.figure
    if not f:
        return ""
    try:
        svg = recolour_svg(f["svg"], f["alt"])
    except ET.ParseError as e:
        warn(f"{st.slug}: drawing skipped, SVG could not be read ({e})")
        return ""
    return (f'<figure class="sfig"><div class="scroll">{svg}</div>'
            f'<figcaption><b>{esc(f["title"])}.</b> {esc(f["caption"])} <span>{esc(f["guard"])}</span></figcaption></figure>')


# ---------------------------------------------------------------- pages

DEEP_NOTE = "An addition to the study, not part of it. Check against a teeka before relying on it."


def expand_fragment(st, text, env):
    def sub(m):
        bits = m.group(1).split("|")
        spec = {"verse": bits[0].strip()}
        for b in bits[1:]:
            b = b.strip()
            if re.fullmatch(r"\d+-\d+", b):
                spec["lines"] = [int(x) for x in b.split("-")]
            elif b.startswith("hl="):
                spec["hl"] = [x for x in b[3:].split(",") if x]
            elif b == "small":
                spec["small"] = True
        return verse_part(st, spec, env)
    return re.sub(r"\{\{verse:([^}]+)\}\}", sub, text)


def check_gurmukhi(st, text, env, where):
    for w in set(GWORD_RE.findall(text)):
        if w not in env["vocab"] and w not in env["extra_vocab"] and w not in ("ਅੰਗ", "ਪਉੜੀ") and not re.fullmatch("[\u0A66-\u0A6F]+", w):
            warn(f"{st.slug}: Gurmukhi word {w} in {where} does not occur in the database text; check the spelling")
    for ln in set(re.findall(rf"[{GUR}][{GUR} ]*\u0965(?:[\u0A66-\u0A6F]+\u0965)*(?: ਰਹਾਉ \u0965)?", text)):
        ln = ln.strip()
        if " " in ln and ln not in env["lines"]:
            warn(f"{st.slug}: the line {ln!r} in {where} is not a line in the database; check it against the source")


def render_part(st, part, env, plan, inside=False):
    """Return (html, kind) where kind is 'sec', 'raw' or 'resolve'."""
    P = st.payload
    h2 = lambda default: (f"<h2>{inline(part.get('h2', default))}</h2>" if part.get("h2", default) else "")
    if "resolve" in part:
        body = "".join(render_part(st, p, env, plan, inside=True)[0] for p in part["resolve"])
        return body, "resolve"
    if part.get("skip"):
        if "lead" in part:
            select(st.lead, part, st, "lead", env)
        else:
            sec = find_section(st, part["md"])
            select(sec["blocks"], part, st, sec["h"], env)
        return "", "raw"
    if "lead" in part:
        blocks = select(st.lead, part, st, "lead", env)
        body = h2(None) + render_blocks(blocks, st, env, part.get("style"))
    elif "md" in part:
        sec = st.sections[part["i"]] if "i" in part else find_section(st, part["md"])
        blocks = select(sec["blocks"], part, st, sec["h"], env)
        body = h2(None if part.get("notitle") else clean_heading(sec["h"])) + render_blocks(blocks, st, env, part.get("style"))
    elif "verse" in part:
        body = h2(None) + verse_part(st, part, env)
    elif "facing" in part:
        body = h2(None) + '<div class="facing">' + "".join(verse_part(st, v, env) for v in part["facing"]) + "</div>"
    elif "grammar" in part:
        body = h2("Readings kept open") + (f"<p>{inline(part['intro'])}</p>" if part.get("intro") else "") + grammar_html(pick(as_items(P.get("grammatical_alternatives", []), "form", "reading"), part["grammar"], st, "grammar"))
    elif "glossary" in part:
        body = h2("Words as they are used here") + glossary_html(pick(as_items(P.get("living_glossary", []), "term", "living_definition"), part["glossary"], st, "glossary"))
    elif "misreads" in part:
        body = h2("Misreadings to guard against") + misreads_html(pick(P.get("misreads_and_guards", []), part["misreads"], st, "misreads"))
    elif "objections" in part:
        body = h2("Objections") + objections_html(pick(P.get("objections", []), part["objections"], st, "objections"))
    elif "voice" in part:
        v = P.get("voice_map", [])
        body = h2("Who speaks, and who acts") + table_html(pick(v, part["voice"], st, "voice") if isinstance(v, list) else v)
    elif "deps" in part:
        body = h2("How the lines lean on each other") + table_html(P.get("verse_dependencies", []))
    elif "figure" in part:
        body = h2(None) + figure_html(st)
    elif "remaining" in part:
        qs = st.followups or P.get("remaining_questions", [])
        if not qs:
            return "", "raw"
        body = h2("What this study leaves open") + "<ul>" + "".join(f"<li>{inline(str(x))}</li>" for x in qs) + "</ul>"
    elif "reflection" in part:
        r = P.get("first_person_reflection", "")
        r = r if isinstance(r, str) else " ".join(str(x) for x in (r.values() if isinstance(r, dict) else r))
        body = h2(None) + f'<div class="reflect"><blockquote><p>{inline(r)}</p></blockquote></div>'
    elif "present" in part:
        body = h2("Present understanding") + f"<p>{inline(st.present)}</p>"
    elif "notes" in part:
        body = h2("Your thoughts along the way") + '<p>What you wrote at each pause, gathered in one place. It stays in this browser only.</p><div class="mynotes" id="mynotes"></div>'
    elif "kids" in part:
        ks = [s for s in env["studies"] if s.parent_qid == st.qid and getattr(s, "slug", None) and not s.skip]
        if not ks:
            return "", "raw"
        body = h2("Follow-up studies") + '<ul class="kidlist">' + "".join(
            f'<li><a href="../{esc(k.slug)}/1.html"><small>Follow-up {esc(k.n)}</small>{inline(k.question)}</a></li>' for k in ks) + "</ul>"
    elif "deep" in part:
        f = PLANS / f"{st.slug}.{part['deep']}.html"
        if not f.exists():
            raise SystemExit(f"{st.slug}: missing deeper-study file {f.name}")
        text = f.read_text(encoding="utf-8")
        check_gurmukhi(st, text, env, f.name)
        body = f'<div class="deep"><div class="dh"><b>Deeper study</b><small>{DEEP_NOTE}</small></div>{expand_fragment(st, text, env)}</div>'
        return body, "raw"
    elif "status" in part:
        body = f'<p class="status">{esc(status_text(st))}</p>'
        return body, "raw"
    elif any(k in part for k in visuals.KINDS):
        kind = next(k for k in visuals.KINDS if k in part)
        spec = part[kind]
        made = visuals.KINDS[kind](sys.modules[__name__], st, spec, env)
        if kind == "examples" or not spec.get("h2"):
            return made, "raw"
        check_gurmukhi(st, spec["h2"], env, f"{kind} heading")
        body = f"<h2>{inline(spec['h2'])}</h2>" + made
    else:
        raise SystemExit(f"{st.slug}: unknown part {part}")
    return body, ("raw" if inside else "sec")


FIG_RE = re.compile(r"(<!-- fig:([\w-]+) -->).*?(<!-- /fig:\2 -->)", re.S)


def place_figures(st, plan, env):
    """Hand-built pages: fill each <!-- fig:name --> … <!-- /fig:name --> slot from the plan's "figures"."""
    figs, seen = plan["figures"], set()

    def sub(m):
        name = m.group(2)
        if name not in figs:
            raise SystemExit(f"{st.slug}: a page has a slot for the figure {name!r}, and the plan has no such figure")
        part = figs[name]
        kind = next((k for k in visuals.KINDS if k in part), None)
        if not kind:
            raise SystemExit(f"{st.slug}: figure {name!r} is not one of {sorted(visuals.KINDS)}")
        seen.add(name)
        return f"{m.group(1)}\n{visuals.KINDS[kind](sys.modules[__name__], st, part[kind], env)}\n{m.group(3)}"

    for f in sorted((ROOT / "q" / st.slug).glob("*.html")):
        text = f.read_text(encoding="utf-8")
        made = FIG_RE.sub(sub, text)
        if made != text:
            f.write_text(made, encoding="utf-8")
    for name in figs:
        if name not in seen:
            warn(f"{st.slug}: the figure {name!r} has no slot on any page")


def status_text(st):
    if st.status == "resolved" and st.agreed:
        return f"Agreed reading, revision {st.rev}"
    return f"Provisional reading, revision {st.rev}: still open to correction"


def render_page(st, plan, n, env):
    page = plan["pages"][n - 1]
    chunks = []  # (kind, html)
    for part in page["parts"]:
        body, kind = render_part(st, part, env, plan)
        if not body:
            continue
        if kind == "sec":
            chunks.append(("col", f'<section class="sec">{body}</section>'))
        elif kind == "raw":
            if chunks and chunks[-1][0] == "col" and chunks[-1][1].endswith("</section>"):
                chunks[-1] = ("col", chunks[-1][1][:-len("</section>")] + body + "</section>")
            else:
                chunks.append(("col", f'<section class="sec">{body}</section>'))
        else:
            chunks.append(("resolve", body))
    tail = '<div class="pause" id="pause"></div><nav class="pnav" id="pnav" aria-label="Turn the page"></nav>'
    if any(k == "resolve" for k, _ in chunks):
        groups, cur = [], []
        for k, h in chunks:
            if k == "col":
                cur.append(h)
            else:
                if cur:
                    groups.append(("col", "".join(cur)))
                    cur = []
                groups.append(("resolve", h))
        groups.append(("col", "".join(cur) + tail))
        main = "<main>" + "".join(
            f'<div class="band gut"><div class="col">{h}</div></div>' if k == "col" else f'<section class="band gut resolve"><div class="col">{h}</div></section>'
            for k, h in groups) + "</main>"
    else:
        main = f'<main class="band gut"><div class="col">{"".join(h for _, h in chunks)}{tail}</div></main>'

    parent = ""
    if st.parent_slug:
        parent = f'<p class="parentq">A follow-up to <a href="../{esc(st.parent_slug)}/1.html">Question {esc(st.parent_n)}</a>: {inline(st.parent_question)}</p>'
    lede = f'<p class="lede">{inline(page["lede"])}</p>' if page.get("lede") else ""
    for key in ("t", "lede", "prompt", "g"):
        check_gurmukhi(st, page.get(key, ""), env, f"page {n} {key}")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="claude:viewport-fit-sides" content="cover">
<title>{esc(plan.get("short", st.title))}, page {n}: {esc(page["t"])}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{esc(FONTS)}" rel="stylesheet">
<link rel="stylesheet" href="../../assets/site.css">
</head>
<body data-q="{esc(st.slug)}" data-p="{n}" data-root="../../">

<header class="head">
  <div class="gut"><div class="col">
    <div class="crumbs"><a href="../../index.html">Gurbani Study</a><span id="qnum">Question {esc(st.n)}</span></div>
    <ol class="steps" id="steps" aria-label="Pages of this question"></ol>
    <h1>{inline(page["t"])}</h1>
    <p class="qline"><b>The question:</b> {inline(st.question)}</p>
    {parent}{lede}
  </div></div>
</header>

{main}

<footer class="band gut"><div class="col">
  <p>Gurbani from Sri Guru Granth Sahib (SGGS); each citation gives its Ang. The study text is a {esc(status_text(st)[0].lower() + status_text(st)[1:])}. Panels marked Deeper study or Examples, and the step-by-step drawings, are additions to the study and should be checked against a teeka.</p>
</div></footer>
<script src="../../assets/lib.js" charset="utf-8"></script>
<script src="../../assets/lib-studies.js" charset="utf-8"></script>
<script src="../../assets/site.js" charset="utf-8"></script>
</body>
</html>
"""


# ---------------------------------------------------------------- plans

SKIP_H = re.compile(r"provenance|text verification|comparison with|independent review", re.I)
LAST_H = re.compile(r"present (understanding|answer|proposal)|provisional understanding|first-person|scribing|reflection|questions retained", re.I)
PRESENT_H = re.compile(r"(present (understanding|answer|proposal|reading)|provisional understanding)$", re.I)
REFLECT_H = re.compile(r"reflection|first-person|scribing", re.I)
REMAIN_H = re.compile(r"(what remains open|what stays open|remaining questions?|open questions?|questions retained|further research)$", re.I)
GLOSS_H = re.compile(r"(living (definitions?|terms|glossary)|working definitions?)$", re.I)
OBJECT_H = re.compile(r"(strong )?(objections?|misreads?)( and (guards|safeguards|limits|responses))?$", re.I)
SHOWN_LISTS = ("grammatical_alternatives", "living_glossary", "misreads_and_guards", "objections", "voice_map", "verse_dependencies")
PROMPTS = {
    "first": "Before reading on: how would you answer this question from the lines on this page?",
    "step": ["What on this page moved your first answer? Note what changed, and what held.",
             "What would you now say to someone who asked you this question? Note it before turning the page."],
    "readings": "Which of these readings would you keep open, and which would you set aside? Say why before turning the page.",
    "tests": "Take the objection that troubles you most. How would you answer it in your own words, before the last page?",
}


def auto_slug(st):
    return "gat-%03d" % st.entry_n + ("" if st.kind == "central" else "-f" + st.n.split(".")[-1])


def words_of(text):
    return re.sub(r"[^\w\u0A00-\u0A7F]+", " ", text.replace("**", "")).strip().lower()


def section_text(sec):
    out = []
    for kind, val in sec["blocks"]:
        if kind == "ul":
            out += [str(x) for x in val]
        elif kind != "verse":
            out.append(str(val))
    return " ".join(out)


def prepare_auto(st, extra, trimmed):
    """A study with no hand-written plan: apply any hand corrections kept for it, then leave out the
    sentences that name working files and earlier notes, in everything the pages will show."""
    md = st.md
    for old, new in extra.get("replace", []):
        if old not in md:
            raise SystemExit(f"{auto_slug(st)}: text listed under 'replace' is no longer in the study: {old!r}")
        md = md.replace(old, new)
    for old, new in extra.get("payload_replace", []):
        if old not in json.dumps(st.payload, ensure_ascii=False):
            raise SystemExit(f"{auto_slug(st)}: text listed under 'payload_replace' is no longer in the study: {old!r}")
        st.payload = deep_map(st.payload, lambda t: t.replace(old, new))
        st.present = st.present.replace(old, new)
        st.question = st.question.replace(old, new)
        st.followups = [x.replace(old, new) for x in st.followups]
    # "sentences": [[a few words of a sentence, the sentence to show instead], ...]. Used where a study compares
    # two copies of the text by their working names: the comparison stays, under plain names.
    pairs, hits = extra.get("sentences", []), {}

    def swap(text):
        if not isinstance(text, str) or not any(a in text for a, _ in pairs):
            return text
        lines = []
        for line in text.split("\n"):
            if any(a in line for a, _ in pairs):
                parts = housestyle._sentences(line)
                for k, s in enumerate(parts):
                    for a, new in pairs:
                        if a in s:
                            hits[a] = hits.get(a, 0) + 1
                            parts[k] = (new + s[len(s.rstrip()):]) if new else ""
                            break
                line = "".join(parts)
            lines.append(line)
        return "\n".join(lines)

    if pairs:
        md = swap(md)
        st.payload = deep_map(st.payload, swap)
        st.present, st.question = swap(st.present), swap(st.question)
        st.followups = [swap(x) for x in st.followups]
        missing = [a for a, _ in pairs if a not in hits]
        if missing:
            raise SystemExit(f"{auto_slug(st)}: text listed under 'sentences' is no longer in the study: {missing}")
    gone = []
    st.md = housestyle.scrub_text(md, gone)
    st.present = housestyle.scrub_text(st.present, gone)
    st.question = housestyle.scrub_text(st.question, gone)
    st.title = housestyle.scrub_text(st.title, gone) or st.title
    st.followups = [x for x in (housestyle.scrub_paragraph(f, gone) for f in st.followups) if x]
    for key in SHOWN_LISTS + ("remaining_questions",):
        st.payload[key] = housestyle.scrub_list(key, st.payload.get(key), gone)
    r = st.payload.get("first_person_reflection")
    if isinstance(r, str):
        st.payload["first_person_reflection"] = housestyle.scrub_text(r, gone)
    if st.figure:
        f = st.figure
        for key in ("caption", "guard"):
            f[key] = housestyle.scrub_paragraph(f[key] or "", gone)
        # A drawing's own header may carry the working number of its study; the page already says which question it is.
        f["svg"] = re.sub(r">\s*AKHAR\s*/\s*STUDY\s+\d+\s*[·•]\s*", ">", f["svg"])
        drawn = re.sub(r"<[^>]+>", " ", f["svg"])
        name = housestyle.flagged(f["title"] + " " + drawn)
        if name:
            gone.append(f"[drawing left out: it names {name}] {f['title']}")
            st.figure = None
    trimmed.extend((st.n, s) for s in gone)
    st.lead, st.sections = parse_md(st.md)


def auto_plan(st):
    """Lay a study out as an inquiry when nobody has written a plan for it: the question and the first
    passage, then the rest of the reading a step at a time, the readings kept open, the objections,
    and the present understanding last."""
    P = st.payload
    has = lambda k: bool(P.get(k))
    first, mid, present, reflect = [], [], [], []
    for i, b in enumerate(st.lead):
        if b[0] == "p" and re.match(r"\*\*(Question|Present)", b[1]):
            if "Present" in b[1][:12]:
                present.append({"lead": True, "paras": [i, i]})
            continue
        first.append({"lead": True, "paras": [i, i]})
    open_qs = bool(st.followups or P.get("remaining_questions"))
    for i, s in enumerate(st.sections):
        h = clean_heading(s["h"])
        base = re.split(r"\s+[·:—–-]\s+", h)[0].strip()
        if SKIP_H.search(h) or not s["blocks"]:
            continue
        part = {"md": h, "i": i}
        if PRESENT_H.fullmatch(base):
            if words_of(section_text(s)) != words_of(st.present):
                present.append(dict(part, notitle=True))
        elif REMAIN_H.fullmatch(base) and open_qs:
            continue
        elif GLOSS_H.fullmatch(base) and has("living_glossary"):
            continue
        elif OBJECT_H.fullmatch(base) and (has("objections") or has("misreads_and_guards")):
            continue
        elif REFLECT_H.search(h):
            reflect.append(part)
        else:
            mid.append((part, sum(len(str(v)) for _, v in s["blocks"]), h))
    groups = [mid[:1]] if mid else []
    cur, tot = [], 0
    for item in mid[1:]:
        if cur and tot + item[1] > 4200:
            groups.append(cur)
            cur, tot = [], 0
        cur.append(item)
        tot += item[1]
    if cur:
        groups.append(cur)
    pages = []
    for n, grp in enumerate(groups or [[]]):
        parts = (first if n == 0 else []) + [dict(p) for p, _, _ in grp]
        title = st.title if n == 0 or not grp else grp[0][2]
        if n and grp:
            parts[len(first) if n == 0 else 0]["notitle"] = True      # the page title already says it
        pages.append({"s": "Tension" if n == 0 else f"Step {n + 1}", "t": title, "g": "", "parts": parts,
                      "prompt": PROMPTS["first"] if n == 0 else PROMPTS["step"][n % 2]})
    readings = [p for k, p in (("living_glossary", {"glossary": "all"}), ("grammatical_alternatives", {"grammar": "all"}),
                               ("voice_map", {"voice": "all"}), ("verse_dependencies", {"deps": True})) if has(k)]
    if readings:
        pages.append({"s": "Readings", "t": "Words and readings kept open", "g": "", "parts": readings, "prompt": PROMPTS["readings"]})
    tests = [p for k, p in (("misreads_and_guards", {"misreads": "all"}), ("objections", {"objections": "all"})) if has(k)]
    if tests:
        pages.append({"s": "Tests", "t": "Objections and guards", "g": "", "parts": tests, "prompt": PROMPTS["tests"]})
    if not reflect and has("first_person_reflection"):
        reflect = [{"reflection": True}]
    pages.append({"s": "Present", "t": "Where the reading stands", "g": "", "prompt": "",
                  "parts": [{"resolve": [{"present": True}] + present}] + reflect
                           + [{"figure": True}, {"remaining": True}, {"kids": True}, {"notes": True}, {"status": True}]})
    return {"slug": auto_slug(st), "short": st.title, "source": "", "lines": [], "pages": pages, "auto": True}


def outline(st):
    print(f"\n=== {st.qid}  Q{st.n}  {st.kind}  {st.question}")
    print(f"    title: {st.title}")
    print("  [lead]")
    for i, (k, v) in enumerate(st.lead):
        print(f"     {i:2} {k:6} {str(v if k != 'verse' else v[0] + f' … ({len(v)} lines)')[:110]}")
    for s in st.sections:
        print(f"  ## {s['h']}")
        for i, (k, v) in enumerate(s["blocks"]):
            print(f"     {i:2} {k:6} {str(v if k != 'verse' else v[0] + f' … ({len(v)} lines)')[:110]}")
    print("  evidence:", "; ".join(f"{e['label']} [{len(e['lines'])} lines, Ang {e['ang']}]" for e in st.evidence))
    for k in ("grammatical_alternatives", "living_glossary", "misreads_and_guards", "objections", "voice_map", "verse_dependencies"):
        v = st.payload.get(k)
        if isinstance(v, list):
            heads = [str(x.get("form") or x.get("construction") or x.get("term") or x.get("misread") or x.get("objection") or x.get("unit") or list(x.values())[0])[:40] if isinstance(x, dict) else str(x)[:40] for x in v]
            print(f"  {k}: " + " | ".join(f"{i}:{h}" for i, h in enumerate(heads)))
        elif v:
            print(f"  {k}: {type(v).__name__} {list(v.keys()) if isinstance(v, dict) else ''}")
    print("  figure:", st.figure["title"] if st.figure else "none", "| follow-ups recorded:", len(st.followups))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("db")
    ap.add_argument("--outline", action="store_true", help="print each study's sections and stop")
    ap.add_argument("--trim-report", metavar="FILE", help="write the sentences left out of unplanned studies to FILE (keep it out of the site folder)")
    args = ap.parse_args()
    studies, meta, canon, comps, vocab = load_studies(args.db)
    if args.outline:
        for st in studies:
            outline(st)
        return

    plans = {}
    for f in sorted(PLANS.glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        p.setdefault("slug", f.stem)
        plans[p["question_id"]] = p
    by_qid, trimmed = {}, []
    for st in studies:
        plan = plans.get(st.qid)
        if not plan or plan.get("auto"):
            # No hand-written plan. A file with "auto": true may still hold corrections and home-page lines for it.
            extra = plan or {}
            prepare_auto(st, extra, trimmed)
            plan = auto_plan(st)
            plan.update({k: extra[k] for k in ("slug", "short", "source", "lines", "terms", "extra_vocab", "checked_lines", "n") if k in extra})
        st.plan, st.slug, st.skip = plan, plan["slug"], bool(plan.get("skip"))
        if plan.get("n"):
            st.n = str(plan["n"])
        by_qid[st.qid] = st
    for st in studies:
        p = by_qid.get(st.parent_qid)
        st.parent_slug = p.slug if p else None
        st.parent_n = p.n if p else None
        st.parent_question = p.question if p else None

    all_lines = set(canon) | {ln for s in studies for e in s.evidence for ln in e["lines"]}
    lib = {"questions": [], "terms": [], "threads": [], "meta": meta}
    written = 0
    for st in studies:
        if st.skip:
            if st.plan.get("figures"):
                place_figures(st, st.plan, {"studies": studies, "canon": canon, "comps": comps, "vocab": vocab, "used": {},
                                            "extra_vocab": set(st.plan.get("extra_vocab", [])), "lines": all_lines})
            continue
        plan = st.plan
        md = st.md
        for old, new in plan.get("replace", []):
            if old not in md:
                raise SystemExit(f"{st.slug}: text listed under 'replace' is no longer in the study: {old!r}")
            md = md.replace(old, new)
        for old, new in plan.get("payload_replace", []):
            if old not in json.dumps(st.payload, ensure_ascii=False):
                raise SystemExit(f"{st.slug}: text listed under 'payload_replace' is no longer in the study: {old!r}")
            st.payload = deep_map(st.payload, lambda t: t.replace(old, new))
        if plan.get("expand_p"):
            md = "\n".join(expand_p(ln) for ln in md.split("\n"))
            st.payload = deep_map(st.payload, expand_p)
            st.followups = [expand_p(x) for x in st.followups]
            st.present = expand_p(st.present)
        st.lead, st.sections = parse_md(md)
        checked = [x["text"] for x in plan.get("checked_lines", [])]
        env = {"studies": studies, "canon": canon, "comps": comps, "vocab": vocab, "used": {}, "auto": bool(plan.get("auto")),
               "extra_vocab": set(plan.get("extra_vocab", [])) | {w for x in checked for w in GWORD_RE.findall(x)},
               "lines": all_lines | set(checked)}
        out = ROOT / "q" / st.slug
        out.mkdir(parents=True, exist_ok=True)
        n_pages = len(plan["pages"])
        for n in range(1, n_pages + 1):
            page_html = housestyle.html_no_long_dashes(render_page(st, plan, n, env), esc)
            body = page_html.split("</head>", 1)[1].replace(SVG_NS, "")
            if housestyle.ANY_RE.search(page_html):
                warn(f"{st.slug}: page {n} still shows a long dash")
            if plan.get("auto"):
                shown = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>", " ", body)))
                name = housestyle.flagged(shown)
                if name:
                    k = shown.find(name)
                    warn(f"{st.slug}: page {n} names a working file or note ({re.sub(chr(92) + 's+', ' ', shown[max(0, k - 70):k + 50])!r}); add it to that study's 'replace' list")
            m = re.search(r"sri\s*granth|gurbani\s*school|https?://|www\.", body, re.I)
            if m:
                warn(f"{st.slug}: page {n} names a website or carries a link ({body[max(0, m.start() - 60):m.end() + 40]!r}); pages cite SGGS Ang only")
            (out / f"{n}.html").write_text(page_html, encoding="utf-8")
            written += 1
        for old in out.glob("*.html"):
            if old.stem.isdigit() and int(old.stem) > n_pages:
                old.unlink()
        if not plan.get("auto"):
            skip = [x.lower() for x in plan.get("unused", [])]
            for key, blocks in [("lead", st.lead)] + [(s["h"], s["blocks"]) for s in st.sections]:
                if any(clean_heading(key).lower().startswith(x) for x in skip):
                    continue
                missing = [i for i in range(len(blocks)) if i not in env["used"].get(key, set())]
                if missing:
                    warn(f"{st.slug}: not placed on any page: {key!r} blocks {missing}")
        q = {"id": st.slug, "n": st.n, "title": st.question, "source": plan.get("source", ""), "lines": plan.get("lines", []),
             "where": line_sources(st, plan.get("lines", []), studies, canon, comps),
             "status": status_text(st), "pages": [{"s": p["s"], "t": p["t"], "g": p.get("g", ""), "prompt": p.get("prompt", "")} for p in plan["pages"]]}
        if st.parent_slug:
            q["parent"] = st.parent_slug
        lib["questions"].append(q)
        for ln in plan.get("lines", []):
            check_gurmukhi(st, ln, env, "lines")
        for t in plan.get("terms", []):
            lib["terms"].append({"g": t["g"], "e": t.get("e", ""), "refs": [[st.slug, t.get("p", 1)]]})
            check_gurmukhi(st, t["g"], env, "terms")
        for t in (st.followups or st.payload.get("remaining_questions", [])):
            lib["threads"].append({"t": t, "from": [st.slug, n_pages]})

    lib = deep_map(lib, housestyle.no_long_dashes)
    if args.trim_report:
        pathlib.Path(args.trim_report).write_text("".join(f"{n}\t{s}\n" for n, s in trimmed), encoding="utf-8")
    js = ("/* Built by tools/build_studies.py from the Akhar question-studies database. Do not edit by hand:\n"
          "   change the plan in studies/ and run the builder again. Text only; site.js escapes every value. */\n"
          "(function(){var L=window.LIB=window.LIB||{questions:[],terms:[],threads:[]},S="
          + json.dumps(lib, ensure_ascii=False, indent=1) +
          ";S.questions.forEach(function(q){L.questions.push(q)});S.terms.forEach(function(t){L.terms.push(t)});"
          "S.threads.forEach(function(t){L.threads.push(t)});L.meta=S.meta;})();\n")
    (ROOT / "assets" / "lib-studies.js").write_text(js, encoding="utf-8")
    # Other study collections name a question by its place in the queue ("Q122"). This map lets their builders
    # link to the page here (tools/build_compositions.py reads it). Kept out of studies/*.json, which are plans.
    qmap = {str(st.queue): {"id": st.slug, "n": st.n, "kind": st.kind, "title": housestyle.no_long_dashes(st.question)}
            for st in studies}
    (PLANS / "maps").mkdir(exist_ok=True)
    (PLANS / "maps" / "queue.json").write_text(json.dumps(qmap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{written} pages written for {len(lib['questions'])} questions; "
          f"{sum(1 for s in studies if s.skip)} study kept as hand-built pages; "
          f"{sum(1 for s in studies if s.plan.get('auto'))} cut automatically (no plan).")
    if trimmed:
        print(f"  {len(trimmed)} sentences naming working files or earlier notes were left out of {len({n for n, _ in trimmed})} unplanned studies.")
    for w in warnings:
        print("  note:", w)


if __name__ == "__main__":
    main()
