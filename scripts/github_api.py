"""Coleta de dados do GitHub (GraphQL + REST) com requests.

O token vem apenas do ambiente (GH_TOKEN / GITHUB_TOKEN) ou, em uso local,
do `gh auth token`. Ele nunca e gravado em disco nem ecoado em logs.
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess
import time

import requests

GRAPHQL = "https://api.github.com/graphql"
REST = "https://api.github.com"
LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


class ApiError(RuntimeError):
    pass


def get_token() -> str:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        return token.strip()
    try:
        out = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=15)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    raise ApiError("nenhum token encontrado: defina GH_TOKEN ou autentique o gh CLI")


class Client:
    def __init__(self, token: str, retries: int = 3):
        self.retries = retries
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "profile-readme-generator",
            }
        )

    def _request(self, method: str, url: str, **kw):
        last = None
        for attempt in range(self.retries):
            try:
                r = self.session.request(method, url, timeout=30, **kw)
                if r.status_code in (502, 503, 504) or (r.status_code == 403 and "rate limit" in r.text.lower()):
                    last = ApiError(f"HTTP {r.status_code} em {url}")
                else:
                    if r.status_code >= 400:
                        raise ApiError(f"HTTP {r.status_code} em {url}: {r.text[:200]}")
                    return r
            except requests.RequestException as e:
                last = ApiError(f"falha de rede em {url}: {type(e).__name__}")
            time.sleep(2 * (attempt + 1))
        raise last or ApiError(f"falha em {url}")

    def graphql(self, query: str, **variables) -> dict:
        r = self._request("POST", GRAPHQL, json={"query": query, "variables": variables})
        body = r.json()
        if body.get("errors") and not body.get("data"):
            raise ApiError("GraphQL: " + "; ".join(e.get("message", "?") for e in body["errors"])[:300])
        return body["data"]

    def rest(self, path: str, **params) -> dict:
        return self._request("GET", REST + path, params=params).json()

    def download(self, url: str) -> bytes:
        # avatar e publico: baixa sem o header de autorizacao
        r = requests.get(url, timeout=30, headers={"User-Agent": "profile-readme-generator"})
        r.raise_for_status()
        return r.content


Q_PROFILE = """
query($login: String!) {
  user(login: $login) {
    login name bio location company websiteUrl createdAt avatarUrl(size: 460)
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes { ... on Repository { ...repo } }
    }
  }
}
fragment repo on Repository {
  name nameWithOwner description url isPrivate isFork stargazerCount forkCount
  primaryLanguage { name }
  languages(first: 4, orderBy: {field: SIZE, direction: DESC}) { nodes { name } }
  repositoryTopics(first: 8) { nodes { topic { name } } }
}
"""

Q_REPOS = """
query($login: String!, $after: String, $privacy: RepositoryPrivacy) {
  user(login: $login) {
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, privacy: $privacy) {
      pageInfo { hasNextPage endCursor }
      nodes {
        isFork stargazerCount
        languages(first: 12, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""

Q_YEAR = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""

Q_CALENDAR = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel weekday } }
      }
    }
  }
}
"""

Q_REPO = """
query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    name nameWithOwner description url isPrivate isFork stargazerCount forkCount
    primaryLanguage { name }
    languages(first: 4, orderBy: {field: SIZE, direction: DESC}) { nodes { name } }
    repositoryTopics(first: 8) { nodes { topic { name } } }
  }
}
"""


def _project(node: dict) -> dict:
    return {
        "name": node["name"],
        "full_name": node["nameWithOwner"],
        "description": node.get("description") or "",
        "url": node["url"],
        "stars": node["stargazerCount"],
        "forks": node["forkCount"],
        "language": (node.get("primaryLanguage") or {}).get("name") or "",
        "languages": [x["name"] for x in (node.get("languages") or {}).get("nodes", [])],
        "topics": [x["topic"]["name"] for x in (node.get("repositoryTopics") or {}).get("nodes", [])],
    }


def _streaks(days: list[dict], today: str) -> tuple[int, int]:
    """(sequencia atual, maior sequencia) a partir de dias ordenados por data."""
    longest = run = 0
    prev = None
    for d in days:
        if d["date"] > today:
            break
        date = dt.date.fromisoformat(d["date"])
        if d["count"] > 0:
            run = run + 1 if prev and (date - prev).days == 1 else 1
            longest = max(longest, run)
            prev = date
    # a sequencia atual segue valida se o ultimo dia ativo foi hoje ou ontem
    current = 0
    if prev and (dt.date.fromisoformat(today) - prev).days <= 1:
        current = run
    return current, longest


def fetch(config: dict) -> dict:
    gh = config["github"]
    login = gh["username"]
    include_private = bool(gh.get("include_private", False))
    client = Client(get_token())

    user = client.graphql(Q_PROFILE, login=login)["user"]
    if not user:
        raise ApiError(f"usuario {login} nao encontrado")
    # REST: contagem publica de repositorios e conferencia do perfil
    rest_user = client.rest(f"/users/{login}")

    # --- repositorios: estrelas e linguagens (forks nao contam) ---
    stars, repo_count, lang_bytes, after = 0, 0, {}, None
    exclude = {x.lower() for x in gh.get("exclude_languages", [])}
    while True:
        page = client.graphql(Q_REPOS, login=login, after=after, privacy=None if include_private else "PUBLIC")["user"]["repositories"]
        for repo in page["nodes"]:
            repo_count += 1
            if repo["isFork"]:
                continue
            stars += repo["stargazerCount"]
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                if name.lower() not in exclude:
                    lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    if not include_private:
        repo_count = rest_user.get("public_repos", repo_count)

    # --- contribuicoes: um recorte por ano desde a criacao da conta ---
    now = dt.datetime.now(dt.timezone.utc)
    commits, by_date = 0, {}
    for year in range(int(user["createdAt"][:4]), now.year + 1):
        start = dt.datetime(year, 1, 1, tzinfo=dt.timezone.utc)
        end = min(now, dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
        cc = client.graphql(Q_YEAR, login=login, **{"from": start.isoformat(), "to": end.isoformat()})["user"]["contributionsCollection"]
        commits += cc["totalCommitContributions"]
        for week in cc["contributionCalendar"]["weeks"]:
            for day in week["contributionDays"]:
                by_date[day["date"]] = {"date": day["date"], "count": day["contributionCount"]}

    cal = client.graphql(Q_CALENDAR, login=login)["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [
        [
            {"date": d["date"], "count": d["contributionCount"], "level": LEVELS.get(d["contributionLevel"], 0), "weekday": d["weekday"]}
            for d in w["contributionDays"]
        ]
        for w in cal["weeks"]
    ]
    today = weeks[-1][-1]["date"]
    for w in weeks:
        for d in w:
            by_date[d["date"]] = {"date": d["date"], "count": d["count"]}
    current, longest = _streaks(sorted(by_date.values(), key=lambda d: d["date"]), today)

    # --- projetos em destaque ---
    pcfg = config.get("projects", {})
    projects = []
    if pcfg.get("source", "pinned") == "manual":
        for full in pcfg.get("repos", []):
            owner, _, name = full.partition("/")
            if not name:
                owner, name = login, owner
            node = client.graphql(Q_REPO, owner=owner, name=name).get("repository")
            if node and not node["isPrivate"]:
                projects.append(_project(node))
    else:
        projects = [_project(x) for x in user["pinnedItems"]["nodes"] if x and not x.get("isPrivate")]

    return {
        "profile": {
            "login": user["login"],
            "name": user.get("name") or user["login"],
            "bio": user.get("bio") or "",
            "location": user.get("location") or "",
            "company": user.get("company") or "",
            "website": user.get("websiteUrl") or "",
            "created_at": user["createdAt"],
            "avatar_url": user["avatarUrl"],
            "followers": user["followers"]["totalCount"],
        },
        "stats": {
            "commits": commits,
            "pull_requests": user["pullRequests"]["totalCount"],
            "issues": user["issues"]["totalCount"],
            "stars": stars,
            "repositories": repo_count,
        },
        "languages": sorted(([k, v] for k, v in lang_bytes.items()), key=lambda kv: -kv[1]),
        "calendar": {
            "total": cal["totalContributions"],
            "weeks": weeks,
            "today": today,
            "current_streak": current,
            "longest_streak": longest,
        },
        "projects": projects,
        "_client": client,
    }
