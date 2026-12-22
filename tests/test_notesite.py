import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import notesite  # noqa: E402


class InlineTest(unittest.TestCase):
    def test_bold_italic_code(self):
        out = notesite.inline("**b** *i* `x < y`")
        self.assertEqual(out, "<strong>b</strong> <em>i</em> <code>x &lt; y</code>")

    def test_no_format_inside_code(self):
        self.assertEqual(notesite.inline("`**a**`"), "<code>**a**</code>")

    def test_escapes_html(self):
        self.assertIn("&lt;script&gt;", notesite.inline("<script>"))

    def test_snake_case_is_not_italic(self):
        self.assertEqual(notesite.inline("my_var_name"), "my_var_name")

    def test_links_and_images(self):
        self.assertEqual(notesite.inline("[a](b.html)"), '<a href="b.html">a</a>')
        self.assertEqual(notesite.inline("![x](p.png)"), '<img src="p.png" alt="x">')

    def test_wiki_link(self):
        out = notesite.inline("[[my note|here]]")
        self.assertEqual(out, '<a class="wiki" href="my%20note.html">here</a>')


class BlockTest(unittest.TestCase):
    def test_heading_and_paragraph(self):
        out = notesite.md_to_html("# Title\n\nline one\nline two")
        self.assertEqual(out, "<h1>Title</h1>\n<p>line one line two</p>")

    def test_lists(self):
        out = notesite.md_to_html("- a\n- b\n\n1. c")
        self.assertEqual(out, "<ul>\n<li>a</li>\n<li>b</li>\n</ul>\n<ol>\n<li>c</li>\n</ol>")

    def test_code_block_keeps_text(self):
        out = notesite.md_to_html("```py\n# not a heading\n  x = 1\n```")
        self.assertEqual(out, '<pre><code class="lang-py"># not a heading\n  x = 1</code></pre>')

    def test_unclosed_code_block(self):
        self.assertTrue(notesite.md_to_html("```\ncode").endswith("</code></pre>"))

    def test_quote(self):
        out = notesite.md_to_html("> one\n> two\n\nafter")
        self.assertEqual(out, "<blockquote>\n<p>one two</p>\n</blockquote>\n<p>after</p>")

    def test_table(self):
        out = notesite.md_to_html("| a | b |\n|---|---|\n| 1 | 2 |")
        self.assertIn("<th>a</th><th>b</th>", out)
        self.assertIn("<td>1</td><td>2</td>", out)

    def test_hr(self):
        self.assertEqual(notesite.md_to_html("a\n\n---\n\nb"), "<p>a</p>\n<hr>\n<p>b</p>")


class FrontTest(unittest.TestCase):
    def test_parse(self):
        meta, body = notesite.parse_front('---\ntitle: "Hi"\ntags: [A, b]\n---\ntext')
        self.assertEqual(meta, {"title": "Hi", "tags": ["a", "b"]})
        self.assertEqual(body, "text")

    def test_tags_with_commas(self):
        meta, _ = notesite.parse_front("---\ntags: one, two\n---\n")
        self.assertEqual(meta["tags"], ["one", "two"])

    def test_no_front(self):
        self.assertEqual(notesite.parse_front("# hi"), ({}, "# hi"))

    def test_not_closed(self):
        text = "---\ntitle: x\nno end"
        self.assertEqual(notesite.parse_front(text), ({}, text))


class BuildTest(unittest.TestCase):
    def test_build_example(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            notesite.build(ROOT / "example", out, ROOT / "template.html", "Test")
            index = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn("Welcome", index)
            self.assertTrue((out / "welcome.html").exists())
            self.assertTrue((out / "tags" / "notesite.html").exists())
            self.assertIn("window.NOTES", (out / "search.js").read_text(encoding="utf-8"))
            # newest note goes first
            self.assertLess(index.index("Markdown cheatsheet"), index.index("Reading list"))

    def test_backlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            notesite.build(ROOT / "example", out, ROOT / "template.html")
            page = (out / "markdown cheatsheet.html").read_text(encoding="utf-8")
            self.assertIn("Linked from", page)
            self.assertIn('href="welcome.html"', page)
            self.assertNotIn("Linked from", (out / "welcome.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
