
from __future__ import annotations

import json
import sys

from jobpilot.ai.ollama_client import OllamaClient

from jobpilot.services.github_service import (
    GitHubService,
    GitHubAPIError,
)

from jobpilot.services.github_source_inspector import (
    GitHubSourceInspector,
    GitHubInspectionError,
)

from jobpilot.services.github_project_analyzer import (
    GitHubProjectAnalyzer,
    GitHubProjectAnalysisError,
)


# ============================================================
# Configuration
# ============================================================

TARGET_REPOSITORY = "Drjaickal/enterpriseiq-agentic-rag"

GITHUB_USERNAME = "Drjaickal"

REPOSITORY_LIMIT = 100

MAX_INSPECTED_FILES = 12
MAX_FILE_BYTES = 20_000
MAX_TOTAL_BYTES = 100_000


# ============================================================
# Output Helpers
# ============================================================

def print_section(title: str):
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


def print_json(data):
    print(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
            default=str,
        )
    )


# ============================================================
# Main Pipeline
# ============================================================

def main():

    github = None
    inspector = None

    try:

        # ----------------------------------------------------
        # STEP 1: Check local Ollama
        # ----------------------------------------------------

        print_section("STEP 1: LOCAL OLLAMA CHECK")

        ollama = OllamaClient(
            model="qwen3:4b"
        )

        if not ollama.health_check():
            raise RuntimeError(
                "Ollama server is unavailable.\n"
                "Start Ollama and try again."
            )

        available_models = ollama.list_models()

        print("Ollama server: Available")
        print("Configured model:", ollama.model)

        if ollama.model not in available_models:
            raise RuntimeError(
                f"Model {ollama.model} is not installed.\n"
                f"Available models: {available_models}\n"
                "Install it using: ollama pull qwen3:4b"
            )

        print("Model check: Passed")

        # ----------------------------------------------------
        # STEP 2: Discover GitHub repository
        # ----------------------------------------------------

        print_section("STEP 2: GITHUB REPOSITORY DISCOVERY")

        github = GitHubService()

        repositories = github.list_repositories(
            username=GITHUB_USERNAME,
            limit=REPOSITORY_LIMIT,
        )

        repository = next(
            (
                item
                for item in repositories
                if item["full_name"].lower()
                == TARGET_REPOSITORY.lower()
            ),
            None,
        )

        if repository is None:
            raise RuntimeError(
                f"Repository not found: {TARGET_REPOSITORY}"
            )

        if repository.get("is_private"):
            raise RuntimeError(
                "This runner is configured for public repositories. "
                "Private repository support requires additional "
                "access verification."
            )

        print("Repository:", repository["full_name"])
        print("Description:", repository.get("description"))
        print("Primary language:", repository.get("primary_language"))
        print("Fork:", repository.get("is_fork"))
        print("Default branch:", repository.get("default_branch"))
        print("Stars:", repository.get("stars"))

        default_branch = repository.get("default_branch")

        if not default_branch:
            raise RuntimeError(
                "GitHub did not return a default branch."
            )

        # ----------------------------------------------------
        # STEP 3: Retrieve languages and README
        # ----------------------------------------------------

        print_section("STEP 3: REPOSITORY METADATA")

        try:
            repository["languages"] = (
                github.get_repository_languages(
                    TARGET_REPOSITORY
                )
            )
        except GitHubAPIError as exc:
            print("Language metadata warning:", exc)
            repository["languages"] = {}

        readme = github.get_readme(
            TARGET_REPOSITORY
        )

        # README is fetched separately from the inspector.
        # Apply the same secret-redaction logic before analysis.
        readme = GitHubSourceInspector.redact_secrets(
            readme
        )

        print("Languages:")
        print_json(repository["languages"])

        print("README available:", bool(readme))
        print("README characters:", len(readme))

        # ----------------------------------------------------
        # STEP 4: Inspect source code
        # ----------------------------------------------------

        print_section("STEP 4: SOURCE CODE INSPECTION")

        inspector = GitHubSourceInspector(
            max_files=MAX_INSPECTED_FILES,
            max_file_bytes=MAX_FILE_BYTES,
            max_total_bytes=MAX_TOTAL_BYTES,
        )

        inspection = inspector.inspect_repository(
            full_name=TARGET_REPOSITORY,
            default_branch=default_branch,
        )

        print("Repository:", inspection["repository"])
        print("Branch:", inspection["default_branch"])

        print(
            "Files discovered:",
            inspection["files_discovered"],
        )

        print(
            "Files selected:",
            inspection["files_selected"],
        )

        print(
            "Files downloaded:",
            inspection["files_downloaded"],
        )

        print(
            "Files skipped:",
            inspection["files_skipped"],
        )

        print(
            "Total downloaded bytes:",
            inspection["total_bytes_downloaded"],
        )

        if inspection.get("tree_warning"):
            print(
                "WARNING:",
                inspection["tree_warning"],
            )

        if not inspection["source_files"]:
            raise RuntimeError(
                "No source files were downloaded. "
                "Cannot continue with project analysis."
            )

        print_section("INSPECTED SOURCE FILES")

        for item in inspection["source_files"]:
            print(
                f"{item['path']} "
                f"({len(item['content'])} characters)"
            )

        # ----------------------------------------------------
        # STEP 5: Local AI project analysis
        # ----------------------------------------------------

        print_section("STEP 5: QWEN3 PROJECT ANALYSIS")

        print("Model:", ollama.model)
        print("Repository:", TARGET_REPOSITORY)
        print("Sending one analysis request to local Ollama...")
        print("This may take several minutes on your RTX 3050.")

        analyzer = GitHubProjectAnalyzer(
            ollama_client=ollama
        )

        result = analyzer.analyze_repository(
            repository=repository,
            inspection=inspection,
            readme=readme,
        )

        # ----------------------------------------------------
        # STEP 6: Display evidence verification
        # ----------------------------------------------------

        print_section("STEP 6: EVIDENCE VERIFICATION")

        print(
            "Total evidence:",
            result["evidence_total"],
        )

        print(
            "Verified evidence:",
            result["evidence_verified"],
        )

        print(
            "Unverified evidence:",
            result["evidence_unverified"],
        )

        print(
            "Ready for human review:",
            result["ready_for_human_review"],
        )

        print("\nWarnings:")

        if result["warnings"]:
            for warning in result["warnings"]:
                print("-", warning)
        else:
            print("No automated verification warnings.")

        print("\nVerification note:")
        print(result["verification_note"])

        # ----------------------------------------------------
        # STEP 7: Display structured analysis
        # ----------------------------------------------------

        print_section("STEP 7: GENERATED PROJECT ANALYSIS")

        analysis = result["analysis"]

        print_json(
            analysis.model_dump(mode="json")
        )

        # ----------------------------------------------------
        # STEP 8: Human review reminder
        # ----------------------------------------------------

        print_section("ANALYSIS COMPLETED")

        print("Repository:", TARGET_REPOSITORY)

        print(
            "Human review readiness:",
            result["ready_for_human_review"],
        )

        print()
        print("IMPORTANT:")
        print("- No database records were created.")
        print("- No project was automatically approved.")
        print("- No job applications were submitted.")
        print("- Evidence verification does not prove authorship.")
        print("- Review every generated claim before accepting it.")

        print()
        print("Live GitHub project analysis completed successfully.")

    except (
        GitHubAPIError,
        GitHubInspectionError,
        GitHubProjectAnalysisError,
        RuntimeError,
        ValueError,
        TimeoutError,
        ConnectionError,
    ) as exc:

        print_section("PIPELINE FAILED")
        print(f"{type(exc).__name__}: {exc}")
        sys.exit(1)

    except KeyboardInterrupt:

        print("\nAnalysis interrupted by user.")
        sys.exit(130)

    finally:

        if inspector is not None:
            inspector.close()

        if github is not None:
            github.close()


# ============================================================
# Entry Point
# ============================================================

if __name__ == "__main__":
    main()
