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


def md_to_html(text):
    out = []
    para = []

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()

    for line in text.splitlines():
        s = line.strip()
        if not s:
            flush()
            continue
        if s.startswith("#"):
            level = len(s) - len(s.lstrip("#"))
            if level <= 6 and s[level:level + 1] == " ":
                flush()
                out.append(f"<h{level}>{inline(s[level:].strip())}</h{level}>")
                continue
        para.append(s)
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
