"""Links as config.yml lists them, filled in from the URL alone.

A new place is one line in config.yml, `- url: https://t.me/someone`. The
label, the handle printed on the tag and the mark come from the address;
label, handle and icon in the config override any of them.
"""

import re
from urllib.parse import urlparse

from .icons import MARKS

# host -> (label, mark, how the handle is written; {0} is the first path part)
SITES = {
    "github.com": ("GitHub", "github", "github.com/{0}"),
    "gitlab.com": ("GitLab", "gitlab", "gitlab.com/{0}"),
    "codeberg.org": ("Codeberg", "codeberg", "codeberg.org/{0}"),
    "ko-fi.com": ("Ko-fi", "cup", "ko-fi.com/{0}"),
    "reddit.com": ("Reddit", "reddit", "u/{0}"),
    "t.me": ("Telegram", "telegram", "@{0}"),
    "telegram.me": ("Telegram", "telegram", "@{0}"),
    "x.com": ("X", "x", "@{0}"),
    "twitter.com": ("X", "x", "@{0}"),
    "bsky.app": ("Bluesky", "bluesky", "@{0}"),
    "youtube.com": ("YouTube", "youtube", "{0}"),
    "twitch.tv": ("Twitch", "twitch", "twitch.tv/{0}"),
    "instagram.com": ("Instagram", "instagram", "@{0}"),
    "tiktok.com": ("TikTok", "tiktok", "{0}"),
    "discord.gg": ("Discord", "discord", "discord.gg/{0}"),
    "discord.com": ("Discord", "discord", "discord.gg/{0}"),
    "facebook.com": ("Facebook", "facebook", "{0}"),
    "vk.com": ("VK", "vk", "vk.com/{0}"),
    "linkedin.com": ("LinkedIn", "linkedin", "{0}"),
    "medium.com": ("Medium", "medium", "{0}"),
    "dev.to": ("DEV", "devto", "dev.to/{0}"),
    "patreon.com": ("Patreon", "patreon", "patreon.com/{0}"),
    "polar.sh": ("Polar", "polar", "polar.sh/{0}"),
    "boosty.to": ("Boosty", None, "boosty.to/{0}"),
    "gumroad.com": ("Gumroad", None, "gumroad.com/{0}"),
    "booth.pm": ("BOOTH", None, "booth.pm/{0}"),
    "paypal.me": ("PayPal", "paypal", "paypal.me/{0}"),
    "behance.net": ("Behance", "behance", "behance.net/{0}"),
    "dribbble.com": ("Dribbble", "dribbble", "dribbble.com/{0}"),
    "figma.com": ("Figma", "figma", "figma.com/{0}"),
    "artstation.com": ("ArtStation", "artstation", "artstation.com/{0}"),
    "deviantart.com": ("DeviantArt", "deviantart", "{0}"),
    "pixiv.net": ("pixiv", None, "pixiv.net/users/{0}"),
    "pinterest.com": ("Pinterest", "pinterest", "{0}"),
    "codepen.io": ("CodePen", "codepen", "codepen.io/{0}"),
    "npmjs.com": ("npm", "npm", "npmjs.com/{0}"),
    "crates.io": ("crates.io", None, "crates.io/{0}"),
    "pypi.org": ("PyPI", None, "pypi.org/user/{0}"),
    "substack.com": ("Substack", None, "{0}.substack.com"),
    "threads.net": ("Threads", None, "@{0}"),
    "itch.io": ("itch.io", "itch", "{0}"),
    "steamcommunity.com": ("Steam", "steam", "{0}"),
    "open.spotify.com": ("Spotify", "spotify", "Spotify"),
    "soundcloud.com": ("SoundCloud", "soundcloud", "soundcloud.com/{0}"),
    "bandcamp.com": ("Bandcamp", "bandcamp", "{0}"),
}
SKIP = {"user", "u", "users", "in", "c", "channel", "profile", "invite", "@", "en"}
DRAWN = {"atelier", "cup", "star", "x", "bluesky", "tiktok", "polar"}  # drawn in tags.py rather than copied


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "link"


def resolve(link: dict) -> dict:
    """label, handle, icon and a file slug for one config entry."""
    url = link["url"]
    parts = urlparse(url)
    if any(ord(char) < 32 or char.isspace() for char in url):
        raise ValueError("link URL must not contain whitespace or control characters")
    if parts.scheme == "mailto":
        if "@" not in parts.path or not parts.path.split("@", 1)[0]:
            raise ValueError("mailto link requires an email address")
    elif parts.scheme not in {"https", "http"} or not parts.hostname or parts.username or parts.password:
        raise ValueError("link URL must be an absolute HTTP(S) URL without credentials, or mailto")
    if url.startswith("mailto:"):
        label, icon, handle = "Email", "mail", url[len("mailto:"):]
    else:
        host = parts.netloc.lower().removeprefix("www.").removeprefix("m.")
        path = [p for p in parts.path.split("/") if p]
        first = next((p for p in path if p.lower() not in SKIP), "")
        site = SITES.get(host) or next((v for k, v in SITES.items() if host.endswith("." + k)), None)
        if site:
            label, icon, pattern = site
            handle = pattern.format(first) if first or "{0}" not in pattern else host
            if host.endswith((".itch.io", ".bandcamp.com", ".booth.pm", ".gumroad.com", ".substack.com")):
                handle = host
        else:
            label, icon = host, "web"
            handle = (host + parts.path).rstrip("/")
    label = link.get("label", label)
    icon = link.get("icon", icon)
    if icon and icon not in MARKS and icon not in DRAWN:
        raise ValueError(f"{label}: no mark called {icon!r}; use one of "
                         f"{', '.join(sorted(set(MARKS) | DRAWN))}, or leave it out")
    return {
        "url": url,
        "label": label,
        "handle": link.get("handle", handle),
        "icon": icon,              # None: the label's first letter is drawn instead
        "slug": slug(link.get("label", label)),
    }


def resolve_all(links: list[dict]) -> list[dict]:
    out, used = [], set()
    for link in links:
        resolved = resolve(link)
        base = resolved["slug"]
        suffix = 1
        while resolved["slug"] in used:
            suffix += 1
            resolved["slug"] = f"{base}-{suffix}"
        used.add(resolved["slug"])
        out.append(resolved)
    return out
