"""Refresh public GitHub statistics; write only after every request succeeds."""
import json
import os
import time
from http.client import HTTPException
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def github_json(path):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'awesome-cuhksz'}
    token = os.environ.get('GITHUB_TOKEN')
    if token:
        headers['Authorization'] = f'Bearer {token}'
    for attempt in range(3):
        try:
            with urlopen(Request('https://api.github.com' + path, headers=headers), timeout=30) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (URLError, TimeoutError, HTTPException):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def refresh(projects, fetch=github_json, checked_on=None):
    checked_on = checked_on or datetime.now(timezone.utc).date().isoformat()
    result = []
    for original in projects:
        project = dict(original)
        repo = fetch('/repos/' + project['full_name'])
        commits = fetch('/repos/' + project['full_name'] + '/commits?per_page=1&sha=' + quote(repo['default_branch'], safe=''))
        commit = commits[0]
        for field in ('stargazers_count', 'pushed_at', 'updated_at', 'archived', 'fork', 'default_branch', 'language'):
            project[field] = repo[field]
        project.update(default_branch_commit_at=commit['commit']['committer']['date'],
                       commit_url=commit['html_url'], checked_on=checked_on,
                       language_checked_on=checked_on)
        # Descriptions, licenses, affiliation evidence, and outreach state require editorial review.
        result.append(project)
        print(f"Refreshed {project['full_name']}: {project['stargazers_count']} stars")
    return result


if __name__ == '__main__':
    target = ROOT / 'data/projects.json'
    updated = refresh(json.loads(target.read_text()))
    temporary = target.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(target)
