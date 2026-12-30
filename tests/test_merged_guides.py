import unittest

from fastapi.testclient import TestClient

from app.main import app


class MergedGuideRedirectTests(unittest.TestCase):
    def test_merged_guides_redirect_and_leave_the_sitemap(self):
        client = TestClient(app)
        sitemap = client.get("/sitemap.xml").text
        for old, new in [
            ("/guide/part-time-work-rules", "/guide/part-time"),
            ("/guide/top-10-english-taught-korean-universities-comparison-2026",
             "/guide/top-10-english-taught-universities"),
            ("/guide/weather-korea", "/guide/packing-korea"),
            ("/guide/weather-korea?lang=ja", "/guide/packing-korea?lang=ja"),
        ]:
            with self.subTest(old=old):
                response = client.get(old, follow_redirects=False)
                self.assertEqual(response.status_code, 301)
                self.assertEqual(response.headers["location"], new)
                self.assertEqual(client.get(new, follow_redirects=False).status_code, 200)
                self.assertNotIn(old.split("?")[0] + "<", sitemap)


if __name__ == "__main__":
    unittest.main()
