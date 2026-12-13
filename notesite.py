#!/usr/bin/env python3
import html
import sys
from pathlib import Path


def md_to_html(text):
    out = []
    para = []

    def flush():
        if para:
            out.append("<p>" + html.escape(" ".join(para)) + "</p>")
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
                out.append(f"<h{level}>{html.escape(s[level:].strip())}</h{level}>")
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
