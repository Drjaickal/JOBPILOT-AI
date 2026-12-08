
from jobpilot.services.github_service import GitHubService

USERNAME = "Drjaickal"

TARGET_REPOSITORIES = [
    "JOBPILOT-AI",
    "enterpriseiq-agentic-rag",
    "thoughtfilter-1.0",
    "thought-filter",
    "systemverse",
    "edgeflow-cdn",
    "Jackify",
    "RELOR_zoom_cone",
    "inkforge",
    "CLouDFS",
]

service = GitHubService()

try:
    repositories = service.list_repositories(
        USERNAME,
        limit=100,
    )

    selected = {
        repo["name"].casefold(): repo
        for repo in repositories
        if repo["name"].casefold()
        in {name.casefold() for name in TARGET_REPOSITORIES}
    }

    print(f"\nSelected repositories found: {len(selected)}")

    for name in TARGET_REPOSITORIES:
        repo = selected.get(name.casefold())

        if not repo:
            print(f"\n[NOT FOUND] {name}")
            continue

        full_name = repo["full_name"]

        print("\n" + "=" * 65)
        print(f"PROJECT: {full_name}")
        print("=" * 65)

        print("Description:", repo["description"])
        print("Primary language:", repo["primary_language"])
        print("Stars:", repo["stars"])
        print("Fork:", repo["is_fork"])
        print("Topics:", repo["topics"])
        print("URL:", repo["html_url"])

        try:
            languages = service.get_repository_languages(
                full_name
            )
            print("\nLanguages:", languages)
        except Exception as exc:
            print("\nLanguage extraction failed:", exc)

        try:
            readme = service.get_readme(full_name)

            print("\nREADME preview:")
            print(readme[:1800] if readme else "No README found")

        except Exception as exc:
            print("\nREADME extraction failed:", exc)

finally:
    service.close()
