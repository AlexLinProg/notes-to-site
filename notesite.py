#!/usr/bin/env python3
import argparse
import html
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote


def wiki_link(m):
    # [[note]] or [[note|text]], text is already escaped here
    target = m.group(1).strip()
    href = quote(html.unescape(target)) + ".html"
    return f'<a class="wiki" href="{html.escape(href)}">{m.group(2) or target}</a>'


def inline(text):
    # code spans first, so nothing inside them gets formatted
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            out.append("<code>" + html.escape(part[1:-1]) + "</code>")
            continue
        s = html.escape(part)
        s = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", wiki_link, s)
        s = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1">', s)
        s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
        s = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"<em>\1</em>", s)
        out.append(s)
    return "".join(out)


LIST_RE = re.compile(r"^([-*+]|\d+[.)])\s+(.*)")


def render_table(rows):
    def cells(row):
        return [c.strip() for c in row.strip().strip("|").split("|")]

    head = None
    if len(rows) > 1 and re.fullmatch(r"\|?[\s:|-]+\|?", rows[1]) and "-" in rows[1]:
        head, rows = cells(rows[0]), rows[2:]
    out = ["<table>"]
    if head:
        out.append("<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead>")
    out.append("<tbody>")
    for row in rows:
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells(row)) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)


def md_to_html(text):
    out = []
    para = []
    quote = []
    table = []
    list_tag = None
    code = None  # lines of an open ``` block

    def flush():
        nonlocal list_tag
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
        if list_tag:
            out.append(f"</{list_tag}>")
            list_tag = None
        if quote:
            out.append("<blockquote>\n" + md_to_html("\n".join(quote)) + "\n</blockquote>")
            quote.clear()
        if table:
            out.append(render_table(table))
            table.clear()

    for line in text.splitlines():
        s = line.strip()
        if code is not None:
            if s.startswith("```"):
                out[-1] += html.escape("\n".join(code)) + "</code></pre>"
                code = None
            else:
                code.append(line)
            continue
        if s.startswith("```"):
            flush()
            lang = s[3:].strip()
            cls = f' class="lang-{html.escape(lang)}"' if lang else ""
            out.append(f"<pre><code{cls}>")
            code = []
            continue
        if not s:
            flush()
            continue
        if re.fullmatch(r"(-\s*){3,}|(\*\s*){3,}|(_\s*){3,}", s):
            flush()
            out.append("<hr>")
            continue
        if s.startswith(">"):
            if not quote:
                flush()
            quote.append(s[1:].strip())
            continue
        if s.startswith("|"):
            if not table:
                flush()
            table.append(s)
            continue
        if table:
            flush()
        if quote:
            flush()
        m = LIST_RE.match(s)
        if m:
            tag = "ul" if m.group(1)[0] in "-*+" else "ol"
            if para or tag != list_tag:
                flush()
                out.append(f"<{tag}>")
                list_tag = tag
            out.append("<li>" + inline(m.group(2)) + "</li>")
            continue
        if list_tag and line[:1] in " \t":
            # continuation of the previous list item
            out[-1] = out[-1][:-5] + " " + inline(s) + "</li>"
            continue
        if s.startswith("#"):
            level = len(s) - len(s.lstrip("#"))
            if level <= 6 and s[level:level + 1] == " ":
                flush()
                out.append(f"<h{level}>{inline(s[level:].strip())}</h{level}>")
                continue
        if list_tag:
            flush()
        para.append(s)
    if code is not None:
        out[-1] += html.escape("\n".join(code)) + "</code></pre>"
    flush()
    return "\n".join(out)


def parse_front(text):
    """Split simple `key: value` frontmatter between --- lines from the body."""
    meta = {}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return meta, text
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            body = "\n".join(lines[i + 1:])
            break
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip().lower()] = value.strip()
    else:
        return {}, text  # no closing ---, treat it all as text
    if "tags" in meta:
        raw = meta["tags"].strip("[]")
        meta["tags"] = [t.strip().strip("\"'#").lower() for t in raw.split(",") if t.strip()]
    for key in ("title", "date"):
        if key in meta:
            meta[key] = meta[key].strip("\"'")
    return meta, body


def plain_text(text, limit=3000):
    s = re.sub(r"```.*?```", " ", text, flags=re.S)
    s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"(?m)^\s*([-+]+|\d+[.)])\s", " ", s)
    s = re.sub(r"[#>*_`~|]+", " ", s)
    return " ".join(s.split())[:limit]


def first_heading(text):
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return m.group(1).strip() if m else None


def tag_slug(tag):
    return re.sub(r"[^\w-]+", "-", tag).strip("-") or "tag"


def tag_links(tags, root):
    return " ".join(f'<a class="tag" href="{root}tags/{html.escape(tag_slug(t))}.html">#{html.escape(t)}</a>'
                    for t in tags)


def note_list(notes, root):
    items = []
    for n in notes:
        date = f'<time>{html.escape(n["date"])}</time> ' if n["date"] else ""
        link = f'<a href="{root}{html.escape(quote(n["slug"]))}.html">{html.escape(n["title"])}</a>'
        tags = " " + tag_links(n["tags"], root) if n["tags"] else ""
        items.append(f"<li>{date}{link}{tags}</li>")
    return '<ul class="notes">\n' + "\n".join(items) + "\n</ul>"


