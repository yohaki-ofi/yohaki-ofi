"""Live numbers for the card, from the GitHub GraphQL API.

fetch() needs a token: GITHUB_TOKEN in Actions or GH_TOKEN locally.
Everything else works offline from stats.json.
"""

import json
import os
import tempfile
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .works import is_profile

REPOS = """
pageInfo { hasNextPage endCursor }
nodes {
  name description url stargazerCount pushedAt isFork isArchived
  owner { login }
  primaryLanguage { name }
  languages(first: 100) { pageInfo { hasNextPage } edges { size node { name } } }
}"""


def query(orgs: list[str]) -> str:
    org_parts = "".join(
        f'o{i}: organization(login: {json.dumps(org)}) {{ repositories(first: 100, privacy: PUBLIC) {{{REPOS}}} }}\n'
        for i, org in enumerate(orgs)
    )
    return f"""
query($login: String!, $year: DateTime!, $now: DateTime!) {{
  user(login: $login) {{
    followers {{ totalCount }}
    calendar: contributionsCollection {{
      contributionCalendar {{ weeks {{ contributionDays {{ date contributionCount }} }} }}
    }}
    thisYear: contributionsCollection(from: $year, to: $now) {{
      contributionCalendar {{ totalContributions }}
    }}
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {{{REPOS}}}
  }}
  {org_parts}
}}"""


