#!/usr/bin/env python3
"""Build cv.md (the web CV) from Colin's LaTeX CV.

The LaTeX file in Dropbox/Overleaf is the source of truth for now. Re-run after
editing it:

    python3 scripts/build_cv.py [path/to/main.tex]

Commented-out LaTeX is ignored. The phone number and home address in the LaTeX
header are deliberately left off the public page.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_TEX = os.path.expanduser(
    "~/Library/CloudStorage/Dropbox/Apps/ShareLaTeX/ColinOphusCV/main.tex")
OUT = os.path.join(ROOT, "cv.md")

ACCENTS = {
    ("'", "a"): "á", ("'", "e"): "é", ("'", "i"): "í", ("'", "o"): "ó",
    ("'", "u"): "ú", ("'", "A"): "Á", ("'", "E"): "É", ("'", "c"): "ć",
    ("'", "n"): "ń", ("'", "s"): "ś", ("'", "z"): "ź",
    ('"', "a"): "ä", ('"', "o"): "ö", ('"', "u"): "ü", ('"', "A"): "Ä",
    ('"', "O"): "Ö", ('"', "U"): "Ü",
    ("`", "a"): "à", ("`", "e"): "è", ("~", "n"): "ñ", ("~", "a"): "ã",
    ("^", "o"): "ô", ("^", "e"): "ê", ("c", "c"): "ç", ("v", "c"): "č",
    ("v", "s"): "š", ("v", "z"): "ž", ("v", "r"): "ř",
}
GREEK = {"alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "pi": "π",
         "omega": "ω", "mu": "μ", "circ": "°", "sigma": "σ", "theta": "θ"}


def strip_comments(tex):
    return "\n".join(re.sub(r"(?<!\\)%.*", "", line) for line in tex.splitlines())


def braced(s, i):
    """Return (content, end) of the {...} group starting at s[i] == '{'."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "{" and (j == 0 or s[j - 1] != "\\"):
            depth += 1
        elif s[j] == "}" and s[j - 1] != "\\":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
    raise ValueError("unbalanced braces: " + s[i:i + 80])


def replace_cmd(s, name, fn, nargs=1):
    """Replace \\name{a}{b}... with fn(a, b, ...), handling nested braces."""
    pat = re.compile(r"\\" + name + r"\s*(?=\{)")
    while True:
        m = pat.search(s)
        if not m:
            return s
        args, k = [], m.end()
        for _ in range(nargs):
            a, k = braced(s, k)
            args.append(a)
        s = s[:m.start()] + fn(*args) + s[k:]


def math_to_md(m):
    body = m.group(1).strip()
    if body == r"\sqbullet" or re.fullmatch(r"(\\:)+", body):
        return ""
    for k, v in GREEK.items():
        body = re.sub(r"\\" + k + r"\b", v, body)
    out = ""
    for sym, arg in re.findall(r"([_^])(\{[^}]*\}|.)", body) or []:
        arg = arg.strip("{}")
        if sym == "^" and arg == "*":
            out += "\\*"
        elif sym == "^" and arg == "°":
            out += "°"
        else:
            out += "\x00%s\x01%s\x02" % ("sub" if sym == "_" else "sup", arg)
    rest = re.sub(r"([_^])(\{[^}]*\}|.)", "", body)
    return rest + out


def link_url(url):
    """MyST turns any doi.org link into a citation and fetches its metadata at build
    time (minutes for ~270 papers, plus a giant bibliography). The Handle resolver
    with an encoded slash redirects to the same article but stays a plain link."""
    m = re.match(r"https?://(?:dx\.)?(?:www\.)?doi\.org/(?:doi:)?(10\.\d+)/(.+)", url)
    return "https://hdl.handle.net/%s%%2F%s" % m.groups() if m else url


def tex_to_md(s, bf="**"):
    """bf is the markdown for {\\bf ...}; publications use "*" so journals read differently
    from the highlighted author name."""
    s = re.sub(r"\\(vspace|hspace)\*?\{[^}]*\}", "", s)
    s = re.sub(r"\\(extraSpace|hline|noindent|justifying|newline)\b", " ", s)
    s = re.sub(r"\$([^$]*)\$", math_to_md, s)
    s = re.sub(r"\\([\"'`~^])\{?([A-Za-z])\}?",
               lambda m: ACCENTS.get((m.group(1), m.group(2)), m.group(2)), s)
    s = re.sub(r"\\([cv])\{([A-Za-z])\}",
               lambda m: ACCENTS.get((m.group(1), m.group(2)), m.group(2)), s)
    s = re.sub(r"\{?\\ss\}?", "ß", s)
    s = re.sub(r"\\AA(\{\})?", "Å", s)
    s = s.replace(r"\ldots", "…").replace("``", "“").replace("''", "”")
    s = s.replace("---", "—").replace("--", "–")
    s = replace_cmd(s, "underline", lambda a: "**%s**" % a)
    s = replace_cmd(s, "emph", lambda a: "*%s*" % a)
    s = replace_cmd(s, "textbf", lambda a: "**%s**" % a)
    s = re.sub(r"\{\s*\\bf\s+([^{}]*)\}", lambda m: bf + m.group(1).strip() + bf, s)
    s = re.sub(r"\{\s*\\it\s+([^{}]*)\}", lambda m: "*%s*" % m.group(1).strip(), s)
    s = replace_cmd(s, "href", lambda u, t: "[%s](%s)" % (t.strip(), link_url(u.replace(r"\&", "&"))), 2)
    s = s.replace(r"\&", "&").replace(r"\%", "%").replace(r"\$", "\\$").replace(r"\_", "_")
    s = s.replace("~", "\u00a0")
    s = re.sub(r"(?<!\\)[{}]", "", s)
    s = re.sub(r"\*\*\s*\*\*", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s+([,.;])", r"\1", s)
    s = re.sub(r"\s*–\s*(?=\d)", "–", s)  # "2010 --2012" -> "2010–2012"
    s = s.replace("\x00", "{").replace("\x01", "}`").replace("\x02", "`")
    # Latin phrases in italics, unless the source already italicized them
    s = re.sub(r"(?<![*\w])in (situ)(?![\w*])", lambda m: "*" + m.group(0)[:2] + "\u00a0" + m.group(1) + "*", s, flags=re.I)
    s = re.sub(r"(?<![*\w])(in )?operando(?![\w*])", lambda m: "*" + m.group(0).replace(" ", "\u00a0") + "*", s, flags=re.I)
    return s


def section(tex, title):
    m = re.search(r"\\section\*\{" + re.escape(title) + r"[^}]*\}(.*?)(?=\\section\*|\\end\{document\})",
                  tex, re.S)
    return m.group(1)


def table_rows(body):
    """Rows of the first tabularx in body, each a list of cell strings."""
    i = body.index(r"\begin{tabularx}") + len(r"\begin{tabularx}")
    _, i = braced(body, i)  # width
    _, i = braced(body, i)  # column spec (may nest braces)
    inner = body[i:body.index(r"\end{tabularx}", i)]
    rows = []
    for raw in re.split(r"\\\\", inner):
        if not raw.strip():
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)&", raw)]
        if any(cells):
            rows.append(cells)
    return rows


def dated_entries(rows):
    """Collapse (date, text) rows; rows with an empty date continue the previous entry."""
    entries = []
    for cells in rows:
        date, text = tex_to_md(cells[0]), cells[1] if len(cells) > 1 else ""
        bullet = r"\sqbullet" in text
        text = tex_to_md(text)
        if not text:
            continue
        if date or not entries:
            entries.append([date, [text], []])
        elif bullet:
            entries[-1][2].append(text)
        else:
            entries[-1][1].append(text)
    return entries


def dated_list(entries):
    out = []
    for date, lines, bullets in entries:
        out.append("- **%s** · %s" % (date, "  \n  ".join(lines)))
        for b in bullets:
            out.append("  - " + b)
    return "\n".join(out) + "\n"


def numbered(rows, counter_start, bf="**"):
    """Single-column rows numbered downward (matches the LaTeX \\pubnumrev counter)."""
    items, n = [], counter_start
    for cells in rows:
        n -= 1
        items.append((n, tex_to_md(cells[-1], bf)))
    return items


MONTHS = {m[:3]: m for m in ("January February March April May June July August September "
                             "October November December").split()}


def talk_row(text):
    """Split a talk into (date, description) for the chart; month spellings are normalized.
    Dates look like "May", "May 3", "May 3–5", "July–August" or "July 31–August 2"."""
    def month(name):
        return MONTHS.get(name[:3].title(), name)
    m = re.match(r"((?:[A-Za-z]+\.?|\d+|[–-]|\s)+?)\s*,\s*(.*)", text)
    words = re.findall(r"[A-Za-z]+", m.group(1)) if m else []
    if not words or any(w[:3].title() not in MONTHS for w in words):
        return "", text[:1].upper() + text[1:]
    date = re.sub(r"\s*[–-]\s*", "–", m.group(1).strip())
    date = re.sub(r"[A-Za-z]+\.?", lambda w: month(w.group(0)), date)
    rest = m.group(2)
    # Talk and symposium titles in quotes are set in italics.
    rest = re.sub(r"“([^”*]+)”", r"*“\1”*", rest)
    return date, rest[:1].upper() + rest[1:]


def by_year(items, year_of):
    groups = {}
    for it in items:
        groups.setdefault(year_of(it), []).append(it)
    return sorted(groups.items(), key=lambda kv: -int(kv[0]) if kv[0].isdigit() else 0)


def pub_year(it):
    tail = it[1].rsplit("](", 1)[-1].split(")", 1)[-1]  # text after the title link
    ys = re.findall(r"\b((?:19|20)\d\d)\b", tail)
    return ys[-1] if ys else "Other"


def talk_year(it):
    m = re.match(r"(\d{4})", it[1])
    return m.group(1) if m else "Other"


def load(tex_path=DEFAULT_TEX):
    """Parse the LaTeX CV into markdown-formatted pieces (shared by the web and PDF builds)."""
    tex = strip_comments(open(tex_path, encoding="utf-8").read())

    interests = tex_to_md(" ".join(" ".join(r) for r in table_rows(section(tex, "Research Interests"))))
    experience = dated_entries(table_rows(section(tex, "Professional Experience")))
    education = dated_entries(table_rows(section(tex, "Education")))
    support = ""  # optional: Colin may comment this section out of the LaTeX
    if re.search(r"\\section\*\{Current Research Support", tex):
        support = tex_to_md(" ".join(" ".join(r) for r in table_rows(section(tex, "Current Research Support"))))
    dated_sections = [(t, dated_entries(table_rows(section(tex, t))))
                      for t in ("Grants and Awards", "Teaching and Service")]

    pub_sec = section(tex, "Peer-Reviewed Publications")
    pubs = numbered(table_rows(pub_sec), int(re.search(r"\\setcounter\{pubno\}\{(\d+)\}", pub_sec).group(1)), bf="*")
    chapters = [tex_to_md(r[-1], bf="*") for r in table_rows(section(tex, "Book Chapters"))]
    talk_sec = section(tex, "Selected Conference Presentations")
    talks = numbered(table_rows(talk_sec), int(re.search(r"\\setcounter\{pubno\}\{(\d+)\}", talk_sec).group(1)))

    return dict(interests=interests, experience=experience, education=education, support=support,
                dated_sections=dated_sections, pubs=pubs, chapters=chapters, talks=talks)


def main():
    d = load(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TEX)
    interests, experience, education, support = d["interests"], d["experience"], d["education"], d["support"]
    pubs, chapters, talks = d["pubs"], d["chapters"], d["talks"]

    md = []
    md.append("---\ntitle: Curriculum Vitae\ndescription: Curriculum vitae of Colin Ophus, "
              "Associate Professor of Materials Science and Engineering at Stanford University.\n"
              "downloads:\n  - url: https://ophusgroup.github.io/landing/files/Colin_Ophus_CV.pdf\n    filename: Colin_Ophus_CV.pdf\n    title: CV (PDF)\n---\n")
    md.append(":::{anywidget} ./widgets/section-nav.js\n{}\n:::\n")
    md.append(":::{anywidget} ./widgets/cv-style.js\n{}\n:::\n")
    # GitHub Pages serves the repo copy under a clean name and Chrome opens it inline
    # (MyST would rename ./files/... to a hashed name).
    md.append("**[Download PDF](https://ophusgroup.github.io/landing/files/Colin_Ophus_CV.pdf)**\n")
    md.append("**Colin Ophus**  \nAssociate Professor, Materials Science and Engineering, Stanford University  \n"
              "[cophus@stanford.edu](mailto:cophus@stanford.edu) · "
              "[Google Scholar](https://scholar.google.com/citations?hl=en&user=h5MPYJAAAAAJ&view_op=list_works&sortby=pubdate) · "
              "[ORCID](https://orcid.org/0000-0003-2348-8558) · [GitHub](https://github.com/cophus) · "
              "[Group website](https://colab.stanford.edu/)\n")
    md.append("## Research Interests\n\n" + interests + "\n")
    md.append("## Professional Experience\n\n" + dated_list(experience))
    md.append("## Education\n\n" + dated_list(education))
    if support:
        md.append("## Current Research Support\n\n" + support + "\n")
    for title, entries in d["dated_sections"]:
        md.append("## %s\n\n" % title + dated_list(entries))

    md.append("## Peer-Reviewed Publications\n")
    for year, items in by_year(pubs, pub_year):
        md.append("**%s**\n" % year)
        # Markdown ordered lists renumber upward, so the descending CV numbers are written as text.
        md.append("\n".join("- **%d.** %s" % (n, t) for n, t in items) + "\n")

    md.append("## Book Chapters\n")
    md.append("\n".join("- " + c for c in chapters) + "\n")

    md.append("## Invited Talks\n")
    for year, items in by_year(talks, talk_year):
        md.append("**%s**\n" % year)
        rows = [talk_row(re.sub(r"^%s\s*" % year, "", t).lstrip(", ")) for _, t in items]
        md.append("| Date | Talk |\n|:--|:--|\n" + "\n".join("| %s | %s |" % r for r in rows) + "\n")

    open(OUT, "w", encoding="utf-8").write("\n".join(md))
    print("wrote %s: %d publications, %d talks" % (OUT, len(pubs), len(talks)))


if __name__ == "__main__":
    main()
