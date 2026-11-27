import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlparse

import server


class SearXNGSearchTests(unittest.TestCase):
    def setUp(self):
        self.endpoint_patcher = patch.object(
            server,
            "SEARXNG_URL",
            "http://127.0.0.1:8080/search",
        )
        self.endpoint_patcher.start()
        self.urlopen_patcher = patch("server.urlopen")
        self.mock_urlopen = self.urlopen_patcher.start()

    def tearDown(self):
        self.urlopen_patcher.stop()
        self.endpoint_patcher.stop()

    def test_search_builds_get_request_and_parses_web_results(self):
        payload = {
            "results": [{
                "title": "Result title",
                "url": "https://example.com/page",
                "content": "Useful result snippet",
            }]
        }
        self.mock_urlopen.return_value = io.BytesIO(
            json.dumps(payload).encode("utf-8")
        )

        message, results = server.run_search("a query & more")

        self.assertEqual(message, "")
        self.assertEqual(results, [{
            "title": "Result title",
            "url": "https://example.com/page",
            "snippet": "Useful result snippet",
            "image_url": "",
            "published": "",
        }])
        request = self.mock_urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.get_header("Accept"), "application/json")
        self.assertEqual(
            parse_qs(urlparse(request.full_url).query),
            {
                "q": ["a query & more"],
                "categories": ["general"],
                "format": ["json"],
            },
        )

    def test_search_discards_unsafe_links_and_caps_result_count(self):
        results = [{
            "title": "Safe result",
            "url": f"https://example.com/{index}",
            "content": "",
        } for index in range(22)]
        results.append({
            "title": "Unsafe result",
            "url": "javascript:alert(1)",
            "content": "",
        })
        self.mock_urlopen.return_value = io.BytesIO(
            json.dumps({"results": results}).encode("utf-8")
        )

        message, parsed_results = server.run_search("query")

        self.assertEqual(message, "")
        self.assertEqual(len(parsed_results), 20)
        self.assertTrue(all(
            result["url"].startswith("https://")
            for result in parsed_results
        ))

    def test_search_requests_category_and_extracts_image_and_news_metadata(self):
        image_payload = {
            "results": [{
                "title": "Image result",
                "url": "https://example.com/image-page",
                "content": "Image description",
                "thumbnail_src": "https://images.example.com/preview.jpg",
                "img_src": "https://images.example.com/full.jpg",
            }]
        }
        self.mock_urlopen.return_value = io.BytesIO(
            json.dumps(image_payload).encode("utf-8")
        )

        message, images = server.run_search("mountains", "images")

        self.assertEqual(message, "")
        self.assertEqual(
            images[0]["image_url"],
            "https://images.example.com/preview.jpg",
        )
        request = self.mock_urlopen.call_args.args[0]
        self.assertEqual(
            parse_qs(urlparse(request.full_url).query)["categories"],
            ["images"],
        )

        news_payload = {
            "results": [{
                "title": "News result",
                "url": "https://example.com/news",
                "content": "News summary",
                "publishedDate": "2026-11-27",
            }]
        }
        self.mock_urlopen.return_value = io.BytesIO(
            json.dumps(news_payload).encode("utf-8")
        )
        message, news = server.run_search("technology", "news")
        self.assertEqual(message, "")
        self.assertEqual(news[0]["published"], "2026-11-27")

    def test_search_rejects_unsupported_category(self):
        message, results = server.run_search("query", "unknown")

        self.assertIn("supported search category", message)
        self.assertEqual(results, [])
        self.mock_urlopen.assert_not_called()

    def test_search_reports_json_disabled_configuration(self):
        self.mock_urlopen.side_effect = HTTPError(
            "http://127.0.0.1:8080/search",
            403,
            "Forbidden",
            {},
            io.BytesIO(b""),
        )

        message, results = server.run_search("query")

        self.assertIn("Add 'json' under search.formats", message)
        self.assertEqual(results, [])

    def test_search_reports_rate_limits(self):
        self.mock_urlopen.side_effect = HTTPError(
            "http://127.0.0.1:8080/search",
            429,
            "Too Many Requests",
            {},
            io.BytesIO(b""),
        )

        message, results = server.run_search("query")

        self.assertIn("rate-limited", message)
        self.assertEqual(results, [])

    def test_search_reports_unavailable_instance(self):
        self.mock_urlopen.side_effect = URLError("connection refused")

        message, results = server.run_search("query")

        self.assertIn("127.0.0.1:8080", message)
        self.assertIn("Start the local SearXNG service", message)
        self.assertEqual(results, [])

    def test_search_rejects_malformed_endpoint_configuration(self):
        with patch.object(server, "SEARXNG_URL", "http://["):
            message, results = server.run_search("query")

        self.assertIn("valid HTTP or HTTPS", message)
        self.assertEqual(results, [])
        self.mock_urlopen.assert_not_called()

    def test_search_reports_invalid_response_and_no_results(self):
        self.mock_urlopen.return_value = io.BytesIO(b"{")
        message, results = server.run_search("query")
        self.assertIn("invalid JSON", message)
        self.assertEqual(results, [])

        self.mock_urlopen.return_value = io.BytesIO(
            json.dumps({"results": []}).encode("utf-8")
        )
        message, results = server.run_search("query")
        self.assertIn("No web results found", message)
        self.assertEqual(results, [])

    def test_env_file_reads_only_searxng_setting(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            env_path = Path(temporary_directory) / ".env"
            env_path.write_text(
                "# local settings\n"
                "SEARXNG_URL='http://localhost:8080/search'\n"
                "GEMINI_API_KEY=ignored\n"
                "UNUSED=value\n",
                encoding="utf-8",
            )

            settings = server.load_env_file(env_path)

        self.assertEqual(
            settings,
            {"SEARXNG_URL": "http://localhost:8080/search"},
        )

    def test_search_page_renders_ranked_result_cards(self):
        payload = {
            "results": [{
                "title": "Result <one>",
                "url": "https://example.com/page",
                "content": "A useful snippet",
            }]
        }
        self.mock_urlopen.return_value = io.BytesIO(
            json.dumps(payload).encode("utf-8")
        )

        message, results = server.run_search("a query")
        page = server.make_page(
            query="a query",
            output=message,
            results=results,
        )

        self.assertIn("SEARXNG WEB SEARCH", page)
        self.assertIn("1 web result", page)
        self.assertIn("Result &lt;one&gt;", page)
        self.assertIn('href="https://example.com/page"', page)
        self.assertIn("A useful snippet", page)
        self.assertNotIn("Gemini", page)

    def test_search_page_renders_category_tabs_and_image_cards(self):
        page = server.make_page(
            query="mountains",
            results=[{
                "title": "Alpine view",
                "url": "https://example.com/gallery",
                "snippet": "A mountain scene",
                "image_url": "https://images.example.com/alpine.jpg",
            }],
            category="images",
        )

        self.assertIn('aria-label="Search categories"', page)
        self.assertIn('aria-current="page">Images</a>', page)
        self.assertIn('class="results images-results"', page)
        self.assertIn("image-result-card", page)
        self.assertIn('src="https://images.example.com/alpine.jpg"', page)
        self.assertIn('href="/?q=mountains&amp;category=news"', page)

    def test_news_cards_show_published_date(self):
        page = server.make_page(
            query="technology",
            results=[{
                "title": "Technology update",
                "url": "https://example.com/news",
                "snippet": "A news story",
                "image_url": "https://images.example.com/news.jpg",
                "published": "2026-11-27",
            }],
            category="news",
        )

        self.assertIn("Published 2026-11-27", page)
        self.assertIn("1 news result", page)
        self.assertIn("news-with-media", page)

    def test_general_results_keep_thumbnails_in_the_images_tab_only(self):
        result = {
            "title": "Picture",
            "url": "https://example.com/picture",
            "image_url": "https://images.example.com/picture.jpg",
        }

        page = server.make_page(query="picture", results=[result])

        self.assertNotIn("<img src=", page)



if __name__ == "__main__":
    unittest.main()
