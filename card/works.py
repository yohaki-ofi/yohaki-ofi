"""Works: which public repositories the logbook lists, and how long ago they moved.

They appear on their own once there are public repositories (the profile's
own is never one) and leave when a repository does. GitHub's pinned
repositories, right under the README, are where they are clicked.
"""

from datetime import date


def since(day: str, today: date) -> str:
    if not day:
        return ""
    days = (today - date.fromisoformat(day)).days
    if days <= 0:
        return "updated today"
    if days == 1:
        return "updated yesterday"
    if days < 14:
        return f"updated {days} days ago"
    if days < 60:
        return f"updated {days // 7} weeks ago"
    if days < 365:
        return f"updated {days // 30} months ago"
    return f"updated {days // 365} {'year' if days < 730 else 'years'} ago"


def is_profile(repo: dict, login: str) -> bool:
    return repo["name"].lower() == login.lower() and repo.get("owner", login).lower() == login.lower()


def pick(repos: list[dict], login: str, settings: dict) -> list[dict]:
    """Which repositories become works, in order: pinned first, then by stars, then by the latest push."""
    hide = {name.lower() for name in settings.get("hide", [])}
    pin = [name.lower() for name in settings.get("pin", [])]

    def names(repo):
        return {repo["name"].lower(), f"{repo.get('owner', login)}/{repo['name']}".lower()}

    shown = [repo for repo in repos if not names(repo) & hide and not is_profile(repo, login) and not repo.get("archived")]

    def order(r):
        rank = next((index for index, name in enumerate(pin) if name in names(r)), len(pin))
        pushed = date.fromisoformat(r["pushed"]).toordinal() if r.get("pushed") else 0
        return (rank, -r.get("stars", 0), -pushed, sorted(names(r)))

    shown.sort(key=order)
    return shown[: settings.get("max", 3)]
