
from pathlib import Path

import pytest

from jobpilot.services import resume_parser
from jobpilot.services.resume_parser import (
    extract_resume_data,
    get_resume_sections,
)


class FakeAction:
    """Simulates a PDF link action object."""

    def __init__(self, uri):
        self.uri = uri

    def get_object(self):
        return {
            "/URI": self.uri,
        }


class FakeAnnotation:
    """Simulates a PDF link annotation."""

    def __init__(self, uri):
        self.uri = uri

    def get_object(self):
        return {
            "/Subtype": "/Link",
            "/A": FakeAction(self.uri),
        }


class FakePage:
    """Simulates a PDF page."""

    def __init__(self, text, annotations=None):
        self.text = text
        self.annotations = annotations or []

    def extract_text(self):
        return self.text

    def get(self, key):
        if key == "/Annots":
            return self.annotations

        return None


class FakePdfReader:
    """Simulates a PDF reader with two pages."""

    def __init__(self, path):
        self.is_encrypted = False

        self.pages = [
            FakePage(
                "PROFESSIONAL SUMMARY\nPython developer",
                [
                    FakeAnnotation(
                        "https://github.com/example"
                    )
                ],
            ),
            FakePage(
                "TECHNICAL SKILLS\nPython, SQL"
            ),
        ]


def test_extract_resume_data(monkeypatch, tmp_path):
    pdf = tmp_path / "resume.pdf"
    pdf.write_bytes(b"fake pdf")

    monkeypatch.setattr(
        resume_parser,
        "PdfReader",
        FakePdfReader,
    )

    result = extract_resume_data(pdf)

    assert result["filename"] == "resume.pdf"
    assert result["page_count"] == 2
    assert result["character_count"] > 0

    assert "Python developer" in result["text"]
    assert len(result["pages"]) == 2

    assert len(result["links"]) == 1
    assert (
        result["links"][0]["uri"]
        == "https://github.com/example"
    )


def test_missing_resume_file():
    with pytest.raises(FileNotFoundError):
        extract_resume_data("missing_resume.pdf")


def test_unsupported_file_format(tmp_path):
    file = tmp_path / "resume.docx"
    file.write_text("test", encoding="utf-8")

    with pytest.raises(ValueError, match="Only PDF"):
        extract_resume_data(file)


def test_encrypted_pdf_is_rejected(monkeypatch, tmp_path):
    class EncryptedReader:
        def __init__(self, path):
            self.is_encrypted = True

    pdf = tmp_path / "encrypted.pdf"
    pdf.write_bytes(b"fake")

    monkeypatch.setattr(
        resume_parser,
        "PdfReader",
        EncryptedReader,
    )

    with pytest.raises(ValueError, match="Encrypted"):
        extract_resume_data(pdf)


def test_pdf_without_selectable_text_is_rejected(
    monkeypatch,
    tmp_path,
):
    class EmptyReader:
        def __init__(self, path):
            self.is_encrypted = False
            self.pages = [
                FakePage("")
            ]

    pdf = tmp_path / "image_resume.pdf"
    pdf.write_bytes(b"fake")

    monkeypatch.setattr(
        resume_parser,
        "PdfReader",
        EmptyReader,
    )

    with pytest.raises(
        ValueError,
        match="No selectable text",
    ):
        extract_resume_data(pdf)


def test_resume_section_detection():
    text = """
PROFESSIONAL SUMMARY
Python developer with backend experience.

TECHNICAL SKILLS
Python, Java, PostgreSQL

PROFESSIONAL EXPERIENCE
Software Developer Intern

PROJECTS
EnterpriseIQ

EDUCATION
B.Tech Computer Science

CERTIFICATIONS
Cloud Certification
"""

    sections = get_resume_sections(text)

    assert (
        "Python developer"
        in sections["professional_summary"]
    )

    assert (
        "PostgreSQL"
        in sections["technical_skills"]
    )

    assert (
        "Software Developer Intern"
        in sections["experience"]
    )

    assert (
        "EnterpriseIQ"
        in sections["projects"]
    )

    assert (
        "B.Tech"
        in sections["education"]
    )

    assert (
        "Cloud Certification"
        in sections["certifications"]
    )


def test_unrecognized_content_is_preserved():
    sections = get_resume_sections(
        "AVIJIT ACHARYA\nCustom heading content"
    )

    assert "AVIJIT ACHARYA" in sections["other"]
    assert "Custom heading content" in sections["other"]
