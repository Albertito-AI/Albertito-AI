import json
from pathlib import Path
import runpy
from unittest import TestCase, mock

api = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/check_public_links.py"))


class TestRoutes(TestCase):
    def test_catalogue(self):
        items = [{"item": {"@id": str(n)}} for n in range(171)]

        def test():
            api["catalogue"](json.dumps({"mainEntity": {"numberOfItems": 171, "itemListElement": items}}))
        test()
        items[-1] = items[0]
        with self.assertRaises(ValueError):
            test()
        items.pop()
        with self.assertRaises(ValueError):
            test()

    def test_sitemap(self):
        paths = ["/", "/writings/preprints/pze6u/preprint.pdf", "/ibol/metadata/library.csv",
                 "/math-arcade/", "/music/song-catalogue/world/"] + ["/p/" + str(n) for n in range(458)]

        def manifest(rows):
            return ("<urlset>" + "".join("<url><loc>" + api["ROOT"] + s + "</loc></url>"
                                         for s in rows) + "</urlset>")
        good = manifest(paths)
        self.assertEqual(len(api["sitemap"](good)), len(paths))
        for bad in (manifest(paths[:-1]), manifest(paths + ["/"]), good.replace("/library.csv", "/bad"),
                    good.replace("alberttansinhon.com", "invalid.example", 1)):
            with self.assertRaises(ValueError):
                api["sitemap"](bad)

    def test_only_allowed_destinations(self):
        get = api["request"]
        with mock.patch.dict(get.__globals__, {"HTTPSConnection": mock.Mock(side_effect=AssertionError)}):
            for url in ("http://alberttansinhon.com/", "https://invalid.example/", api["ROOT"] + "//bad",
                        api["ROOT"] + "/?query=x", api["ROOT"] + "/%2fother"):
                with self.assertRaises(ValueError):
                    get(url)

    def test_head_fallback_and_redirect(self):
        conn = mock.Mock()
        get = api["request"]
        with mock.patch.dict(get.__globals__, {"HTTPSConnection": lambda *a, **k: conn}):
            body = mock.Mock(status=200)
            body.read.return_value = b"ok"
            conn.getresponse.side_effect = [mock.Mock(status=405), body]
            self.assertEqual(get(api["ROOT"]), b"ok")
            redirect = mock.Mock(status=301)
            redirect.getheader.return_value = "https://example.org/"
            conn.getresponse.side_effect = [redirect]
            with self.assertRaises(ValueError):
                get(api["ROOT"])
            self.assertEqual(conn.close.call_count, 3)
