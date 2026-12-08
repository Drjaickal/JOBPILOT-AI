
from pathlib import Path

from jobpilot.database import SessionLocal
from jobpilot.services.resume_service import get_original_resume
from pypdf import PdfReader


db = SessionLocal()

try:
    candidate_id = 1

    resume = get_original_resume(db, candidate_id)

    if resume is None:
        raise RuntimeError("Master resume not found.")

    pdf_path = Path(resume.file_path)

    print("Master resume:", resume.filename)
    print("File exists:", pdf_path.is_file())

    if not pdf_path.is_file():
        raise FileNotFoundError(pdf_path)

    reader = PdfReader(str(pdf_path))

    print("PDF pages:", len(reader.pages))

    extracted_text = "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )

    print("Extracted characters:", len(extracted_text))
    print("\n--- RESUME TEXT PREVIEW ---\n")
    print(extracted_text[:3000])

    if not extracted_text.strip():
        print(
            "\nWARNING: No selectable text found. "
            "This PDF may require OCR."
        )
    else:
        print("\nPDF extraction test: PASSED")

finally:
    db.close()
