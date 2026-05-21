---
name: pptx-template-course-decks
description: >
  Reuse an existing PPTX teaching template to generate a new course slide deck set while preserving
  the original slide master, theme, layouts, footer chrome, and page structure. Use when the user
  provides a reference PPTX template and wants a new course, lecture series, or chapter deck in the
  same style, especially for Chinese university teaching materials, lecture PPT, 课程PPT, 教学课件, or
  "按这个PPT模板生成新课件".
---

# PPTX Template Course Decks

## Overview

This skill turns a real teaching PPTX into a reusable course-deck generator. It keeps the source
template's master/theme/layout package intact, trims or reuses a fixed slide skeleton, and replaces
slide text plus speaker notes with new course content.

Use this skill when the user says things like:

- "按这个 PPT 模板给我做一门新课的课件"
- "参考这个现有课件格式，生成 12 讲 PPT"
- "保留母版和版式，不是仿风格"
- "把这套教学 PPT 模板封装成可复用工具"

## Core Capabilities

1. Reuse a real `.pptx` as the source package instead of redrawing a similar deck.
2. Preserve `slideMaster`, `slideLayout`, `theme`, and existing footer/title chrome.
3. Replace slide text and notes in bulk from structured JSON course content.
4. Trim the original deck down to a fixed teaching skeleton such as 15 slides per lecture.
5. Produce a manifest describing the template source, output files, and generation method.

## Workflow

### 1. Inspect the source template

Before generating anything:

- Confirm the user wants actual template reuse, not just style imitation.
- Inspect the template `.pptx` package structure.
- Determine whether the deck is driven mainly by slide masters/layouts or by per-slide text boxes.

For package inspection, use `scripts/inspect_template.py`.

Typical checks:

- how many slides the template has
- whether there is one layout or many layouts
- whether notes pages already exist
- whether visible page chrome is stored in master/layout or repeated on each slide

### 2. Prepare structured course data

The generator expects a JSON file with:

- `course`
- `lessons`

Each lesson should normally include:

- `no`
- `title`
- `subtitle`
- `objectives`
- `key_points`
- `difficult_points`
- `sections`
- `case`
- `link`
- `homework`

See `assets/examples/example_course_data.json`.

### 3. Generate the new deck set

Run:

```bash
python scripts/generate_course_decks.py ^
  --template "path\\to\\template.pptx" ^
  --data "path\\to\\course_data.json" ^
  --output-dir "path\\to\\output" ^
  --course-name "课程名称"
```

Useful optional flags:

- `--slide-count 15`
- `--teacher "教师姓名"`
- `--school "学校或学院名称"`
- `--template-copy-name "源模板.pptx"`

The script will:

- copy the PPTX package
- remove extra slides beyond the selected skeleton length
- replace the text boxes on each kept slide
- replace the first notes text box with slide notes
- preserve the template package assets

### 4. Verify the result

Always check:

- generated deck count
- slide count per deck
- `slideMaster1.xml`, `slideLayout1.xml`, `theme1.xml` are preserved
- no stale old-course terms remain

If available, also render or open a sample deck for visual QA.

Use `scripts/verify_generated_decks.py` for structural verification.

## When to Read References

- Read `references/json_schema.md` when the input course data needs shaping.
- Read `references/template_reuse_notes.md` when deciding whether a template is safe to reuse by XML replacement.
- Read `references/github_publish.md` when preparing the skill repo for sharing.

## Assets

- `assets/template/` stores the reference PPTX template used for reuse.
- `assets/examples/` stores example course JSON and output manifest samples.

## Notes

- This skill is optimized for teaching decks with a stable repeated skeleton.
- If the template relies on highly varied slide-by-slide layouts, inspect first before bulk generation.
- Prefer XML/package editing over rebuilding slides when exact template fidelity matters.
