"""Moving pictures for study pages: line walks, word-slot comparisons, maps of a
composition, tallies and example cards.

Every Gurmukhi line shown by a walk or a comparison is taken from the study's own
verse passages in the database, never typed into a plan. Words a plan asks to light
must be found in those lines, or the build stops. Captions are additions to the study
and each figure says so, without naming who wrote them.

A plan names these parts as {"walk": {...}}, {"align": {...}}, {"map": {...}},
{"tally": {...}} and {"examples": {...}}; see README.md for the fields.
"""
import re

from pictograms import PICS

DANDA_RE = re.compile(r"\s*(॥(?:[੦-੯]+॥)*(?: ?ਰਹਾਉ(?: ਦੂਜਾ)? ॥)?)\s*$")
BY_WALK = "Step captions are an addition, written from the study’s reading."
BY_MAP = "Each place was checked against the SGGS text."
EX_NOTE = ("An addition to the study, not part of it. Everyday comparisons only: "
           "each one says where it stops fitting.")


def split_line(line):
    """A verse line as (words, closing danda with its number)."""
    m = DANDA_RE.search(line)
    if not m:
        return line.split(), ""
    return line[:m.start()].split(), m.group(1)


def ds(steps):
    return f' data-s="{" ".join(str(s) for s in sorted(set(steps)))}"' if steps else ""


def cap_with(cap, note):
    return cap.replace("</figcaption>", f"<small>{note}</small></figcaption>") if cap else f"<figcaption><small>{note}</small></figcaption>"


def steps_html(H, st, env, steps, where):
    out = []
    for i, s in enumerate(steps, 1):
        for key in ("k", "t"):
            H.check_gurmukhi(st, s.get(key, ""), env, f"{where} step {i}")
        out.append(f'<li><b>{H.inline(s["k"])}</b> {H.inline(s["t"])}</li>')
    return '<ol class="ws">' + "".join(out) + "</ol>"


def head(H, spec):
    h = f'<h3>{H.inline(spec["title"])}</h3>' if spec.get("title") else ""
    return h


def intro(H, st, env, spec, where):
    if not spec.get("intro"):
        return ""
    H.check_gurmukhi(st, spec["intro"], env, where)
    return f'<p>{H.inline(spec["intro"])}</p>'


# ---------------------------------------------------------------- walk

def walk(H, st, spec, env):
    """One line, or a passage, lit step by step with a caption for each step."""
    u = H.find_unit(st, spec["verse"])
    all_lines, where = list(u["lines"]), [(u["label"], u["ang"], u["comp"])]
    if "join" in spec:
        u2 = H.find_unit(st, spec["join"])
        all_lines += u2["lines"]
        where.append((u2["label"], u2["ang"], u2["comp"]))
    a, b = spec.get("lines", [1, len(all_lines)])
    shown = list(range(a, b + 1))
    if not shown or b > len(all_lines):
        raise SystemExit(f"{st.slug}: walk: line range {a}-{b} is outside {u['label']!r}")
    by = spec.get("by", "word")
    toks = {n: split_line(all_lines[n - 1]) for n in shown}
    line_steps = {n: [] for n in shown}
    word_steps = {}
    for si, s in enumerate(spec["steps"]):
        lns = s.get("ln")
        if isinstance(lns, int):
            lns = [lns, lns]
        if lns and not all(n in line_steps for n in range(lns[0], lns[1] + 1)):
            raise SystemExit(f"{st.slug}: walk step {si + 1}: lines {lns} are not among the lines shown ({a}-{b})")
        if by == "line":
            if not lns:
                raise SystemExit(f"{st.slug}: walk step {si + 1}: a walk by line needs 'ln'")
            for n in range(lns[0], lns[1] + 1):
                line_steps[n].append(si)
        for w in s.get("hl", []):
            hit = False
            for n in shown:
                if lns and not lns[0] <= n <= lns[1]:
                    continue
                for i, t in enumerate(toks[n][0]):
                    if t == w:
                        word_steps.setdefault((n, i), []).append(si)
                        hit = True
            if not hit:
                raise SystemExit(f"{st.slug}: walk step {si + 1}: the word {w!r} is not in the lines shown")
        for n, i in s.get("at", []):
            if n not in toks or not 1 <= i <= len(toks[n][0]):
                raise SystemExit(f"{st.slug}: walk step {si + 1}: no word {i} in line {n}")
            word_steps.setdefault((n, i - 1), []).append(si)
    ps = []
    for n in shown:
        words, d = toks[n]
        body = " ".join(f'<span class="w"{ds(word_steps.get((n, i)))}>{H.esc(t)}</span>' for i, t in enumerate(words))
        if d:
            body += f'&nbsp;<i class="d">{H.esc(d)}</i>'
        ps.append(f"<p{ds(line_steps[n])}>{body}</p>")
    cap = cap_with(H.caption(where, env["comps"]), spec.get("note", BY_WALK))
    cls = "vis walk" + (" long" if len(shown) > 8 else "")
    mode = "pick" if spec.get("mode") == "readings" else "steps"
    return (intro(H, st, env, spec, "walk intro") +
            f'<figure class="{cls}" data-by="{by}" data-mode="{mode}">{head(H, spec)}'
            f'<blockquote lang="pa">{"".join(ps)}</blockquote>'
            f'{steps_html(H, st, env, spec["steps"], "walk")}{cap}</figure>')


