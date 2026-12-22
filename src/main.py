import json
from datetime import date
from pathlib import Path
from docx import Document

from src.validator import validate_input
from src.pricing import calculate_pricing
from src.generator import generate_proposal


def main():
    data = validate_input("inputs/copilot_output.json")

    values = {
        key: value if value is not None else "[INPUT REQUIRED]"
        for key, value in data["template_fields"].items()
    }

    pricing = calculate_pricing(
        "inputs/Pricing_Rate_Card.xlsx",
        data["quantities"],
        scope_gap=True
    )

    values.update(pricing)
    values["VersionNum"] = "0.1"
    values["DateMDY"] = date.today().strftime("%d %B %Y")

    output = generate_proposal(
        "templates/GDS_Proposal_Template.docx",
        "outputs/OP-DEMO-001_GDS_Draft_v0.1.docx",
        values
    )

    # Correct internal Word title metadata.
    doc = Document(output)
    doc.core_properties.title = f"Proposal for {values['ClientNameLong']}"
    doc.save(output)

    internal_review = {
        "opportunity": values["OPNum"],
        "version": values["VersionNum"],
        "historical_proposals": data["historical_proposals"],
        "source_references": data["source_references"],
        "gap_analysis": data["gap_analysis"],
        "pricing": pricing,
        "review_status": "Pending human SME and commercial review",
        "source_links_verified": False
    }

    audit_path = Path(
        "outputs/OP-DEMO-001_Internal_Review_v0.1.json"
    )

    with audit_path.open("x", encoding="utf-8") as f:
        json.dump(internal_review, f, indent=2, ensure_ascii=False)

    print("\n=== GENERATION COMPLETE ===")
    print("Confirmed subtotal:", pricing["CONFIRMED_SUBTOTAL"])
    print("Grand total:", pricing["GRAND_TOTAL"])
    print("Proposal:", output)
    print("Internal review:", audit_path)


if __name__ == "__main__":
    main()