def graphql(body: dict, token: str) -> dict:
    request = urllib.request.Request(
        "https://api.github.com/graphql", data=json.dumps(body).encode(),
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "yohaki-profile",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(f"GitHub API: {payload['errors'][0]['message']}")
    if not payload.get("data"):
        raise ValueError("GitHub API returned no data")
    return payload["data"]


def repository_pages(connection: dict, login: str, kind: str, token: str) -> list[dict]:
    repos = list(connection["nodes"])
    cursors = set()
    while connection.get("pageInfo", {}).get("hasNextPage"):
        cursor = connection["pageInfo"].get("endCursor")
        if not cursor or cursor in cursors:
            raise ValueError("GitHub API returned a missing or repeated repository cursor")
        cursors.add(cursor)
        affiliation = ", ownerAffiliations: OWNER" if kind == "user" else ""
        page_query = f"""query($login: String!, $cursor: String!) {{
          {kind}(login: $login) {{ repositories(first: 100, after: $cursor,
            privacy: PUBLIC{affiliation}) {{ {REPOS} }} }}
        }}"""
        owner = graphql({"query": page_query, "variables": {"login": login, "cursor": cursor}}, token).get(kind)
        if owner is None:
            raise ValueError(f"GitHub owner not available: {login}")
        connection = owner["repositories"]
        repos.extend(connection["nodes"])
    return repos


def fetch(login: str, orgs: list[str], today: date) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN or GH_TOKEN to fetch live numbers")
    now = datetime.combine(today, datetime.max.time())
    body = {
        "query": query(orgs),
        "variables": {"login": login, "year": f"{today.year}-01-01T00:00:00Z",
                      "now": now.isoformat() + "Z"},
    }
    d = graphql(body, token)
    user = d["user"]
    if user is None:
        raise ValueError(f"GitHub user not available: {login}")

    repos = repository_pages(user["repositories"], login, "user", token)
    for index, org in enumerate(orgs):
        owner = d.get(f"o{index}")
        if owner is None:
            raise ValueError(f"GitHub organization not available: {org}")
        repos += repository_pages(owner["repositories"], org, "organization", token)
    repos = list({(repo["owner"]["login"].lower(), repo["name"].lower()): repo
                  for repo in repos if not repo["isFork"]}.values())

    languages: dict[str, int] = {}
    for repo in repos:
        if repo["languages"].get("pageInfo", {}).get("hasNextPage"):
            raise ValueError(f"Incomplete languages for {repo['owner']['login']}/{repo['name']}")
        for edge in repo["languages"]["edges"]:
            languages[edge["node"]["name"]] = languages.get(edge["node"]["name"], 0) + edge["size"]

    days = {
        day["date"]: day["contributionCount"]
        for week in user["calendar"]["contributionCalendar"]["weeks"]
        for day in week["contributionDays"]
    }
    return {
        "fetched": today.isoformat(),
        "year": today.year,
        "year_total": user["thisYear"]["contributionCalendar"]["totalContributions"],
        "followers": user["followers"]["totalCount"],
        "repos": [
            {
                "name": r["name"], "owner": r["owner"]["login"], "url": r["url"],
                "description": r["description"] or "",
                "stars": r["stargazerCount"], "pushed": (r["pushedAt"] or "")[:10],
                "language": (r["primaryLanguage"] or {}).get("name", ""),
                "archived": r["isArchived"],
            }
            for r in sorted(repos, key=lambda r: (r["stargazerCount"], r["pushedAt"] or ""), reverse=True)
        ],
        "languages": dict(sorted(languages.items(), key=lambda kv: -kv[1])),
        "days": dict(sorted(days.items())),
    }


@dataclass
class Numbers:
    today: date
    day: int                 # the atelier's day count
    year: int
    year_total: int
    repos: int
    stars: int
    followers: int
    streak: int              # consecutive days with work, ending today or yesterday
    longest: int
    spark: list = field(default_factory=list)       # last 30 days: (date, count)
    status: tuple = ("away", 0)                      # label, level 0..2
    languages: list = field(default_factory=list)   # (name, share 0..1)
    works: list = field(default_factory=list)       # repositories other than the profile
    opened: date | None = None                       # the atelier's first day
    active: frozenset = frozenset()                  # days with work, up to today


def today_in(zone: str) -> date:
    return datetime.now(ZoneInfo(zone)).date()


def numbers(stats: dict, login: str, opened: date, today: date, span: int = 30) -> Numbers:
    days = stats.get("days", {})

    def count(d: date) -> int:
        return int(days.get(d.isoformat(), 0))

    spark = [(today - timedelta(days=back), 0) for back in range(span - 1, -1, -1)]
    spark = [(d, count(d)) for d, _ in spark]

    streak, cursor = 0, today
    if not count(cursor):
        cursor -= timedelta(days=1)  # an empty today does not break the run yet
    while count(cursor):
        streak += 1
        cursor -= timedelta(days=1)

    contribution_days = (date.fromisoformat(k) for k, v in days.items() if v)
    active = sorted(d for d in contribution_days if d <= today)
    longest = run = 0
    previous = None
    for d in active:
        run = run + 1 if previous and (d - previous).days == 1 else 1
        longest = max(longest, run)
        previous = d
    longest = max(longest, streak)

    quiet = (today - active[-1]).days if active else 999
    status = ("at the bench", 2) if quiet <= 3 else ("nearby", 1) if quiet <= 21 else ("away", 0)

    total = sum(stats.get("languages", {}).values())
    languages = [(name, size / total) for name, size in stats.get("languages", {}).items()] if total else []
    repos = [r for r in stats.get("repos", []) if not is_profile(r, login) and not r.get("archived")]

    same_year = stats.get("year") == today.year
    return Numbers(
        today=today,
        day=max(1, (today - opened).days + 1),
        year=today.year,
        year_total=int(stats.get("year_total", 0)) if same_year else 0,
        repos=len(stats.get("repos", [])),
        stars=sum(r["stars"] for r in stats.get("repos", [])),
        followers=int(stats.get("followers", 0)),
        streak=streak,
        longest=longest,
        spark=spark,
        status=status,
        languages=languages,
        works=repos,
        opened=opened,
        active=frozenset(active),
    )


def validate_snapshot(stats: object) -> dict:
    if not isinstance(stats, dict):
        raise TypeError("stats snapshot must be a JSON object")
    if "fetched" in stats and stats["fetched"] is not None:
        fetched = stats["fetched"]
        if not isinstance(fetched, str):
            raise ValueError(f"stats.fetched must be an ISO date string, got {fetched!r}")
        try:
            date.fromisoformat(fetched)
        except ValueError as exc:
            raise ValueError(f"stats.fetched must be an ISO date (YYYY-MM-DD), got {fetched!r}") from exc
    for field_name in ("year_total", "followers"):
        if field_name in stats and stats[field_name] is not None:
            value = stats[field_name]
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"stats.{field_name} must be a non-negative integer, got {value!r}")
    if "year" in stats and stats["year"] is not None:
        year = stats["year"]
        if isinstance(year, bool) or not isinstance(year, int):
            raise ValueError(f"stats.year must be an integer, got {year!r}")
    if "days" in stats and stats["days"] is not None:
        days = stats["days"]
        if not isinstance(days, dict):
            raise ValueError("stats.days must be a mapping of ISO dates to counts")
        for day, count in days.items():
            if not isinstance(day, str):
                raise TypeError(f"stats.days key must be an ISO date string, got {day!r}")
            try:
                date.fromisoformat(day)
            except ValueError as exc:
                raise ValueError(f"stats.days key must be an ISO date (YYYY-MM-DD), got {day!r}") from exc
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise ValueError(f"stats.days[{day!r}] must be a non-negative integer, got {count!r}")
    if "languages" in stats and stats["languages"] is not None:
        languages = stats["languages"]
        if not isinstance(languages, dict):
            raise ValueError("stats.languages must be a mapping of language names to byte counts")
        for name, size in languages.items():
            if not isinstance(name, str) or isinstance(size, bool) or not isinstance(size, int) or size < 0:
                raise ValueError(f"stats.languages[{name!r}] must be a non-negative integer, got {size!r}")
    if "repos" in stats and stats["repos"] is not None:
        repos = stats["repos"]
        if not isinstance(repos, list) or not all(isinstance(repo, dict) for repo in repos):
            raise ValueError("stats.repos must be a list of repository objects")
    return stats


def load(path: Path) -> dict:
    return validate_snapshot(json.loads(path.read_text(encoding="utf-8")))


def save(path: Path, stats: dict):
    content = json.dumps(stats, indent=1, ensure_ascii=False) + "\n"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
