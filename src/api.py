import json
from datetime import date
from pathlib import Path
from uuid import UUID, uuid4
from tempfile import TemporaryDirectory

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from docx import Document

from src.validator import validate_input
from src.pricing import calculate_pricing
from src.generator import generate_proposal

app = FastAPI(
    title="Arriello AI Proposal API",
    version="0.1.0"
)

ROOT = Path(__file__).resolve().parent.parent
JOBS = ROOT / "outputs" / "api_jobs"
FILENAME = "OP-DEMO-001_GDS_Draft_v0.1.docx"


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "service": "Arriello Proposal Engine"
    }


@app.post("/api/generate")
def generate(payload: dict):

    try:
        with TemporaryDirectory() as temp:
            input_file = Path(temp) / "input.json"
            input_file.write_text(
                json.dumps(payload),
                encoding="utf-8"
            )
            data = validate_input(input_file)

        pricing = calculate_pricing(
            ROOT / "inputs" / "Pricing_Rate_Card.xlsx",
            data["quantities"],
            scope_gap=True
        )

    except (ValueError, KeyError, TypeError) as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    values = {
        key: value if value is not None else "[INPUT REQUIRED]"
        for key, value in data["template_fields"].items()
    }

    values.update(pricing)
    values["VersionNum"] = "0.1"
    values["DateMDY"] = date.today().strftime("%d %B %Y")

    job_id = str(uuid4())
    job_folder = JOBS / job_id
    output = job_folder / FILENAME

    generate_proposal(
        ROOT / "templates" / "GDS_Proposal_Template.docx",
        output,
        values
    )

    doc = Document(output)
    doc.core_properties.title = (
        f"Proposal for {values['ClientNameLong']}"
    )
    doc.save(output)

    review = {
        "job_id": job_id,
        "opportunity": values["OPNum"],
        "source_references": data["source_references"],
        "historical_proposals": data["historical_proposals"],
        "gap_analysis": data["gap_analysis"],
        "pricing": pricing,
        "review_status": "Pending SME review",
        "source_links_verified": False
    }

    (job_folder / "internal_review.json").write_text(
        json.dumps(review, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    return {
        "status": "success",
        "job_id": job_id,
        "opportunity": values["OPNum"],
        "filename": FILENAME,
        "confirmed_subtotal": pricing["CONFIRMED_SUBTOTAL"],
        "grand_total": pricing["GRAND_TOTAL"],
        "download_url": f"/api/download/{job_id}",
        "review_status": "Pending SME review"
    }


@app.get("/api/download/{job_id}")
def download(job_id: UUID):
    file = JOBS / str(job_id) / FILENAME

    if not file.is_file():
        raise HTTPException(
            status_code=404,
            detail="Proposal not found"
        )

    return FileResponse(
        file,
        filename=FILENAME,
        media_type=(
            "application/vnd.openxmlformats-officedocument"
            ".wordprocessingml.document"
        )
    )
