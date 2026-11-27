
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, quote, unquote, urlencode
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import html
import json
import os
import re

# -----------------------------------------
# CONFIGURATION
# -----------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DOCUMENTS_DIR = BASE_DIR / "documents"
ENV_FILE = BASE_DIR / ".env"


def load_env_file(path):
    settings = {}

    if not path.is_file():
        return settings

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        name, value = line.split("=", 1)
        name = name.strip()

        if name != "SEARXNG_URL":
            continue

        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]

        settings[name] = value

    return settings


LOCAL_SETTINGS = load_env_file(ENV_FILE)


def get_setting(name, default=""):
    value = os.environ.get(name, "")
    if value.strip():
        return value

    return LOCAL_SETTINGS.get(name, default)


SEARXNG_URL = get_setting(
    "SEARXNG_URL",
    "http://127.0.0.1:8080/search",
).strip()

SEARCH_CATEGORIES = {
    "general": "All",
    "images": "Images",
    "news": "News",
    "videos": "Videos",
}
SEARCH_CATEGORY_TERMS = {
    "general": "web",
    "images": "image",
    "news": "news",
    "videos": "video",
}

HOST = os.environ.get("HOST", "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))


def safe_http_url(value):
    if not isinstance(value, str):
        return ""

    try:
        parsed_url = urlparse(value.strip())
    except ValueError:
        return ""

    if (
        parsed_url.scheme not in ("http", "https")
        or not parsed_url.hostname
        or parsed_url.username is not None
        or parsed_url.password is not None
    ):
        return ""

    return value.strip()


# -----------------------------------------
# RUN A SEARXNG WEB SEARCH
# -----------------------------------------

def run_search(query, category="general"):
    """Return SearXNG results for a supported search category."""

    if category not in SEARCH_CATEGORIES:
        return "Choose a supported search category.", []

    try:
        parsed_endpoint = urlparse(SEARXNG_URL)
    except ValueError:
        return "SEARXNG_URL must be a valid HTTP or HTTPS search endpoint.", []

    if (
        parsed_endpoint.scheme not in ("http", "https")
        or not parsed_endpoint.hostname
    ):
        return "SEARXNG_URL must be a valid HTTP or HTTPS search endpoint.", []

    separator = "&" if "?" in SEARXNG_URL else "?"
    url = SEARXNG_URL + separator + urlencode({
        "q": query,
        "categories": category,
        "format": "json",
    })
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "MiniSearch/1.0",
        },
    )

    try:
        with urlopen(request, timeout=20) as response:
            payload = json.load(response)

    except HTTPError as error:
        if error.code == 403:
            message = (
                "SearXNG denied JSON output. Add 'json' under search.formats "
                "in searxng/settings.yml, then restart SearXNG."
            )
        elif error.code == 429:
            message = "SearXNG or an upstream engine rate-limited the search. Try again later."
        else:
            message = f"SearXNG request failed with HTTP {error.code}."
        return message, []

    except URLError:
        return (
            f"Could not reach SearXNG at {parsed_endpoint.netloc}. "
            "Start the local SearXNG service and try again.",
            [],
        )

    except TimeoutError:
        return "SearXNG search timed out. Please try again.", []

    except (json.JSONDecodeError, UnicodeDecodeError):
        return "SearXNG returned an invalid JSON response.", []

    if not isinstance(payload, dict):
        return "SearXNG returned an invalid response.", []

    raw_results = payload.get("results")
    if not isinstance(raw_results, list):
        return "SearXNG response did not contain a results list.", []

    results = []

    for item in raw_results:
        if not isinstance(item, dict):
            continue

        title = item.get("title")
        url = item.get("url")

        if (
            not isinstance(title, str)
            or not title.strip()
            or not isinstance(url, str)
        ):
            continue

        result_url = safe_http_url(url)
        if not result_url:
            continue

        image_url = ""
        for field in ("thumbnail_src", "thumbnail", "img_src"):
            image_url = safe_http_url(item.get(field))
            if image_url:
                break
        published = item.get("publishedDate") or item.get("pubdate")

        results.append({
            "title": title.strip(),
            "url": result_url,
            "snippet": item.get("content", ""),
            "image_url": image_url,
            "published": published if isinstance(published, str) else "",
        })

    if not results:
        label = SEARCH_CATEGORY_TERMS[category]
        return f"No {label} results found. Try a different search.", []

    return "", results[:20]


