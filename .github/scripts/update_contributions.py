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
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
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
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    count = int(calendar["totalContributions"])
    weeks = calendar["weeks"]
except (KeyError, TypeError) as error:
    raise SystemExit("GitHub did not return a contribution calendar.") from error

card_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="320" height="170" viewBox="0 0 320 170" role="img" aria-labelledby="title desc">
  <title id="title">{count:,} GitHub contributions in the last year</title>
  <desc id="desc">Contribution total from GitHub GraphQL over the last 365 days.</desc>
  <rect x="1" y="1" width="318" height="168" rx="8" fill="#0d1117" stroke="#30363d"/>
  <text x="160" y="46" fill="#8b949e" font-family="Arial, sans-serif" font-size="16" text-anchor="middle">Contributions in the last year</text>
  <text x="160" y="111" fill="#3fb950" font-family="Arial, sans-serif" font-size="48" font-weight="700" text-anchor="middle">{count:,}</text>
  <text x="160" y="145" fill="#8b949e" font-family="Arial, sans-serif" font-size="13" text-anchor="middle">Live total from GitHub</text>
</svg>
'''

colors = {
    "NONE": "#161b22",
    "FIRST": "#0e4429",
    "SECOND": "#006d32",
    "THIRD": "#26a641",
    "FOURTH": "#39d353",
}
month_names = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
parts = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="760" height="158" viewBox="0 0 760 158" role="img" aria-labelledby="title desc">',
    f'<title id="title">GitHub contribution activity: {count:,} contributions in the last year</title>',
    '<desc id="desc">Daily contribution activity over the last year, grouped by week.</desc>',
    '<rect x="1" y="1" width="758" height="156" rx="8" fill="#0d1117" stroke="#30363d"/>',
    '<text x="14" y="21" fill="#c9d1d9" font-family="Arial, sans-serif" font-size="13" font-weight="600">Contribution activity</text>',
]
seen_months = set()
for column, week in enumerate(weeks):
    days = week["contributionDays"]
    first_day = datetime.date.fromisoformat(days[0]["date"])
    month_key = (first_day.year, first_day.month)
    if month_key not in seen_months:
        parts.append(
            f'<text x="{35 + column * 13}" y="40" fill="#8b949e" font-family="Arial, sans-serif" font-size="10">{month_names[first_day.month - 1]}</text>'
        )
        seen_months.add(month_key)
    for day in days:
        date = datetime.date.fromisoformat(day["date"])
        row = date.weekday() + 1 if date.weekday() < 6 else 0
        x = 35 + column * 13
        y = 48 + row * 13
        color = colors.get(day["contributionLevel"], colors["NONE"])
        parts.append(
            f'<rect x="{x}" y="{y}" width="10" height="10" rx="2" fill="{color}"><title>{date.isoformat()}: {int(day["contributionCount"])} contributions</title></rect>'
        )
for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
    parts.append(
        f'<text x="8" y="{56 + row * 13}" fill="#8b949e" font-family="Arial, sans-serif" font-size="9">{label}</text>'
    )
parts.append("</svg>")
graph_svg = "\n  ".join(parts) + "\n"

os.makedirs("assets", exist_ok=True)
for path, content in (
    ("assets/contributions.svg", card_svg),
    ("assets/contributions-graph.svg", graph_svg),
):
    with open(path, "w", encoding="utf-8") as file:
        file.write(content)
