
from pathlib import Path

from pypdf import PdfReader


def extract_resume_data(file_path: str | Path) -> dict:
    """
    Extract text, page information and hyperlinks from a PDF resume.

    This function does not modify the original PDF.
    """

    pdf_path = Path(file_path)

    if not pdf_path.is_file():
        raise FileNotFoundError(
            f"Resume file not found: {pdf_path}"
        )

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    reader = PdfReader(str(pdf_path))

    if reader.is_encrypted:
        raise ValueError(
            "Encrypted PDFs are not supported yet."
        )

    pages = []
    all_text = []
    links = []

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""

        pages.append({
            "page_number": page_number,
            "text": page_text,
            "character_count": len(page_text),
        })

        all_text.append(page_text)

        # Extract clickable PDF link annotations.
        annotations = page.get("/Annots") or []

        for annotation_ref in annotations:
            annotation = annotation_ref.get_object()

            if annotation.get("/Subtype") != "/Link":
                continue

            action = annotation.get("/A")

            if action:
                if hasattr(action, "get_object"):
                    action = action.get_object()

                uri = action.get("/URI") if hasattr(action, "get") else None

                if uri:
                    link = {
                        "page_number": page_number,
                        "uri": str(uri),
                    }

                    if link not in links:
                        links.append(link)

    full_text = "\n\n".join(all_text).strip()

    if not full_text:
        raise ValueError(
            "No selectable text found. OCR may be required."
        )

    return {
        "filename": pdf_path.name,
        "page_count": len(reader.pages),
        "character_count": len(full_text),
        "text": full_text,
        "pages": pages,
        "links": links,
    }


def get_resume_sections(text: str) -> dict:
    """
    Split extracted resume text into recognizable sections.

    This is a basic heading-based parser, not an AI interpretation.
    Unrecognized content is retained under 'other'.
    """

    section_aliases = {
        "professional_summary": [
            "PROFESSIONAL SUMMARY",
            "SUMMARY",
            "PROFILE",
            "ABOUT ME",
        ],
        "technical_skills": [
            "TECHNICAL SKILLS",
            "SKILLS",
            "TECHNOLOGIES",
        ],
        "experience": [
            "PROFESSIONAL EXPERIENCE",
            "WORK EXPERIENCE",
            "EXPERIENCE",
        ],
        "projects": [
            "PROJECTS",
            "PERSONAL PROJECTS",
            "ACADEMIC PROJECTS",
        ],
        "education": [
            "EDUCATION",
            "ACADEMIC QUALIFICATIONS",
        ],
        "certifications": [
            "CERTIFICATIONS",
            "CERTIFICATES",
        ],
    }

    sections = {
        name: []
        for name in section_aliases
    }
    sections["other"] = []

    current_section = "other"

    heading_lookup = {}

    for section_name, aliases in section_aliases.items():
        for alias in aliases:
            heading_lookup[alias] = section_name

    for line in text.splitlines():
        cleaned = line.strip()

        if not cleaned:
            continue

        normalized = cleaned.upper().strip(" :")

        matched_section = heading_lookup.get(normalized)

        if matched_section:
            current_section = matched_section
            continue

        sections[current_section].append(cleaned)

    return {
        name: "\n".join(lines).strip()
        for name, lines in sections.items()
    }
