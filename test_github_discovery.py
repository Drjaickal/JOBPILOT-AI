
from jobpilot.services.github_service import GitHubService

USERNAME = "Drjaickal"

service = GitHubService()

try:
    print(f"\nDiscovering repositories for {USERNAME}...\n")

    repositories = service.list_repositories(
        username=USERNAME,
        limit=100,
    )

    print(f"Total repositories discovered: {len(repositories)}\n")

    for index, repo in enumerate(repositories, start=1):
        print(f"{index}. {repo['full_name']}")
        print(f"   Description: {repo['description']}")
        print(f"   Language: {repo['primary_language']}")
        print(f"   Stars: {repo['stars']}")
        print(f"   URL: {repo['html_url']}")
        print()

except Exception as exc:
    print(f"GitHub discovery failed: {exc}")

finally:
    service.close()