# -----------------------------------------
# BUILD SEARCH RESULT CARDS
# -----------------------------------------

def make_result_card(item, category="general"):
    title = html.escape(item["title"])
    snippet = item.get("snippet", "")

    if isinstance(snippet, str) and snippet.strip():
        snippet = re.sub(r"\s+", " ", snippet).strip()
        snippet = re.sub(r"#{1,6}\s*", "", snippet)
        snippet = snippet.replace("**", "").replace("`", "")

        if len(snippet) > 260:
            snippet = snippet[:257].rsplit(" ", 1)[0] + "..."

        snippet_html = f'<p class="snippet">{html.escape(snippet)}</p>'
    else:
        snippet_html = ""

    url = item.get("url", "")
    safe_result_url = safe_http_url(url)

    if safe_result_url:
        parsed = urlparse(safe_result_url)
        safe_url = html.escape(safe_result_url, quote=True)
        path_segments = [
            html.escape(segment)
            for segment in parsed.path.strip("/").split("/")
            if segment
        ]
        visible_url = " <span class=\"url-separator\" aria-hidden=\"true\">›</span> ".join(
            [html.escape(parsed.netloc)] + path_segments
        )
        site_initial = html.escape(parsed.netloc[:1].upper())

        source_html = (
            f'<span class="site-mark" aria-hidden="true">{site_initial}</span>'
            f'<a class="result-url" href="{safe_url}" '
            'target="_blank" rel="noopener noreferrer">'
            f'{visible_url}</a>'
        )

        title_html = (
            f'<a class="result-title" href="{safe_url}" '
            'target="_blank" rel="noopener noreferrer">'
            f'{title}</a>'
        )
    elif url:
        source_html = '<span class="result-url">Webpage</span>'
        title_html = f'<span class="result-title">{title}</span>'
    else:
        # Only allow a simple filename inside documents/.
        filename = item["title"]

        if (
            filename.endswith(".txt")
            and Path(filename).name == filename
            and (DOCUMENTS_DIR / filename).is_file()
        ):
            local_url = "/document/" + quote(filename)
            safe_local_url = html.escape(local_url, quote=True)

            source_html = (
                '<span class="result-url">Local document</span>'
            )

            title_html = (
                f'<a class="result-title" href="{safe_local_url}">'
                f'{title}</a>'
            )
        else:
            source_html = (
                '<span class="result-url">Local document</span>'
            )
            title_html = f'<span class="result-title">{title}</span>'

    image_url = safe_http_url(item.get("image_url"))
    if image_url and category in ("images", "news", "videos"):
        image_href = html.escape(safe_result_url or image_url, quote=True)
        safe_image_url = html.escape(image_url, quote=True)
        image_html = f"""
        <a class="result-media" href="{image_href}"
           target="_blank" rel="noopener noreferrer">
            <img src="{safe_image_url}" alt="{title}"
                 loading="lazy" decoding="async" referrerpolicy="no-referrer">
        </a>
        """
    else:
        image_html = ""

    published = item.get("published", "")
    if isinstance(published, str) and published.strip():
        published_html = (
            f'<p class="result-meta">Published '
            f'{html.escape(published.strip())}</p>'
        )
    else:
        published_html = ""

    card_class = "result-card"
    if category == "images":
        card_class += " image-result-card"
    elif category == "videos":
        card_class += " video-result-card"
    elif category == "news":
        card_class += " news-result-card"
        if image_url:
            card_class += " news-with-media"

    return f"""
    <article class="{card_class}">
        {image_html}
        <div class="result-source">{source_html}</div>
        {title_html}
        {published_html}
        {snippet_html}
    </article>
    """


# -----------------------------------------
# BUILD THE SEARCH HOMEPAGE
# -----------------------------------------

