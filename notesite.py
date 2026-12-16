#!/usr/bin/env python3
import html
import re
import sys
from pathlib import Path


def inline(text):
    # code spans first, so nothing inside them gets formatted
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            out.append("<code>" + html.escape(part[1:-1]) + "</code>")
            continue
        s = html.escape(part)
        s = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1">', s)
        s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
        s = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"<em>\1</em>", s)
        out.append(s)
    return "".join(out)


LIST_RE = re.compile(r"^([-*+]|\d+[.)])\s+(.*)")


def md_to_html(text):
    out = []
    para = []
    quote = []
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


def build(src, dst):
    src, dst = Path(src), Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for path in sorted(src.glob("*.md")):
        body = md_to_html(path.read_text(encoding="utf-8"))
        page = f"<!doctype html>\n<meta charset=\"utf-8\">\n<title>{html.escape(path.stem)}</title>\n{body}\n"
        (dst / (path.stem + ".html")).write_text(page, encoding="utf-8")
        print("wrote", path.stem + ".html")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "notes", sys.argv[2] if len(sys.argv) > 2 else "site")
