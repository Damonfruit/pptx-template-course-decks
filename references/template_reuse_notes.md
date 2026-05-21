# Template Reuse Notes

This skill is for real teaching PPTX templates, not for style imitation.

## Safe reuse assumptions

- The template already contains the intended chrome, footer, and repeated geometry.
- The lecture skeleton is stable across the series.
- Each slide has enough text boxes to host the replacement content.

## Inspect first when

- the template has many slide layouts
- the deck mixes charts, tables, and image-heavy slides
- notes slides are important to preserve
- some slides contain media or grouped objects that should not be overwritten

## Preserve

- `ppt/slideMasters/`
- `ppt/slideLayouts/`
- `ppt/theme/`
- `ppt/notesMasters/` when present

## Verify

- slide count after trimming
- master/theme/layout equality with the source template
- no stale source-course wording in slide text or notes