def make_page(query="", output="", results=None, category="general"):
    if results is None:
        results = []

    if category not in SEARCH_CATEGORIES:
        category = "general"

    safe_query = html.escape(query, quote=True)
    category_label = SEARCH_CATEGORIES[category]
    search_status = (
        "SEARXNG WEB SEARCH"
        if category == "general"
        else f"SEARXNG {category_label.upper()} SEARCH"
    )
    home_status = "LOCAL SEARXNG SEARCH"

    page_class = "search-page has-query" if query else "search-page"
    tabs_html = ""
    hidden_category_html = ""

    if query:
        tabs = []
        for key, label in SEARCH_CATEGORIES.items():
            tab_url = "/?" + urlencode({
                "q": query,
                "category": key,
            })
            current = ' aria-current="page"' if key == category else ""
            tabs.append(
                f'<a class="search-tab" href="{html.escape(tab_url, quote=True)}"'
                f'{current}>{label}</a>'
            )

        tabs_html = (
            '<nav class="search-tabs" aria-label="Search categories">'
            + "".join(tabs)
            + "</nav>"
        )
        if category != "general":
            hidden_category_html = (
                f'<input type="hidden" name="category" '
                f'value="{html.escape(category, quote=True)}">'
            )
    search_button_label = (
        "Search web"
        if category == "general"
        else f"Search {category_label.lower()}"
    )

    if not query:
        results_html = f"""
        <section class="welcome" aria-label="Web search">
            <span class="status-dot"></span>
            <span>{home_status}</span>
        </section>
        """

    elif not results:
        no_results = output.startswith("No ") and " results found." in output
        if no_results:
            message = "Try a different search term."
        elif output:
            message = output
        else:
            message = "SearXNG returned no results."

        category_name = SEARCH_CATEGORY_TERMS[category]
        heading = (
            f"No {category_name} results found"
            if no_results
            else "Search unavailable"
        )

        results_html = f"""
        <section class="empty" role="status">
            <div class="empty-icon" aria-hidden="true">⌕</div>
            <h2>{heading}</h2>
            <p>{html.escape(message)}</p>
            <a href="/">Start a new search <span aria-hidden="true">↗</span></a>
        </section>
        """

    else:
        cards = "".join(
            make_result_card(item, category)
            for item in results
        )
        result_label = SEARCH_CATEGORY_TERMS[category]
        results_class = "results"
        if category in ("images", "videos"):
            results_class += f" {category}-results"

        results_html = f"""
        <div class="results-heading">
            <p class="result-count">
                <strong>{len(results)} {result_label} {("result" if len(results) == 1 else "results")}</strong>
                <span>for “{safe_query}”</span>
            </p>
        </div>
        <section class="{results_class}" aria-label="{category_label} search results">
            {cards}
        </section>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta name="theme-color" content="#080b14">
    <title>{("Search: " + safe_query + " · ") if query else ""}Mini Search</title>

    <style>
        :root {{
            color-scheme: dark;
            --ink: #edf2ff;
            --muted: #99a7c0;
            --green: #84a4ff;
            --green-dark: #a4bcff;
            --line: #263149;
            --paper: #101729;
            --wash: #080b14;
        }}

        * {{
            box-sizing: border-box;
        }}

        html {{
            min-height: 100%;
            background: var(--wash);
        }}

        body {{
            margin: 0;
            min-height: 100vh;
            background:
                radial-gradient(ellipse at 50% 0%, #15244a 0, transparent 38rem),
                radial-gradient(ellipse at 84% 37%, #10243a66 0, transparent 30rem),
                var(--wash);
            color: var(--ink);
            font-family: Inter, ui-sans-serif, system-ui, -apple-system,
                BlinkMacSystemFont, "Segoe UI", sans-serif;
            -webkit-font-smoothing: antialiased;
        }}

        header {{
            height: 76px;
            padding: 0 max(6%, calc((100% - 1120px) / 2));
            display: flex;
            align-items: center;
            justify-content: space-between;
            border-bottom: 1px solid #9aadd51c;
            background: #080b147a;
        }}

        .brand {{
            display: inline-flex;
            align-items: center;
            gap: 10px;
            color: #f1f5ff;
            font-size: 16px;
            font-weight: 720;
            letter-spacing: -0.5px;
            text-decoration: none;
        }}

        .brand-mark {{
            width: 36px;
            height: 36px;
            display: grid;
            place-items: center;
            border: 1px solid #8daeff66;
            border-radius: 12px;
            background: linear-gradient(145deg, #253f77, #172440);
            box-shadow: inset 0 0 18px #76a3ff20, 0 0 22px #527bff22;
            color: #b6d5ff;
        }}

        .brand-mark svg {{
            width: 18px;
            height: 18px;
        }}

        .header-note {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            color: #9eacc5;
            font-size: 12px;
            font-weight: 550;
        }}

        .status-dot {{
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #71e7d4;
            box-shadow: 0 0 0 3px #71e7d420, 0 0 12px #71e7d4aa;
        }}

        main {{
            width: min(820px, calc(100% - 40px));
            min-height: calc(100vh - 146px);
            margin: 0 auto;
            padding: 91px 0 72px;
        }}

        .hero {{
            text-align: center;
            margin-bottom: 30px;
        }}

        .hero-orbit {{
            position: relative;
            width: 72px;
            height: 72px;
            margin: 0 auto 25px;
            display: grid;
            place-items: center;
            border: 1px solid #80a4ff3b;
            border-radius: 50%;
            background: radial-gradient(circle, #31568e55, #10182b55 68%);
            box-shadow: 0 0 42px #5685ff21, inset 0 0 24px #70b7ff12;
        }}

        .hero-orbit::before,
        .hero-orbit::after {{
            position: absolute;
            content: "";
            border: 1px solid #8caaff36;
            border-radius: 50%;
        }}

        .hero-orbit::before {{
            inset: -8px;
            transform: rotate(-24deg) scaleY(.42);
        }}

        .hero-orbit::after {{
            inset: 14px;
            border-color: #9feaff55;
            box-shadow: 0 0 20px #6ce8ff55;
        }}

        .hero-orbit span {{
            position: absolute;
            z-index: 1;
            top: 3px;
            right: 9px;
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: #85ecff;
            box-shadow: 0 0 12px #85ecff;
        }}

        h1 {{
            margin: 0;
            color: #f0f4ff;
            font-size: clamp(40px, 7vw, 62px);
            font-weight: 640;
            letter-spacing: -3.6px;
            line-height: 1.08;
        }}

        h1 span {{
            background: linear-gradient(95deg, #8ca9ff 8%, #70e1e9 92%);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
        }}

        .subtitle {{
            margin: 16px 0 0;
            color: #9aa8c2;
            font-size: 15px;
            line-height: 1.6;
        }}

        form {{
            display: flex;
            align-items: center;
            gap: 10px;
            width: 100%;
            padding: 7px 8px 7px 18px;
            border: 1px solid #8299ca40;
            border-radius: 17px;
            background: linear-gradient(115deg, #111a2e, #0d1424);
            box-shadow: 0 18px 54px #00000045, inset 0 1px #ffffff08;
            transition: border-color 160ms ease, box-shadow 160ms ease;
        }}

        form:focus-within {{
            border-color: #79a4ff9c;
            box-shadow: 0 0 0 4px #638dff18, 0 18px 54px #00000045,
                0 0 28px #638dff18;
        }}

        .search-icon {{
            width: 20px;
            height: 20px;
            flex: 0 0 auto;
            color: #8d9bb5;
        }}

        input[type="search"] {{
            flex: 1;
            min-width: 0;
            width: 100%;
            padding: 13px 3px;
            border: 0;
            background: transparent;
            color: #eff4ff;
            font: inherit;
            font-size: 15px;
            outline: none;
        }}

        input[type="search"]::placeholder {{
            color: #7e8ba5;
        }}

        button {{
            flex-shrink: 0;
            border: none;
            border: 1px solid #a6c0ff49;
            border-radius: 12px;
            background: linear-gradient(120deg, #5479e8, #4262c7);
            color: #fff;
            padding: 13px 21px;
            font: inherit;
            font-size: 14px;
            font-weight: 620;
            cursor: pointer;
            transition: background 160ms ease, transform 160ms ease;
        }}

        button:hover {{
            background: linear-gradient(120deg, #6689f2, #5273d8);
            transform: translateY(-1px);
        }}

        button:focus-visible,
        a:focus-visible {{
            outline: 3px solid #79a4ff;
            outline-offset: 3px;
        }}

        .welcome {{
            width: fit-content;
            display: flex;
            align-items: center;
            gap: 10px;
            margin: 56px auto 0;
            padding: 9px 13px;
            border: 1px solid #728cb934;
            border-radius: 999px;
            background: #10182a99;
            color: #9eacc5;
            font-size: 10px;
            font-weight: 650;
            letter-spacing: 1.1px;
        }}

        .results-heading {{
            display: flex;
            align-items: center;
            justify-content: flex-start;
            gap: 16px;
            margin: 24px 0 4px;
        }}

        .result-count {{
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            margin: 0;
            color: #95a3bc;
            font-size: 13px;
        }}

        .result-count strong {{
            color: #e0e8fa;
            font-weight: 650;
        }}

        .search-tabs {{
            display: flex;
            max-width: 740px;
            gap: 5px;
            margin: 20px 0 0;
            overflow-x: auto;
            border-bottom: 1px solid #8299ca30;
            scrollbar-width: thin;
        }}

        .search-tab {{
            flex: 0 0 auto;
            padding: 11px 14px;
            border-bottom: 2px solid transparent;
            color: #a4b0c7;
            font-size: 13px;
            font-weight: 600;
            text-decoration: none;
        }}

        .search-tab:hover,
        .search-tab[aria-current="page"] {{
            color: #c4d6ff;
        }}

        .search-tab[aria-current="page"] {{
            border-bottom-color: #83a6ff;
        }}

        .results {{
            display: grid;
            max-width: 740px;
        }}

        .results.images-results,
        .results.videos-results {{
            grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
            gap: 14px;
            max-width: none;
        }}

        .result-card {{
            position: relative;
            padding: 16px 3px 17px;
        }}

        .result-card:hover {{
            background: transparent;
        }}

        .result-source {{
            display: flex;
            align-items: center;
            gap: 9px;
            margin-bottom: 5px;
            color: #9baac5;
            font-size: 12px;
            overflow-wrap: anywhere;
        }}

        .site-mark {{
            width: 26px;
            height: 26px;
            flex: 0 0 auto;
            display: grid;
            place-items: center;
            border: 1px solid #94a8d02c;
            border-radius: 50%;
            background: #18243a;
            color: #a9bad7;
            font-size: 11px;
            font-weight: 650;
        }}

        .result-url {{
            color: #9baac5;
            text-decoration: none;
        }}

        .url-separator {{
            padding: 0 3px;
            color: #73829d;
        }}

        a.result-url:hover {{
            text-decoration: underline;
        }}

        .result-title {{
            display: inline-block;
            margin-bottom: 4px;
            color: #8ab4f8;
            font-size: 20px;
            font-weight: 450;
            letter-spacing: 0;
            line-height: 1.35;
            text-decoration: none;
            overflow-wrap: anywhere;
        }}

        a.result-title:hover {{
            color: #aecbfa;
            text-decoration: underline;
            text-underline-offset: 3px;
        }}

        .snippet {{
            margin: 0;
            max-width: 720px;
            color: #bdc7d9;
            font-size: 14px;
            line-height: 1.55;
            overflow-wrap: anywhere;
            display: -webkit-box;
            -webkit-box-orient: vertical;
            -webkit-line-clamp: 3;
            overflow: hidden;
        }}

        .result-meta {{
            margin: 0 0 7px;
            color: #91a0b9;
            font-size: 12px;
        }}

        .result-media {{
            display: block;
            aspect-ratio: 4 / 3;
            overflow: hidden;
            background: #101729;
        }}

        .result-media img {{
            display: block;
            width: 100%;
            height: 100%;
            object-fit: cover;
        }}

        .image-result-card,
        .video-result-card {{
            overflow: hidden;
            padding: 0 0 12px;
            border: 1px solid #8299ca30;
            border-radius: 14px;
            background: #0c1322;
        }}

        .video-result-card .result-media {{
            aspect-ratio: 16 / 9;
        }}

        .news-with-media {{
            display: grid;
            grid-template-columns: minmax(0, 1fr) 150px;
            gap: 0 18px;
            align-items: start;
        }}

        .news-with-media .result-media {{
            grid-column: 2;
            grid-row: 1 / span 4;
            aspect-ratio: 4 / 3;
            border-radius: 10px;
        }}

        .news-with-media .result-source,
        .news-with-media .result-title,
        .news-with-media .result-meta,
        .news-with-media .snippet {{
            grid-column: 1;
        }}

        .image-result-card .result-source,
        .image-result-card .result-title,
        .image-result-card .snippet,
        .video-result-card .result-source,
        .video-result-card .result-title,
        .video-result-card .result-meta,
        .video-result-card .snippet {{
            margin-right: 12px;
            margin-left: 12px;
        }}

        .image-result-card .result-source,
        .video-result-card .result-source {{
            margin-top: 10px;
        }}

        .image-result-card .result-title,
        .video-result-card .result-title {{
            font-size: 15px;
            line-height: 1.4;
        }}

        .empty {{
            text-align: center;
            margin: 65px auto 0;
            padding: 38px 20px;
            border: 1px solid #8299ca30;
            border-radius: 18px;
            background: #101729bb;
            color: #99a7c0;
        }}

        .empty h2 {{
            margin: 12px 0 7px;
            color: #edf2ff;
            font-size: 19px;
            letter-spacing: -0.4px;
        }}

        .empty p {{
            margin: 0;
            font-size: 13px;
            line-height: 1.6;
        }}

        .empty-icon {{
            color: #94a4c0;
            font-size: 28px;
        }}

        .empty a {{
            display: inline-flex;
            gap: 7px;
            margin-top: 18px;
            color: #91b1ff;
            font-size: 12px;
            font-weight: 620;
            text-decoration: none;
        }}

        .empty a:hover {{
            text-decoration: underline;
        }}

        footer {{
            text-align: center;
            color: #77849d;
            font-size: 11px;
            padding: 22px 20px 26px;
        }}

        footer span {{
            color: #77d9e3;
            font-weight: 600;
        }}

        .has-query {{
            width: min(820px, calc(100% - 40px));
            padding-top: 28px;
        }}

        .has-query .hero {{
            display: none;
        }}

        .has-query form {{
            max-width: 740px;
            padding: 5px 7px 5px 18px;
            border-radius: 999px;
            box-shadow: 0 10px 35px #00000038, inset 0 1px #ffffff08;
        }}

        .has-query .results-heading {{
            margin-top: 22px;
        }}

        .has-query .results {{
            max-width: 740px;
        }}

        .has-query .results.images-results,
        .has-query .results.videos-results {{
            max-width: none;
        }}

        @media (max-width: 560px) {{
            header {{
                height: 66px;
                padding: 0 20px;
            }}

            .header-note {{
                gap: 0;
                font-size: 0;
            }}

            main {{
                width: min(100% - 32px, 820px);
                min-height: calc(100vh - 128px);
                padding-top: 74px;
            }}

            form {{
                gap: 7px;
                padding-left: 14px;
                border-radius: 14px;
            }}

            input[type="search"] {{
                font-size: 14px;
            }}

            button {{
                padding: 12px 14px;
                font-size: 13px;
            }}

            .has-query {{
                width: min(100% - 32px, 760px);
                padding-top: 28px;
            }}

            .has-query form {{
                border-radius: 999px;
            }}

            .has-query .results-heading {{
                margin-top: 18px;
            }}

            .results-heading {{
                margin-top: 44px;
            }}

            .result-title {{
                font-size: 16px;
            }}

            .result-source {{
                font-size: 11px;
            }}

            .site-mark {{
                width: 24px;
                height: 24px;
            }}

            .news-with-media {{
                grid-template-columns: minmax(0, 1fr) 100px;
                gap: 0 12px;
            }}

            .result-title {{
                font-size: 18px;
            }}
        }}

        @media (prefers-reduced-motion: reduce) {{
            *,
            *::before,
            *::after {{
                scroll-behavior: auto !important;
                transition-duration: 0.01ms !important;
            }}
        }}

        @media (max-width: 360px) {{
            .header-note {{
                font-size: 0;
            }}

            .header-note .status-dot {{
                width: 8px;
                height: 8px;
            }}
        }}
    </style>
</head>

<body>
    <header>
        <a class="brand" href="/" aria-label="Mini Search home">
            <span class="brand-mark" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none">
                    <circle cx="10.8" cy="10.8" r="6.3" stroke="currentColor" stroke-width="2.2"/>
                    <path d="m15.4 15.4 4.1 4.1" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>
                </svg>
            </span>
            <span>Mini Search</span>
        </a>
        <span class="header-note"><span class="status-dot"></span>{search_status}</span>
    </header>

    <main class="{page_class}">
        <section class="hero">
            <div class="hero-orbit" aria-hidden="true"><span></span></div>
            <h1>Explore the <span>web.</span></h1>
            <p class="subtitle">Search the live web for pages, answers, and ideas.</p>
        </section>

        <form action="/" method="get">
            <svg class="search-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <circle cx="10.8" cy="10.8" r="6.3" stroke="currentColor" stroke-width="1.8"/>
                <path d="m15.4 15.4 4.1 4.1" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>
            </svg>
            <input
                type="search"
                name="q"
                aria-label="Search the web"
                placeholder="Search anything on the web..."
                value="{safe_query}"
                maxlength="400"
                required
            >
            {hidden_category_html}
            <button type="submit">{search_button_label} <span aria-hidden="true">→</span></button>
        </form>

        {tabs_html}
        {results_html}
    </main>

    <footer>
        DISCOVER MORE <span>·</span> MINI SEARCH WEB ENGINE
    </footer>
</body>
</html>"""


