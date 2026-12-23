# notesite

Turns a folder of markdown notes into a small static site with search and tags.
One Python script plus one html template, no pip install, nothing to set up.

I made it because I keep notes in plain .md files and wanted to open them as a normal site
(or put them on GitHub Pages) without pulling a big static site generator for that.

## What it does

- every `.md` file becomes a page, index page lists them newest first
- tags from frontmatter, a page for each tag
- search over titles, tags and text, works right in the browser, even when you open the site from disk
- `[[wiki links]]` between notes, like in Obsidian, and "Linked from" at the bottom of a note
- images and other files from the notes folder are copied as is
- dark theme if your system is dark, looks ok on a phone

## How to run

Needs Python 3.9 or newer.

```
python notesite.py example -o site
```

Then open `site/index.html`. For your own notes just point it to your folder:

```
python notesite.py ~/notes -o site --title "My notes"
```

## Notes format

Frontmatter is optional:

```
---
title: Reading list
date: 2026-11-20
tags: [books, winter]
---
```

No title - it takes the first `# heading`, and if there is none, the file name.
Dates are sorted as text, so better write them like `2026-11-20`.

Markdown support is basic on purpose: headings, paragraphs, lists, code blocks, quotes, links, images,
simple tables, bold and italic. Nested lists are not there yet.

## Changing the look

All html, css and the search script live in `template.html`. Copy it, change what you want and pass it:

```
python notesite.py ~/notes -o site --template my-template.html
```

Placeholders: `{{title}}`, `{{site_title}}`, `{{content}}` and `{{root}}` (path back to the site root, needed for tag pages).

## Tests

```
python -m unittest discover -s tests
```

## What next

Notes from subfolders and nested lists. Maybe a small watch mode, so the site rebuilds when a note changes)
