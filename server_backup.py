
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs, quote, unquote
from pathlib import Path
import subprocess
import html
import re

# -----------------------------------------
# CONFIGURATION
# -----------------------------------------

BASE_DIR = Path(__file__).resolve().parent
SEARCH_EXE = BASE_DIR / "search.exe"
DOCUMENTS_DIR = BASE_DIR / "documents"

HOST = "127.0.0.1"
PORT = 8000


# -----------------------------------------
# RUN THE EXISTING C SEARCH ENGINE
# -----------------------------------------

def run_search(query):
    """Run search.exe and extract individual search results."""

    if not SEARCH_EXE.is_file():
        return "Search executable not found.", []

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

        if result.returncode != 0 and not output.strip():
            error = result.stderr.strip()
            return error or "The search program failed.", []

        marker = "========== SEARCH RESULTS =========="
        position = output.rfind(marker)

        if position >= 0:
            output = output[position:]
            output = re.split(
                r"\nEnter search query:",
                output
            )[0]

        results = []
        current = None

        for line in output.splitlines():
            line = line.strip()

            # Detect a result such as:
            # 1. computer.txt
            match = re.match(r"^\d+\.\s+(.+)$", line)

            if match:
                if current is not None:
                    results.append(current)

                current = {
                    "title": match.group(1),
                    "url": "",
                    "snippet": "",
                    "score": ""
                }
                continue

            if current is None:
                continue

            if line.startswith("Snippet:"):
                current["snippet"] = line[len("Snippet:"):].strip()

            elif line.startswith("Score:"):
                current["score"] = line[len("Score:"):].strip()

            elif re.match(r"^https?://", line):
                current["url"] = line

        if current is not None:
            results.append(current)

        if "No results found." in output:
            return output, []

        return output, results

    except subprocess.TimeoutExpired:
        return "Search timed out. Please try again.", []

    except OSError as error:
        return f"Could not start the search program: {error}", []

    except Exception as error:
        return f"Unexpected search error: {error}", []


# -----------------------------------------
# BUILD SEARCH RESULT CARDS
# -----------------------------------------

def make_result_card(item):
    title = html.escape(item["title"])
    snippet = html.escape(
        item["snippet"] or "No snippet available."
    )

    url = item["url"]

    if url:
        parsed = urlparse(url)

        # Allow only normal HTTP and HTTPS links.
        if parsed.scheme in ("http", "https") and parsed.netloc:
            safe_url = html.escape(url, quote=True)
            visible_url = html.escape(url)

            source_html = (
                f'<a class="result-url" href="{safe_url}" '
                'target="_blank" rel="noopener noreferrer">'
                f'{visible_url}</a>'
            )

            title_html = (
                f'<a class="result-title" href="{safe_url}" '
                'target="_blank" rel="noopener noreferrer">'
                f'{title}</a>'
            )
        else:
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

    return f"""
    <article class="result-card">
        <div class="result-source">{source_html}</div>
        {title_html}
        <p class="snippet">{snippet}</p>
    </article>
    """


# -----------------------------------------
# BUILD THE SEARCH HOMEPAGE
# -----------------------------------------

