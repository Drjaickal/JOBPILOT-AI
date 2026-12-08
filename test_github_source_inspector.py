
from jobpilot.services.github_source_inspector import (
    GitHubSourceInspector,
)


def main():
    inspector = GitHubSourceInspector(
        max_files=12,
        max_file_bytes=20_000,
        max_total_bytes=100_000,
    )

    try:
        result = inspector.inspect_repository(
            "Drjaickal/enterpriseiq-agentic-rag",
            "main",
        )

        print("\nSOURCE INSPECTION RESULT")
        print("=" * 60)
        print("Repository:", result["repository"])
        print("Files discovered:", result["files_discovered"])
        print("Files selected:", result["files_selected"])
        print("Files downloaded:", result["files_downloaded"])
        print("Total bytes:", result["total_bytes_downloaded"])

        if result["tree_warning"]:
            print("Warning:", result["tree_warning"])

        print("\nINSPECTED FILES")
        print("=" * 60)

        for file in result["source_files"]:
            print(f"\nFILE: {file['path']}")
            print("-" * 60)
            print(file["content"][:500])

        print("\nSource inspection completed.")

    finally:
        inspector.close()


if __name__ == "__main__":
    main()
