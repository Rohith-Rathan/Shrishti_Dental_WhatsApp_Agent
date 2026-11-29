from app.knowledge.markdown_sections import extract_bullets, parse_sections, parse_table

DOC = """# Title

Intro text.

## 1. First

- **Name:** Alpha
- **Code:** `abc-123`

### Child A

Child body.

```
## Not a heading
```

## 2. Second

| Day | Hours |
|---|---|
| Monday | Closed |
| Tuesday | 09:00–20:00 |

Trailing text.
"""


def test_heading_tree_and_raw_slices() -> None:
    root = parse_sections(DOC)
    title = root.children[0]
    assert title.title == "Title" and title.level == 1
    first = root.find("First", level=2)
    assert first is not None
    assert [c.title for c in first.children] == ["Child A"]
    assert "Child body." in first.raw and "## 2. Second" not in first.raw
    second = root.find("Second", level=2)
    assert second is not None and second.raw.startswith("## 2. Second")


def test_headings_inside_fences_are_ignored() -> None:
    root = parse_sections(DOC)
    assert root.find("Not a heading") is None
    child = root.find("Child A")
    assert child is not None and "## Not a heading" in child.body


def test_extract_bullets_strips_code_and_keeps_first() -> None:
    bullets = extract_bullets("- **Name:** Alpha\n- **Code:** `abc-123`\n- **Name:** Beta\n- plain")
    assert bullets == {"Name": "Alpha", "Code": "abc-123"}


def test_parse_table_skips_header_and_separator() -> None:
    second = parse_sections(DOC).find("Second")
    assert second is not None
    assert parse_table(second.body) == [["Monday", "Closed"], ["Tuesday", "09:00–20:00"]]


def test_crlf_is_normalized() -> None:
    root = parse_sections(DOC.replace("\n", "\r\n"))
    assert root.find("First") is not None