# -----------------------------------------
# HTTP SERVER
# -----------------------------------------

class SearchHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        parsed = urlparse(self.path)

        # Route for opening a local text document.
        if parsed.path.startswith("/document/"):
            encoded_filename = parsed.path[len("/document/"):]
            filename = unquote(encoded_filename)

            # Prevent directory traversal and restrict file types.
            if (
                not filename
                or Path(filename).name != filename
                or not filename.endswith(".txt")
            ):
                self.send_error(400, "Invalid document name")
                return

            document_path = DOCUMENTS_DIR / filename

            if not document_path.is_file():
                self.send_error(404, "Document not found")
                return

            try:
                content = document_path.read_text(
                    encoding="utf-8",
                    errors="replace"
                )

                document_page = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{html.escape(filename)}</title>

    <style>
        :root {{
            color-scheme: dark;
        }}

        body {{
            max-width: 850px;
            min-height: 100vh;
            margin: 0 auto;
            padding: 50px 20px;
            background:
                radial-gradient(ellipse at 50% 0%, #15244a 0, transparent 38rem),
                #080b14;
            color: #edf2ff;
            font-family: Inter, ui-sans-serif, system-ui, -apple-system,
                BlinkMacSystemFont, "Segoe UI", sans-serif;
            line-height: 1.8;
        }}

        a {{
            color: #91b1ff;
            text-decoration: none;
        }}

        a:hover {{
            text-decoration: underline;
        }}

        pre {{
            white-space: pre-wrap;
            overflow-wrap: anywhere;
            background: #101729;
            padding: 20px;
            border-radius: 14px;
            border: 1px solid #263149;
        }}
    </style>
</head>

<body>
    <p><a href="/">&#8592; Back to Mini Search</a></p>
    <h1>{html.escape(filename)}</h1>
    <pre>{html.escape(content)}</pre>
</body>
</html>"""

                body = document_page.encode("utf-8")

                self.send_response(200)
                self.send_header(
                    "Content-Type",
                    "text/html; charset=utf-8"
                )
                self.send_header(
                    "Content-Length",
                    str(len(body))
                )
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(body)

            except OSError:
                self.send_error(500, "Could not read document")

            return

        # Main search homepage.
        if parsed.path != "/":
            self.send_error(404, "Page not found")
            return

        params = parse_qs(parsed.query)
        query = params.get("q", [""])[0].strip()
        query = query[:400]
        category = params.get("category", ["general"])[0].strip().lower()
        if category not in SEARCH_CATEGORIES:
            category = "general"

        output = ""
        results = []

        if query:
            output, results = run_search(query, category)

        page = make_page(
            query=query,
            output=output,
            results=results,
            category=category,
        )

        body = page.encode("utf-8")

        self.send_response(200)
        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print(f"[Web] {args[0]}")


# -----------------------------------------
# START SERVER
# -----------------------------------------

if __name__ == "__main__":
    print("====================================")
    print("       MINI SEARCH ENGINE")
    print("====================================")
    print(f"Server: http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop the server.")

    server = ThreadingHTTPServer((HOST, PORT), SearchHandler)

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nStopping Mini Search...")

    finally:
        server.server_close()