def render(template, **values):
    # values are already html, except title and site_title
    def sub(m):
        return str(values.get(m.group(1), ""))
    return re.sub(r"\{\{(\w+)\}\}", sub, template)


def copy_files(src, dst):
    """Copy images and other non-markdown files, keeping folders."""
    count = 0
    dst_abs = dst.resolve()
    for path in src.rglob("*"):
        rel = path.relative_to(src)
        if any(part.startswith(".") for part in rel.parts):
            continue  # .git, .obsidian and so on
        if path.resolve().is_relative_to(dst_abs):
            continue  # output folder can live inside the notes folder
        if path.is_file() and path.suffix.lower() != ".md":
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            count += 1
    return count


def build(src, dst, template_path, site_title="Notes"):
    src, dst = Path(src), Path(dst)
    template = Path(template_path).read_text(encoding="utf-8")
    dst.mkdir(parents=True, exist_ok=True)
    site_title = html.escape(site_title)
    notes = []
    for path in sorted(src.glob("*.md")):
        meta, text = parse_front(path.read_text(encoding="utf-8"))
        note = {
            "slug": path.stem,
            "title": meta.get("title") or first_heading(text) or path.stem,
            "date": meta.get("date", ""),
            "tags": meta.get("tags", []),
            "body": text,
            "text": plain_text(text),
        }
        notes.append(note)

    # second pass, so every note knows who links to it
    backlinks = {}
    for n in notes:
        for target in set(re.findall(r"\[\[([^\]|]+)", n["body"])):
            backlinks.setdefault(target.strip().lower(), []).append(n)

    for note in notes:
        info = []
        if note["date"]:
            info.append(f'<time>{html.escape(note["date"])}</time>')
        if note["tags"]:
            info.append(tag_links(note["tags"], ""))
        content = md_to_html(note["body"])
        if info:
            content = '<p class="meta">' + " ".join(info) + "</p>\n" + content
        refs = [n for n in backlinks.get(note["slug"].lower(), []) if n is not note]
        if refs:
            content += '\n<section class="backlinks">\n<h2>Linked from</h2>\n' + note_list(refs, "") + "\n</section>"
        page = render(template, title=html.escape(note["title"]), site_title=site_title,
                      root="", content=content)
        (dst / (note["slug"] + ".html")).write_text(page, encoding="utf-8")

    # newest first, notes without a date go to the end
    notes.sort(key=lambda n: n["title"].lower())
    notes.sort(key=lambda n: n["date"], reverse=True)

    tags = {}
    for n in notes:
        for t in n["tags"]:
            tags.setdefault(t, []).append(n)

    content = "<h1>All notes</h1>\n"
    if tags:
        cloud = " ".join(
            f'<a class="tag" href="tags/{html.escape(tag_slug(t))}.html">#{html.escape(t)}</a>'
            f' <small>{len(tags[t])}</small>' for t in sorted(tags))
        content += f'<p class="tags">{cloud}</p>\n'
    content += note_list(notes, "")
    page = render(template, title="All notes", site_title=site_title, root="", content=content)
    (dst / "index.html").write_text(page, encoding="utf-8")

    if tags:
        (dst / "tags").mkdir(exist_ok=True)
    for tag, tagged in tags.items():
        content = f"<h1>#{html.escape(tag)}</h1>\n" + note_list(tagged, "../")
        page = render(template, title="#" + html.escape(tag), site_title=site_title,
                      root="../", content=content)
        (dst / "tags" / (tag_slug(tag) + ".html")).write_text(page, encoding="utf-8")

    copied = copy_files(src, dst)

    # a .js file and not .json, so search works when the site is opened from disk
    index = [{k: n[k] for k in ("slug", "title", "tags", "date", "text")} for n in notes]
    (dst / "search.js").write_text(
        "window.NOTES = " + json.dumps(index, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"done: {len(notes)} notes, {len(tags)} tags, {copied} files in {dst}")


def main(argv=None):
    here = Path(__file__).resolve().parent
    p = argparse.ArgumentParser(description="Turn a folder of markdown notes into a static site.")
    p.add_argument("src", help="folder with .md notes")
    p.add_argument("-o", "--out", default="site", help="output folder (default: site)")
    p.add_argument("-t", "--title", default="Notes", help="site title")
    p.add_argument("--template", default=here / "template.html", help="custom html template")
    args = p.parse_args(argv)

    src, out = Path(args.src), Path(args.out)
    if not src.is_dir():
        sys.exit(f"error: {src} is not a folder")
    if not Path(args.template).is_file():
        sys.exit(f"error: template {args.template} not found")
    if out.resolve() == src.resolve():
        sys.exit("error: output folder must be different from the notes folder")
    if not any(src.glob("*.md")):
        sys.exit(f"error: no .md files in {src}")
    build(src, out, args.template, args.title)


if __name__ == "__main__":
    main()
