
from jobpilot.database import SessionLocal

from jobpilot.services.resume_service import get_original_resume
from jobpilot.services.resume_parser import extract_resume_data
from jobpilot.intelligence.resume_analyzer import ResumeAnalyzer


db = SessionLocal()

try:
    candidate_id = 1

    resume = get_original_resume(db, candidate_id)

    if resume is None:
        raise RuntimeError("Master resume not found.")

    extracted = extract_resume_data(resume.file_path)

    print("Starting local Qwen3:4B resume analysis...")
    print("Extracted characters:", extracted["character_count"])

    analyzer = ResumeAnalyzer()

    result = analyzer.analyze(extracted["text"])

    print("\nJOBPILOT AI Resume Analysis")
    print("--------------------------")

    print("\nProfessional Summary:")
    print(result["professional_summary"])

    for category in [
        "skills",
        "education",
        "experience",
        "projects",
        "achievements",
    ]:
        facts = result[category]

        verified = sum(
            1 for fact in facts if fact["verified"]
        )

        print(
            f"\n{category.title()}: "
            f"{len(facts)} extracted, {verified} verified"
        )

        for fact in facts[:3]:
            print(
                f" - {fact['value']} "
                f"[Verified: {fact['verified']}]"
            )

    print("\nEvidence Verification:")
    print(result["verification"])

    print(
        "Summary evidence verified:",
        result["summary_verified"],
    )

    print("\nResume AI analysis test: PASSED")

finally:
    db.close()
