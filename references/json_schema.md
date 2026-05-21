# Course JSON Schema

The generator expects a JSON object with two top-level keys:

```json
{
  "course": {
    "title": "Course title",
    "subtitle": "Optional subtitle",
    "school": "Optional school line",
    "theme": {
      "navy": "1F3A5F",
      "blue": "2F6FA5",
      "sand": "EDE6DA",
      "orange": "E47A2E",
      "ink": "1A1A1A",
      "gray": "6B7280"
    }
  },
  "lessons": []
}
```

## Lesson fields

Each lesson should provide:

- `no`: lecture number, starting at 1
- `title`: lecture title
- `subtitle`: short helper line
- `objectives`: list of teaching goals
- `key_points`: list of key points
- `difficult_points`: list of difficult points
- `sections`: list of section objects
- `case`: one short engineering or application case
- `link`: one paragraph linking to adjacent courses or applications
- `homework`: list of 1-2 reflection or exercise prompts

Each section should provide:

- `title`: section title
- `bullets`: list of concise bullet strings

## Recommended shape

- Keep each lesson modular and repeatable.
- Keep section bullets short enough for 15-slide lecture skeletons.
- Put real lecture logic in the data, not in the script.
