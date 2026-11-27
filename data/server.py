
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import subprocess
import html
import re

BASE_DIR = Path(__file__).resolve().parent
SEARCH_EXE = BASE_DIR / "search.exe"
HOST = "127.0.0.1"
PORT = 8000


def run_search(query):
    """Run the existing C search program with one query."""
    if not SEARCH_EXE.exists():
        return "Search executable not found. Compile search.exe first."

    try:
        result = subprocess.run(
            [str(SEARCH_EXE)],
            input=query + "\n",
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(BASE_DIR),
            timeout=15
        )

        output = result.stdout

        # Keep the search results section, excluding startup text.
        marker = "========== SEARCH RESULTS =========="
        position = output.rfind(marker)

        if position >= 0:
            output = output[position:]

            # Remove the next query prompt.
            output = re.split(r"\nEnter search query:", output)[0]

        return output.strip() or "No output received from the search engine."

    except subprocess.TimeoutExpired:
        return "Search timed out. Please try again."
    except Exception as error:
        return f"Could not run search: {error}"


def make_page(query="", results=""):
    safe_query = html.escape(query, quote=True)
    safe_results = html.escape(results)

    result_html = ""

    if query:
        result_html = f"""
        <section class="results">
            <p class="result-label">Results for: <strong>{safe_query}</strong></p>
            <pre>{safe_results}</pre>
        </section>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mini Search</title>
    <style>
        * {{ box-sizing: border-box; }}

        body {{
            margin: 0;
            background: #ffffff;
            color: #202124;
            font-family: Arial, Helvetica, sans-serif;
        }}

        header {{
            padding: 18px 28px;
            border-bottom: 1px solid #eeeeee;
        }}

        .brand {{
            color: #4285f4;
            font-size: 24px;
            font-weight: 700;
        }}

        main {{
            width: min(760px, 92%);
            margin: 100px auto 40px;
        }}

        h1 {{
            text-align: center;
            font-size: clamp(36px, 7vw, 54px);
            margin-bottom: 12px;
            letter-spacing: -2px;
        }}

        h1 span:nth-child(1) {{ color: #4285f4; }}
        h1 span:nth-child(2) {{ color: #ea4335; }}
        h1 span:nth-child(3) {{ color: #fbbc05; }}
        h1 span:nth-child(4) {{ color: #4285f4; }}
        h1 span:nth-child(5) {{ color: #34a853; }}
        h1 span:nth-child(6) {{ color: #ea4335; }}

        .subtitle {{
            text-align: center;
            color: #70757a;
            margin-bottom: 30px;
        }}

        form {{
            display: flex;
            gap: 10px;
        }}

        input {{
            flex: 1;
            min-width: 0;
            padding: 15px 20px;
            border: 1px solid #dfe1e5;
            border-radius: 28px;
            font-size: 16px;
            outline: none;
            box-shadow: 0 1px 5px #00000012;
        }}

        input:focus {{
            border-color: #4285f4;
            box-shadow: 0 1px 7px #4285f433;
        }}

        button {{
            padding: 0 24px;
            border: none;
            border-radius: 24px;
            background: #4285f4;
            color: white;
            font-size: 15px;
            cursor: pointer;
        }}

        button:hover {{ background: #3367d6; }}

        .results {{
            margin-top: 44px;
        }}

        .result-label {{
            color: #70757a;
            font-size: 14px;
        }}

        pre {{
            white-space: pre-wrap;
            overflow-wrap: anywhere;
            font: 14px/1.7 Arial, sans-serif;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 12px;
            border: 1px solid #eeeeee;
        }}

        footer {{
            margin-top: 60px;
            text-align: center;
            color: #70757a;
            font-size: 13px;
        }}

        @media (max-width: 520px) {{
            main {{ margin-top: 65px; }}
            form {{ flex-direction: column; }}
            button {{ padding: 14px; }}
        }}
    </style>
</head>
<body>
    <header><div class="brand">Mini Search</div></header>

    <main>
        <h1>
            <span>M</span><span>i</span><span>n</span><span>i</span>
            <span>S</span><span>earch</span>
        </h1>
        <p class="subtitle">Explore your indexed documents and webpages</p>

        <form action="/" method="get">
            <input
                type="search"
                name="q"
                placeholder="Search for something..."
                value="{safe_query}"
                required
                autofocus
            >
            <button type="submit">Search</button>
        </form>

        {result_html}

        <footer>Powered by your C-based Mini Search Engine</footer>
    </main>
</body>
</html>"""


class SearchHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        query = params.get("q", [""])[0].strip()

        if len(query) > 400:
            query = query[:400]

        results = run_search(query) if query else ""

        page = make_page(query, results).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(page)

    def log_message(self, format, *args):
        print(f"[Web] {args[0]}")


if __name__ == "__main__":
    print(f"Mini Search is running at http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop the server.")

    server = HTTPServer((HOST, PORT), SearchHandler)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Mini Search...")
    finally:
        server.server_close()
