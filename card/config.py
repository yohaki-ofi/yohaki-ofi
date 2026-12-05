"""Validate editable inputs before rendering or contacting GitHub."""

import re
from datetime import date
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .links import resolve_all


def validate(config: dict) -> dict:
    def require(condition, path, expectation):
        if not condition:
            raise ValueError(f"config.{path}: {expectation}")

    def text(value, path):
        require(isinstance(value, str) and bool(value.strip()), path, "expected non-empty text")

    def mapping(value, path, fields):
        require(isinstance(value, dict), path, "expected a mapping")
        for field in fields:
            require(field in value, f"{path}.{field}", "required field")

    def strings(value, path):
        require(isinstance(value, list), path, "expected a list")
        for index, item in enumerate(value):
            text(item, f"{path}[{index}]")

    def iso(value, path):
        try:
            return date.fromisoformat(str(value))
        except ValueError as error:
            raise ValueError(f"config.{path}: expected YYYY-MM-DD") from error

    mapping(config, "root", ("login", "timezone", "identity", "ticket", "postcard", "palette"))
    text(config["login"], "login")
    require(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", config["login"]), "login", "invalid GitHub login")
    strings(config.get("orgs", []), "orgs")
    text(config["timezone"], "timezone")
    try:
        ZoneInfo(config["timezone"])
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise ValueError("config.timezone: unknown IANA timezone") from error

    identity = config["identity"]
    mapping(identity, "identity", ("name", "seal", "role", "line", "opened"))
    for field in ("name", "seal", "role", "line"):
        text(identity[field], f"identity.{field}")
    identity["opened"] = iso(identity["opened"], "identity.opened")

    ticket = config["ticket"]
    mapping(ticket, "ticket", ("kind", "kind_jp", "from", "to", "seat", "carry_on"))
    for field in ("kind", "kind_jp", "seat"):
        text(ticket[field], f"ticket.{field}")
    strings(ticket["carry_on"], "ticket.carry_on")
    for field in ("from", "to"):
        mapping(ticket[field], f"ticket.{field}", ("en", "jp"))
        for language in ("en", "jp"):
            text(ticket[field][language], f"ticket.{field}.{language}")

    postcard = config["postcard"]
    mapping(postcard, "postcard", ("kind", "kind_jp", "written", "greeting", "greeting_jp", "lines", "ps", "sent_from", "to"))
    for field in ("kind", "kind_jp", "greeting", "greeting_jp", "sent_from"):
        text(postcard[field], f"postcard.{field}")
    postcard["written"] = iso(postcard["written"], "postcard.written")
    strings(postcard["to"], "postcard.to")
    for field, fields in (("lines", ("label", "text")), ("ps", ("text", "by"))):
        require(isinstance(postcard[field], list), f"postcard.{field}", "expected a list")
        for index, item in enumerate(postcard[field]):
            path = f"postcard.{field}[{index}]"
            mapping(item, path, fields)
            for name in fields:
                text(item[name], f"{path}.{name}")

    palette = config["palette"]
    mapping(palette, "palette", ("paper", "paper_line", "ink", "ink_mid", "ink_soft", "vermilion", "gold", "white"))
    for name, value in palette.items():
        require(isinstance(value, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", value), f"palette.{name}", "expected #RRGGBB")
    sections = config.get("sections", ["ticket", "links", "postcard", "log"])
    strings(sections, "sections")
    require(len(sections) == len(set(sections)) and set(sections) <= {"ticket", "links", "postcard", "log"}, "sections", "unknown or repeated section")
    works = config.get("works", {})
    mapping(works, "works", ())
    limit = works.get("max", 3)
    require(type(limit) is int and limit >= 0, "works.max", "expected a non-negative integer")
    for field in ("pin", "hide"):
        strings(works.get(field, []), f"works.{field}")
    links = config.get("links", [])
    require(isinstance(links, list), "links", "expected a list")
    for index, link in enumerate(links):
        mapping(link, f"links[{index}]", ("url",))
        for field in ("url", "label", "handle"):
            if field in link:
                text(link[field], f"links[{index}].{field}")
    resolve_all(links)
    return config