# ---------------------------------------------------------------- align

def where_text(H, u, env):
    comp = env["comps"].get(u["comp"], u["comp"]) or ""
    name = "Jap" if comp.startswith("ਜਪੁ") else "Sukhmani" if "ਸੁਖਮਨੀ" in comp else comp.split(" — ")[0]
    kind, num = H.unit_of(u["label"], comp)
    unit = kind + (f" {num}" if num else "")
    return ", ".join(x for x in (name, unit, H.ang_cite([u["ang"]])) if x)


def align(H, st, spec, env):
    """Lines set one under another with matching parts in the same column."""
    slots = spec["slots"]
    n = len(slots)
    cells = "".join(f'<span class="hd" data-s="{j}">{H.inline(s["k"])}</span>' for j, s in enumerate(slots))
    for r in spec["rows"]:
        u = H.find_unit(st, r["verse"])
        if not 1 <= r["line"] <= len(u["lines"]):
            raise SystemExit(f"{st.slug}: align: no line {r['line']} in {u['label']!r}")
        words, d = split_line(u["lines"][r["line"] - 1])
        cut = r["cut"]
        if len(cut) != n - 1 or sorted(cut) != cut or cut[-1] > len(words):
            raise SystemExit(f"{st.slug}: align: 'cut' {cut} does not divide the {len(words)} words of line {r['line']} into {n} parts")
        edges = [0] + cut + [len(words)]
        cells += f'<span class="rc">{H.esc(where_text(H, u, env))}</span>'
        for j in range(n):
            part = " ".join(words[edges[j]:edges[j + 1]])
            last = j == n - 1
            if part or (last and d):
                tail = f'&nbsp;<i class="d">{H.esc(d)}</i>' if last and d else ""
                cells += f'<span class="c" lang="pa" data-s="{j}">{H.esc(part)}{tail}</span>'
            else:
                cells += f'<span class="c e" data-s="{j}" aria-hidden="true">·</span>'
    return (intro(H, st, env, spec, "align intro") +
            f'<figure class="vis walk al" data-by="col" data-mode="{"pick" if spec.get("mode") == "readings" else "steps"}">{head(H, spec)}'
            f'<div class="scroll"><div class="alg" style="--n:{n}">{cells}</div></div>'
            f'{steps_html(H, st, env, slots, "align")}<figcaption><small>{spec.get("note", BY_WALK)}</small></figcaption></figure>')


# ---------------------------------------------------------------- map

def cells_of(of):
    if of == "jap":
        return [("s1", "S", "Opening salok")] + [(str(i), str(i), f"Pauri {i}") for i in range(1, 39)] + [("s2", "S", "Closing salok")]
    if of == "ashtpadi":
        return [("s", "S", "Salok")] + [(str(i), str(i), f"Stanza {i}") for i in range(1, 9)]
    raise SystemExit(f"map: unknown composition {of!r}")


def expand_at(at):
    out = []
    for x in at if isinstance(at, list) else [at]:
        x = str(x)
        m = re.fullmatch(r"(\d+)-(\d+)", x)
        out += [str(i) for i in range(int(m.group(1)), int(m.group(2)) + 1)] if m else [x]
    return out


def place_name(ids, names, of):
    if len(ids) == 1:
        return names[ids[0]]
    word = "Pauris" if of == "jap" else "Stanzas"
    if len(ids) > 2 and all(i.isdigit() for i in ids) and [int(i) for i in ids] == list(range(int(ids[0]), int(ids[-1]) + 1)):
        return f"{word} {ids[0]} to {ids[-1]}"
    return f"{word} " + ", ".join(ids[:-1]) + f" and {ids[-1]}"


