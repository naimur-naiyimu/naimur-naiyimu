import datetime
import json
import os
import urllib.request

TOKEN = os.environ.get("CONTRIBUTIONS_TOKEN")
if not TOKEN:
    raise SystemExit("Set the CONTRIBUTIONS_TOKEN repository secret to a read:user token.")

now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
start = now - datetime.timedelta(days=365)
query = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""
payload = {
    "query": query,
    "variables": {
        "login": "naimur-naiyimu",
        "from": start.isoformat().replace("+00:00", "Z"),
        "to": now.isoformat().replace("+00:00", "Z"),
    },
}
request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps(payload).encode(),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "Accept": "application/vnd.github+json",
    },
)
with urllib.request.urlopen(request, timeout=30) as response:
    result = json.load(response)
if result.get("errors"):
    raise SystemExit(f"GitHub GraphQL error: {result['errors']}")
try:
    count = int(
        result["data"]["user"]["contributionsCollection"]
        ["contributionCalendar"]["totalContributions"]
    )
except (KeyError, TypeError) as error:
    raise SystemExit("GitHub did not return a contribution total.") from error

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="320" height="170" viewBox="0 0 320 170" role="img" aria-labelledby="title desc">
  <title id="title">{count:,} GitHub contributions in the last year</title>
  <desc id="desc">Contribution total from GitHub GraphQL over the last 365 days.</desc>
  <rect x="1" y="1" width="318" height="168" rx="8" fill="#0d1117" stroke="#30363d"/>
  <text x="160" y="46" fill="#8b949e" font-family="Arial, sans-serif" font-size="16" text-anchor="middle">Contributions in the last year</text>
  <text x="160" y="111" fill="#3fb950" font-family="Arial, sans-serif" font-size="48" font-weight="700" text-anchor="middle">{count:,}</text>
  <text x="160" y="145" fill="#8b949e" font-family="Arial, sans-serif" font-size="13" text-anchor="middle">Live total from GitHub</text>
</svg>
'''
os.makedirs("assets", exist_ok=True)
with open("assets/contributions.svg", "w", encoding="utf-8") as file:
    file.write(svg)
