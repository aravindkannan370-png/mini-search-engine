# Mini Search

Mini Search is a dark-themed web search interface. It uses a local SearXNG
instance to query multiple search engines and displays up to 20 results per
search. Search categories include All, Images, News, and Videos; image and
video results show previews, and news results include publication dates and
thumbnails when available. It does not need a Gemini or other hosted search API
key.

## Run on Windows

Install and start [Docker Desktop](https://www.docker.com/products/docker-desktop/).
In a terminal opened at the project folder, start SearXNG:

```powershell
cd .\searxng
docker compose up -d
```

In a second terminal opened at the project folder, start Mini Search:

```powershell
python server.py
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). The SearXNG API is
available locally at `http://127.0.0.1:8080/search`; its JSON format is enabled
in `searxng/settings.yml`. The Compose configuration binds both services to
localhost, so they are not exposed as public web services.

To stop SearXNG, run `docker compose down` from the `searxng` folder. Docker
Desktop must be running before starting it.

## Deploy on Render

The root `render.yaml` defines one free Docker web service. It runs Mini Search
and SearXNG together; SearXNG listens only on the container's loopback address,
so only the public Mini Search app can reach it. Render generates the SearXNG
secret during service creation.

To deploy, open the Render Dashboard, choose **New → Blueprint**, connect this
GitHub repository, and apply the `render.yaml` configuration. The free web
service can spin down while idle, so the first search after a quiet period may
take longer to respond.

## Configuration and limitations

The app defaults to `http://127.0.0.1:8080/search`. To use another SearXNG
instance, set `SEARXNG_URL` in the process environment or in the root `.env`
file, then restart Mini Search. The old Gemini key, if present in `.env`, is
not used by this version.

Self-hosting avoids a per-query API bill, but does not guarantee unlimited
searches: upstream search engines may rate-limit, block, or change their
results. Search queries are sent from SearXNG to the engines it uses; avoid
searching for sensitive or confidential information.