def map_(H, st, spec, env):
    """Where in a composition something comes: one cell per pauri or stanza."""
    of = spec.get("of", "jap")
    cells = cells_of(of)
    names = {cid: name for cid, _, name in cells}
    sets = spec.get("sets") or [{}]
    marks_at = {}
    items = []
    for mi, m in enumerate(spec["marks"]):
        ids = expand_at(m["at"])
        for cid in ids:
            if cid not in names:
                raise SystemExit(f"{st.slug}: map: {cid!r} is not a place in {of}")
            marks_at.setdefault(cid, []).append(mi)
        s = m.get("set", 0)
        if not 0 <= s < len(sets):
            raise SystemExit(f"{st.slug}: map: mark {mi + 1} names set {s}, and there are {len(sets)}")
        for key in ("g", "t"):
            H.check_gurmukhi(st, m.get(key, ""), env, f"map mark {mi + 1}")
        g = f'<span class="g" lang="pa">{H.esc(m["g"])}</span>' if m.get("g") else ""
        t = f'<span>{H.inline(m["t"])}</span>' if m.get("t") else ""
        items.append(f'<li class="s{s}" data-m="{mi}" tabindex="0"><b>{H.esc(place_name(ids, names, of))}</b>{g}{t}</li>')
    grid, order = [], 0
    for cid, short, name in cells:
        ms = marks_at.get(cid)
        if ms:
            cls = " ".join(sorted({f"s{spec['marks'][mi].get('set', 0)}" for mi in ms}))
            grid.append(f'<button type="button" class="c m {cls}" data-m="{" ".join(map(str, ms))}" style="--i:{order}" '
                        f'aria-label="{H.esc(name)}: {len(ms)} marked">{short}</button>')
            order += 1
        else:
            grid.append(f'<span class="c" title="{H.esc(name)}">{short}</span>')
    legend = ""
    if len(sets) > 1:
        for s in sets:
            H.check_gurmukhi(st, s.get("k", ""), env, "map legend")
        legend = '<ul class="jk">' + "".join(
            f'<li class="s{i}"><i></i>{H.inline(s["k"])}</li>' for i, s in enumerate(sets)) + "</ul>"
    label = "Jap, from the opening salok through pauris 1 to 38 to the closing salok" if of == "jap" else "The ashtpadi: its salok and stanzas 1 to 8"
    return (intro(H, st, env, spec, "map intro") +
            f'<figure class="vis jmap {of}">{head(H, spec)}'
            f'<div class="jm" role="group" aria-label="{label}">{"".join(grid)}</div>{legend}'
            f'<ol class="jl">{"".join(items)}</ol>'
            f'<figcaption><small>{label}. {BY_MAP}</small></figcaption></figure>')


# ---------------------------------------------------------------- tally

def tally(H, st, spec, env):
    """Counts drawn as one mark for each occurrence."""
    rows, i = [], 0
    unit = spec.get("unit", "line")
    for r in spec["rows"]:
        for key in ("label", "t"):
            H.check_gurmukhi(st, r.get(key, ""), env, "tally row")
        n = int(r["n"])
        marks = "".join(f'<i style="--i:{i + k}"></i>' for k in range(n))
        i += n
        note = f'<small>{H.inline(r["t"])}</small>' if r.get("t") else ""
        rows.append(f'<div class="tr"><b>{H.inline(r["label"])}</b>'
                    f'<span class="tm" role="img" aria-label="{n} {unit}{"" if n == 1 else "s"}">{marks or "<u>none</u>"}</span>'
                    f'<em>{n}</em>{note}</div>')
    total = ""
    if spec.get("sum"):
        H.check_gurmukhi(st, spec["sum"], env, "tally sum")
        total = f'<p class="tsum">{H.inline(spec["sum"])}</p>'
    return (intro(H, st, env, spec, "tally intro") +
            f'<figure class="vis tally">{head(H, spec)}{"".join(rows)}{total}'
            f'<figcaption><small>{H.esc(spec.get("note") or f"One mark for each {unit}, counted from the SGGS text shown in this study.")}</small></figcaption></figure>')


# ---------------------------------------------------------------- examples

def examples(H, st, spec, env):
    """Everyday comparisons, each with a small drawing and a note on where it stops fitting."""
    cards = []
    for x in spec["items"]:
        if x["pic"] not in PICS:
            raise SystemExit(f"{st.slug}: examples: no drawing named {x['pic']!r}; have {sorted(PICS)}")
        for key in ("h", "t", "stops"):
            H.check_gurmukhi(st, x.get(key, ""), env, "examples")
        label, svg = PICS[x["pic"]]
        cards.append(
            f'<div class="ex"><div class="pic"><svg viewBox="0 0 120 80" role="img" aria-label="{H.esc(label)}">{svg}</svg></div>'
            f'<h4>{H.inline(x["h"])}</h4><p>{H.inline(x["t"])}</p>'
            f'<p class="stops"><b>Where it stops fitting.</b> {H.inline(x["stops"])}</p></div>')
    return (f'<div class="deep exs"><div class="dh"><b>Examples</b><small>{EX_NOTE}</small></div>'
            f'{head(H, spec)}{intro(H, st, env, spec, "examples intro")}'
            f'<div class="exg">{"".join(cards)}</div></div>')


KINDS = {"walk": walk, "align": align, "map": map_, "tally": tally, "examples": examples}
