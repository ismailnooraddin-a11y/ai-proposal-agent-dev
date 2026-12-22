import json

REQUIRED_FIELDS = {
    "ClientNameLong", "TitleRFP", "OPNum",
    "ContactFirstName", "ContactLastName", "ContactTitle",
    "STUDY_ID", "STUDY_PHASE", "COUNTRIES",
    "PATIENTS", "DURATION", "START_DATE",
    "EXECUTIVE_SUMMARY", "COMPANY_OVERVIEW",
    "PROJECT_SUMMARY", "DELIVERABLES", "DELIVERY_MODEL",
    "RESPONSIBILITIES", "PRICING_ASSUMPTIONS", "NEXT_STEPS"
}


def validate_input(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    fields = data["template_fields"]

    if set(fields) != REQUIRED_FIELDS:
        raise ValueError("Template fields do not match expected schema.")

    for key, value in fields.items():
        if value is not None and (
            not isinstance(value, str) or not value.strip()
        ):
            raise ValueError(f"Invalid field: {key}")

    # Verified baseline for this specific synthetic RFP.
    expected = {
        "OPNum": "OP-DEMO-001",
        "ClientNameLong": "NovaCura Therapeutics",
        "ContactFirstName": "Maya",
        "ContactLastName": "Vale",
        "STUDY_ID": "NC-DEMO-02",
        "STUDY_PHASE": "Phase II",
        "COUNTRIES": "Germany; France",
        "PATIENTS": "150 planned participants",
        "DURATION": "24 months",
        "START_DATE": None
    }

    for key, value in expected.items():
        if fields[key] != value:
            raise ValueError(f"RFP discrepancy: {key}")

    expected_quantities = {
        "GDS-01": 1,
        "GDS-02": None,
        "GDS-03": None,
        "GDS-04": None,
        "GDS-05": 24,
        "GDS-06": 24
    }

    if data["quantities"] != expected_quantities:
        raise ValueError("Quantities differ from verified demo RFP.")

    for qty in data["quantities"].values():
        if qty is not None and (type(qty) is not int or qty < 0):
            raise ValueError("Invalid quantity.")

    sources = data["source_references"]

    if not sources:
        raise ValueError("Source references missing.")

    referenced_fields = set()

    for source in sources:
        for key in ("field", "filename", "section", "evidence"):
            if not isinstance(source.get(key), str) or not source[key].strip():
                raise ValueError(f"Incomplete source reference: {key}")

        referenced_fields.update(
            item.strip() for item in source["field"].split(",")
        )

    if REQUIRED_FIELDS - referenced_fields:
        raise ValueError("Some template fields lack source references.")

    gaps = data["gap_analysis"]

    for number in range(1, 8):
        requirement = f"R-{number:02d}"
        if not any(g["requirement"].startswith(requirement) for g in gaps):
            raise ValueError(f"Missing RFP assessment: {requirement}")

    print("Validation passed.")
    print(f"Template fields: {len(fields)}")
    print(f"Source references: {len(sources)}")
    print(f"Gap records: {len(gaps)}")

    return data
