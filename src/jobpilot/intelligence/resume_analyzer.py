
import re

from pydantic import BaseModel, ConfigDict, Field

from jobpilot.ai.ollama_client import OllamaClient


class EvidenceFact(BaseModel):
    """A resume fact with its supporting source quotation."""

    model_config = ConfigDict(extra="forbid")

    value: str
    evidence: str


class ResumeAnalysis(BaseModel):
    """Structured information extracted from a master resume."""

    model_config = ConfigDict(extra="forbid")

    professional_summary: str = ""
    summary_evidence: str = ""

    skills: list[EvidenceFact] = Field(default_factory=list)
    education: list[EvidenceFact] = Field(default_factory=list)
    experience: list[EvidenceFact] = Field(default_factory=list)
    projects: list[EvidenceFact] = Field(default_factory=list)
    achievements: list[EvidenceFact] = Field(default_factory=list)
    certifications: list[EvidenceFact] = Field(default_factory=list)


def normalize_text(text: str) -> str:
    """Normalize whitespace and case for evidence comparison."""

    return re.sub(r"\s+", " ", text).strip().casefold()


def verify_evidence(
    analysis: ResumeAnalysis,
    original_text: str,
) -> dict:
    """
    Verify whether each AI-generated fact has a quotation
    present in the original extracted resume text.

    Note: This checks quotation presence, not semantic accuracy.
    """

    normalized_source = normalize_text(original_text)
    result = analysis.model_dump()

    fact_categories = [
        "skills",
        "education",
        "experience",
        "projects",
        "achievements",
        "certifications",
    ]

    verified_count = 0
    unverified_count = 0

    for category in fact_categories:
        for fact in result[category]:
            evidence = normalize_text(fact["evidence"])

            verified = bool(
                evidence and evidence in normalized_source
            )

            fact["verified"] = verified

            if verified:
                verified_count += 1
            else:
                unverified_count += 1

    summary_evidence = normalize_text(
        analysis.summary_evidence
    )

    result["summary_verified"] = bool(
        summary_evidence
        and summary_evidence in normalized_source
    )

    result["verification"] = {
        "verified_facts": verified_count,
        "unverified_facts": unverified_count,
        "all_facts_verified": unverified_count == 0,
    }

    return result


class ResumeAnalyzer:

    def __init__(self, client: OllamaClient | None = None):
        self.client = client or OllamaClient()

    def analyze(self, resume_text: str) -> dict:
        if not resume_text or not resume_text.strip():
            raise ValueError("Resume text cannot be empty.")

        prompt = f"""
Analyze the following candidate resume.

Extract these categories:
1. Professional summary
2. Technical and other skills
3. Education
4. Professional experience and internships
5. Projects
6. Explicit achievements and measurable results
7. Certifications

STRICT RULES:

- Use only facts explicitly supported by the resume.
- Do not invent skills, dates, employers, degrees or metrics.
- Do not convert an implied skill into a confirmed skill.
- Keep each fact concise and specific.
- Every item in skills, education, experience, projects,
  achievements and certifications MUST include an exact
  supporting quotation copied from the resume in its evidence field.
- Do not create evidence quotations.
- If a category has no supported information, return [].
- If the professional summary cannot be extracted reliably,
  return an empty string for both summary fields.
- Return JSON matching this exact structure.
- Do not include Markdown or explanations outside JSON.

JSON structure:

{{
  "professional_summary": "string",
  "summary_evidence": "exact source quotation",
  "skills": [
    {{"value": "string", "evidence": "exact source quotation"}}
  ],
  "education": [
    {{"value": "string", "evidence": "exact source quotation"}}
  ],
  "experience": [
    {{"value": "string", "evidence": "exact source quotation"}}
  ],
  "projects": [
    {{"value": "string", "evidence": "exact source quotation"}}
  ],
  "achievements": [
    {{"value": "string", "evidence": "exact source quotation"}}
  ],
  "certifications": [
    {{"value": "string", "evidence": "exact source quotation"}}
  ]
}}

RESUME TEXT:

{resume_text}
"""

        raw_response = self.client.chat_json(prompt)

        if not raw_response or not raw_response.strip():
            raise ValueError(
                "Ollama returned an empty resume-analysis response."
            )

        try:
            parsed = ResumeAnalysis.model_validate_json(
                raw_response
            )

        except Exception as exc:
            raise ValueError(
                "Qwen returned invalid resume-analysis JSON: "
                f"{exc}\nRaw response: {raw_response[:1500]}"
            ) from exc

        return verify_evidence(parsed, resume_text)
