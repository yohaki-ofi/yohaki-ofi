import io
import json
import unittest
from datetime import date
from unittest.mock import patch

from card import data

TODAY = date(2026, 11, 18)
OPENED = date(2026, 11, 5)
LOGIN = "yohaki-ofi"


def repository(name, stars, pushed_at):
    return {
        "name": name,
        "owner": {"login": LOGIN},
        "url": f"https://github.example/{LOGIN}/{name}",
        "description": None,
        "stargazerCount": stars,
        "pushedAt": pushed_at,
        "primaryLanguage": None,
        "languages": {"edges": []},
        "isFork": False,
        "isArchived": False,
    }


class Fetch(unittest.TestCase):
    def test_second_repository_page_is_not_lost(self):
        initial = {"data": {"user": {
            "followers": {"totalCount": 0},
            "calendar": {"contributionCalendar": {"weeks": []}},
            "thisYear": {"contributionCalendar": {"totalContributions": 0}},
            "repositories": {"nodes": [repository("first", 0, None)],
                             "pageInfo": {"hasNextPage": True, "endCursor": "page-one"}},
        }}}
        following = {"data": {"user": {"repositories": {
            "nodes": [repository("second", 5, None)],
            "pageInfo": {"hasNextPage": False, "endCursor": "page-two"},
        }}}}
        requests = []

        def respond(request, **kwargs):
            body = json.loads(request.data)
            requests.append(body)
            if len(requests) == 2:
                self.assertEqual(body["variables"]["cursor"], "page-one")
                self.assertEqual(body["variables"]["login"], LOGIN)
            return io.BytesIO(json.dumps(initial if len(requests) == 1 else following).encode())

        with patch.dict("os.environ", {"GH_TOKEN": "test-token"}, clear=True), patch.object(
            data.urllib.request, "urlopen", side_effect=respond
        ):
            result = data.fetch(LOGIN, [], TODAY)
        self.assertEqual([repo["name"] for repo in result["repos"]], ["second", "first"])

    def test_query_escapes_organization_names(self):
        self.assertNotIn('organization(login: "bad"name")', data.query(['bad"name']))

    def test_incomplete_language_totals_are_not_published(self):
        repo = repository("many-languages", 0, None)
        repo["languages"]["pageInfo"] = {"hasNextPage": True}
        with self.assertRaisesRegex(ValueError, "languages"):
            self.fetch(repo)

    def fetch(self, *repos):
        payload = {
            "data": {
                "user": {
                    "followers": {"totalCount": 0},
                    "calendar": {"contributionCalendar": {"weeks": []}},
                    "thisYear": {"contributionCalendar": {"totalContributions": 0}},
                    "repositories": {"nodes": list(repos)},
                }
            }
        }
        response = io.BytesIO(json.dumps(payload).encode("utf-8"))
        with (
            patch.dict("os.environ", {"GITHUB_TOKEN": "test-token"}, clear=True),
            patch.object(
                data.urllib.request, "urlopen", return_value=response
            ) as urlopen,
        ):
            stats = data.fetch(LOGIN, [], TODAY)
        urlopen.assert_called_once()
        return stats, urlopen.call_args

    def test_nullable_push_is_exported_as_blank(self):
        stats, _ = self.fetch(repository("empty", 0, None))
        self.assertEqual(stats["repos"][0]["pushed"], "")

    def test_sort_keeps_stars_first_and_unknown_dates_last_for_ties(self):
        stats, _ = self.fetch(
            repository("unknown", 3, None),
            repository("newest", 3, "2026-11-18T14:00:00Z"),
            repository("popular", 4, "2026-11-11T09:00:00Z"),
            repository("older", 3, "2026-11-18T09:00:00Z"),
        )
        self.assertEqual(
            [repo["name"] for repo in stats["repos"]],
            ["popular", "newest", "older", "unknown"],
        )
        self.assertEqual(stats["repos"][1]["pushed"], "2026-11-18")

    def test_github_request_posts_a_json_body(self):
        _, call = self.fetch()
        request = call.args[0]
        self.assertEqual(request.full_url, "https://api.github.com/graphql")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(
            dict(request.header_items())["Authorization"], "bearer test-token"
        )
        self.assertEqual(
            dict(request.header_items()).get("Content-type"), "application/json"
        )
        body = json.loads(request.data)
        self.assertIn("pushedAt", body["query"])
        self.assertEqual(
            body["variables"],
            {
                "login": LOGIN,
                "year": "2026-01-01T00:00:00Z",
                "now": "2026-11-18T23:59:59.999999Z",
            },
        )
        self.assertEqual(call.kwargs, {"timeout": 30})


class SnapshotNumbers(unittest.TestCase):
    def test_longest_run_stops_at_the_render_date(self):
        stats = {
            "days": {
                "2026-11-10": 1,
                "2026-11-11": 1,
                "2026-11-18": 1,
                "2026-11-19": 1,
                "2026-11-20": 1,
                "2026-11-21": 1,
            }
        }
        numbers = data.numbers(stats, LOGIN, OPENED, TODAY)
        self.assertEqual(numbers.longest, 2)
        self.assertEqual(numbers.streak, 1)
        self.assertEqual(
            numbers.active,
            {
                date(2026, 11, 10),
                date(2026, 11, 11),
                TODAY,
            },
        )