def make_page(query="", output="", results=None):
    if results is None:
        results = []

    safe_query = html.escape(query, quote=True)

    if not query:
        results_html = """
        <section class="welcome">
            <div class="welcome-icon">⌕</div>
            <h2>Discover something new</h2>
            <p>Search your indexed documents and webpages.</p>
        </section>
        """

    elif not results:
        if "No results found." in output:
            message = "Try a different search term."
        elif output:
            message = output
        else:
            message = "Try a different search term."

        results_html = f"""
        <section class="empty">
            <h2>No results found</h2>
            <p>{html.escape(message)}</p>
        </section>
        """

    else:
        cards = "".join(
            make_result_card(item)
            for item in results
        )

        results_html = f"""
        <p class="result-count">
            Found {len(results)} result(s) for
            <strong>{safe_query}</strong>
        </p>
        <section class="results">
            {cards}
        </section>
        """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <title>Mini Search</title>

    <style>
        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            background: #ffffff;
            color: #202124;
            font-family: Arial, Helvetica, sans-serif;
        }}

        header {{
            padding: 20px 6%;
            border-bottom: 1px solid #eeeeee;
        }}

        .brand {{
            color: #4285f4;
            font-size: 25px;
            font-weight: 700;
            text-decoration: none;
        }}

        main {{
            width: min(840px, 92%);
            margin: 55px auto 40px;
        }}

        .hero {{
            text-align: center;
            margin-bottom: 30px;
        }}

        h1 {{
            font-size: clamp(38px, 7vw, 56px);
            letter-spacing: -2px;
            margin: 0 0 12px;
        }}

        h1 span:nth-child(1) {{ color: #4285f4; }}
        h1 span:nth-child(2) {{ color: #ea4335; }}
        h1 span:nth-child(3) {{ color: #fbbc05; }}
        h1 span:nth-child(4) {{ color: #34a853; }}
        h1 span:nth-child(5) {{ color: #4285f4; }}

        .subtitle {{
            color: #70757a;
            font-size: 15px;
        }}

        form {{
            display: flex;
            gap: 12px;
            width: 100%;
        }}

        input {{
            flex: 1;
            min-width: 0;
            width: 0;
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
            flex-shrink: 0;
            border: none;
            border-radius: 25px;
            background: #4285f4;
            color: white;
            padding: 0 25px;
            font-size: 15px;
            cursor: pointer;
        }}

        button:hover {{
            background: #3367d6;
        }}

        .result-count {{
            margin: 35px 0 15px;
            color: #70757a;
            font-size: 14px;
        }}

        .result-card {{
            padding: 20px 0;
            border-bottom: 1px solid #eeeeee;
        }}

        .result-source {{
            margin-bottom: 7px;
            font-size: 13px;
            overflow-wrap: anywhere;
        }}

        .result-url {{
            color: #188038;
            text-decoration: none;
        }}

        a.result-url:hover {{
            text-decoration: underline;
        }}

        .result-title {{
            display: inline-block;
            color: #1a0dab;
            text-decoration: none;
            font-size: 20px;
            margin-bottom: 8px;
            overflow-wrap: anywhere;
        }}

        a.result-title:hover {{
            text-decoration: underline;
        }}

        .snippet {{
            margin: 0;
            color: #4d5156;
            font-size: 14px;
            line-height: 1.7;
            overflow-wrap: anywhere;
        }}

        .welcome,
        .empty {{
            text-align: center;
            margin-top: 65px;
            color: #70757a;
        }}

        .welcome h2,
        .empty h2 {{
            color: #202124;
            font-size: 22px;
        }}

        .welcome-icon {{
            font-size: 55px;
            color: #4285f4;
        }}

        footer {{
            text-align: center;
            color: #70757a;
            font-size: 13px;
            padding: 30px 10px;
        }}

        @media (max-width: 520px) {{
            header {{
                padding: 18px 5%;
            }}

            main {{
                margin-top: 40px;
            }}

            form {{
                gap: 8px;
            }}

            input {{
                padding: 13px 14px;
            }}

            button {{
                padding: 0 17px;
            }}
        }}
    </style>
</head>

<body>
    <header>
        <a class="brand" href="/">Mini Search</a>
    </header>

    <main>
        <section class="hero">
            <h1>
                <span>M</span><span>i</span><span>n</span>
                <span>i</span><span>S</span>earch
            </h1>

            <p class="subtitle">
                Explore your documents and webpages
            </p>
        </section>

        <form action="/" method="get">
            <input
                type="search"
                name="q"
                placeholder="Search for something..."
                value="{safe_query}"
                maxlength="400"
                required
            >
            <button type="submit">Search</button>
        </form>

        {results_html}
    </main>

    <footer>
        Powered by your C-based Mini Search Engine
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
        body {{
            max-width: 850px;
            margin: 50px auto;
            padding: 0 20px;
            font-family: Arial, sans-serif;
            color: #202124;
            line-height: 1.8;
        }}

        a {{
            color: #1a73e8;
            text-decoration: none;
        }}

        a:hover {{
            text-decoration: underline;
        }}

        pre {{
            white-space: pre-wrap;
            overflow-wrap: anywhere;
            background: #f8f9fa;
            padding: 20px;
            border-radius: 10px;
            border: 1px solid #eeeeee;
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

        output = ""
        results = []

        if query:
            output, results = run_search(query)

        page = make_page(
            query=query,
            output=output,
            results=results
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

    server = HTTPServer((HOST, PORT), SearchHandler)

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nStopping Mini Search...")

    finally:
        server.server_close()
