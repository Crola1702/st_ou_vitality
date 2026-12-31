"""Events feed download (automations/vtools_feed_export.py): pages vTools fails on.

Run from the repo root: python3 -m unittest discover tests
"""
import contextlib
import io
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "automations"))

import vtools_feed_export as feed  # noqa: E402


def server(broken: set[int], total: int = 1200):
    """Events 1..total; a page holding a broken one answers HTTP 500."""
    def urlopen(url, timeout=None):
        q = parse_qs(urlparse(url).query)
        size, page = int(q["limit"][0]), int(q["page"][0])
        ids = [i for i in range((page - 1) * size + 1, page * size + 1) if i <= total]
        if broken & set(ids):
            raise urllib.error.HTTPError(url, 500, "Internal Server Error", {}, io.BytesIO())
        return io.BytesIO(("id\n" + "".join(f"{i}\n" for i in ids)).encode())
    return urlopen


class BrokenEventTest(unittest.TestCase):
    def fetch(self, broken, page):
        skipped = []
        with mock.patch("urllib.request.urlopen", server(broken)), contextlib.redirect_stderr(io.StringIO()):
            return [int(r["id"]) for r in feed.fetch_page("s", page, [], skipped=skipped)], skipped

    def test_only_the_broken_event_is_lost(self):
        ids, skipped = self.fetch({737}, 2)
        self.assertEqual(ids, [i for i in range(501, 1001) if i != 737])
        self.assertEqual(skipped, [737])

    def test_an_outage_still_fails(self):
        with self.assertRaises(urllib.error.HTTPError):
            self.fetch(set(range(1, 1201)), 1)


if __name__ == "__main__":
    unittest.main()
