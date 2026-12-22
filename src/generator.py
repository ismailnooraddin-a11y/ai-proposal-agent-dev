import re
from pathlib import Path
from docx import Document
from docx.text.paragraph import Paragraph

PATTERN = re.compile(r"<<([A-Za-z0-9_-]+)>>")


def get_paragraphs(doc):
    parts = [doc.part]

    for part in doc.part.related_parts.values():
        if "header" in part.content_type or "footer" in part.content_type:
            parts.append(part)

    for part in parts:
        for element in part.element.xpath(".//w:p"):
            yield Paragraph(element, doc)


def get_placeholders(doc):
    fields = set()
    for paragraph in get_paragraphs(doc):
        fields.update(PATTERN.findall(paragraph.text))
    return fields


def replace_placeholders(paragraph, values):
    runs = paragraph.runs
    text = "".join(run.text for run in runs)

    positions = []
    for i, run in enumerate(runs):
        positions.extend(
            (i, offset) for offset in range(len(run.text))
        )

    for match in reversed(list(PATTERN.finditer(text))):
        value = str(values[match.group(1)])

        first, start = positions[match.start()]
        last, end = positions[match.end() - 1]

        if first == last:
            run = runs[first]
            run.text = (
                run.text[:start] + value + run.text[end + 1:]
            )
        else:
            runs[first].text = runs[first].text[:start] + value

            for i in range(first + 1, last):
                runs[i].text = ""

            runs[last].text = runs[last].text[end + 1:]


def generate_proposal(template_path, output_path, values):
    template_path = Path(template_path)
    output_path = Path(output_path)

    if template_path.resolve() == output_path.resolve():
        raise ValueError("Cannot overwrite the original template.")

    if output_path.exists():
        raise FileExistsError("Output already exists. Use a new version.")

    doc = Document(template_path)
    required = get_placeholders(doc)

    missing = required - values.keys()

    if missing:
        raise ValueError(f"Missing fields: {sorted(missing)}")

    for field in required:
        value = values[field]

        if value is None or not str(value).strip():
            raise ValueError(f"Empty value: {field}")

        if PATTERN.search(str(value)):
            raise ValueError(f"Invalid placeholder in value: {field}")

    for paragraph in get_paragraphs(doc):
        replace_placeholders(paragraph, values)

    unresolved = get_placeholders(doc)

    if unresolved:
        raise ValueError(f"Unresolved placeholders: {sorted(unresolved)}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_path)

    print(f"Proposal generated: {output_path}")
    print(f"Validated template fields: {len(required)}")

    return output_path
