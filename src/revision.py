import json
import re
from pathlib import Path
from docx import Document

ALLOWED_SECTIONS = {
    "Executive Summary.",
    "Arriello Overview.",
    "Project Summary.",
    "Deliverables in Scope.",
    "Arriello Delivery of Services.",
    "Responsibilities and assumptions",
    "Next steps"
}


def revise_section(source, output, heading,
                   expected_text, new_text, new_version):

    source = Path(source)
    output = Path(output)

    if source.resolve() == output.resolve() or output.exists():
        raise ValueError("A new document version is required.")

    if heading not in ALLOWED_SECTIONS:
        raise ValueError("Section not authorized for revision.")

    if not new_text.strip():
        raise ValueError("Replacement content cannot be empty.")

    doc = Document(source)
    paragraphs = doc.paragraphs

    matches = [
        i for i, p in enumerate(paragraphs)
        if p.text.strip() == heading
    ]

    if len(matches) != 1:
        raise ValueError("Section heading is missing or ambiguous.")

    target_index = matches[0] + 1
    target = paragraphs[target_index]

    if target.text != expected_text:
        raise ValueError(
            "Section has changed since review. "
            "Manual confirmation required."
        )

    if len(target.runs) != 1:
        raise ValueError("Complex formatting requires manual review.")

    version_indexes = [
        i for i, p in enumerate(paragraphs)
        if p.text.startswith("Version:")
    ]

    if len(version_indexes) != 1:
        raise ValueError("Version field is missing or ambiguous.")

    version_index = version_indexes[0]
    version = paragraphs[version_index]

    if len(version.runs) != 1:
        raise ValueError("Complex version formatting.")

    before = [p._p.xml for p in paragraphs]
    tables_before = [t._tbl.xml for t in doc.tables]

    old_version = version.text
    old_text = target.text

    target.runs[0].text = new_text

    version.runs[0].text = re.sub(
        r"^Version:\s*\S+",
        f"Version: {new_version}",
        old_version,
        count=1
    )

    changed = [
        i for i, p in enumerate(doc.paragraphs)
        if p._p.xml != before[i]
    ]

    if set(changed) != {target_index, version_index}:
        raise ValueError("Unexpected content changes detected.")

    if tables_before != [t._tbl.xml for t in doc.tables]:
        raise ValueError("Unexpected table changes detected.")

    doc.save(output)

    log_path = output.with_suffix(".revision.json")

    with log_path.open("x", encoding="utf-8") as f:
        json.dump({
            "source": source.name,
            "output": output.name,
            "section": heading,
            "previous_content": old_text,
            "revised_content": new_text,
            "review_status": "Pending SME and source review",
            "tables_changed": False
        }, f, indent=2)

    print("Revision successful.")
    print("Modified section:", heading)
    print("Other paragraphs unchanged.")
    print("All tables unchanged.")
    print("New document:", output)
