#!/usr/bin/env python3
"""Git-first, read-only multi-user dashboard projection. No evidence/execution gating."""
import argparse
import datetime as dt
import html
import json
import os
import subprocess
import urllib.request
from pathlib import Path

import re
import sys
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sage_episode_visibility import EpisodeError, api_json


def run(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True).strip()


def branch_snapshot(repo):
    """Published refs as observed by this clone; no local workstation inference."""
    run(repo, 'fetch', '--prune', 'origin', '+refs/heads/*:refs/remotes/origin/*')
    head = run(repo, 'rev-parse', 'refs/remotes/origin/main')
    raw = run(repo, 'for-each-ref', '--format=%(refname:short)\t%(objectname)\t%(committerdate:iso8601-strict)\t%(subject)', 'refs/remotes/origin/')
    result = []
    for line in raw.splitlines():
        fields = line.split('\t', 3)
        if len(fields) != 4: continue
        ref, sha, observed, subject = fields
        if ref == 'origin/HEAD': continue
        branch = ref.removeprefix('origin/')
        if branch == 'HEAD': continue
        counts = run(repo, 'rev-list', '--left-right', '--count', f'{head}...{sha}').split()
        if len(counts) != 2: continue
        behind, ahead = map(int, counts)
        result.append(dict(branch=branch, sha=sha, commit_time=observed, subject=subject,
                           ahead=ahead, behind=behind, integrated=(branch == 'main')))
    return head, sorted(result, key=lambda b:(b['branch'] != 'main', b['branch']))


def github_prs(repo_slug, token):
    if not repo_slug or not token:
        return [], 'PR details unavailable (GitHub API credentials or repository identity not provided)'
    prs = []
    try:
        for page in range(1, 11):
            url = f'https://api.github.com/repos/{repo_slug}/pulls?state=open&per_page=100&page={page}'
            req = urllib.request.Request(url, headers={'Authorization':f'Bearer {token}', 'Accept':'application/vnd.github+json', 'User-Agent':'kalaxy3-architect-observability'})
            with urllib.request.urlopen(req,timeout=20) as response:
                items = json.load(response)
            for item in items:
                prs.append({'number':item['number'], 'title':item['title'], 'branch':item['head']['ref'],
                            'base':item['base']['ref'], 'url':item['html_url'], 'draft':bool(item['draft']),
                            'updated_at':item['updated_at']})
            if len(items) < 100: return prs, 'available'
        return prs, 'partial: GitHub pagination limit reached'
    except Exception as ex:
        return prs, 'PR details unavailable: ' + type(ex).__name__



EPISODE_ISSUE = 44
EPISODE_PROJECT = 15
WORK_ROOT = "https://github.com/donb4iu/Kalaxy3"
PROJECT_URL = "https://github.com/users/donb4iu/projects/15"


def episode_fields(body: str) -> Optional[Dict[str, Any]]:
    """Extract the display fields without interpreting Markdown or authority.

    Args:
        body: Attributed episode comment text.
    """
    fields = {}
    for name in ("Objective", "Status", "RACI", "Source", "Next"):
        found = re.search(r"^\*\*" + name + r":\*\* (.{1,450})$", body, re.M)
        if not found:
            return None
        fields[name.lower()] = found.group(1)
    recorded = re.search(r"\*\*Recorded:\*\* ([^\n]{1,48})$", body, re.M)
    if not recorded:
        return None
    fields["recorded"] = recorded.group(1)
    receipt = re.search(r"^\*\*Evidence:\*\* Receipt SHA-256 `([a-f0-9]{64})`", body, re.M)
    fields["receipt_sha256"] = receipt.group(1) if receipt else None
    return fields


def episode_summary(comment: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Extract only the bounded fields of an Actions-owned episode comment.

    Args:
        comment: Public GitHub issue comment returned by the existing adapter.
    """
    if not isinstance(comment, dict):
        return None
    owner = comment.get("user")
    body = comment.get("body")
    comment_id = comment.get("id")
    if (not isinstance(owner, dict)
            or owner.get("login") != "github-actions[bot]"
            or owner.get("type") != "Bot"
            or not isinstance(body, str)
            or type(comment_id) is not int or comment_id <= 0):
        return None
    match = re.match(r"<!-- sage-objective-episode:v1:([0-9]+)-([0-9]+) -->", body)
    if not match:
        return None
    run_id, attempt = match.groups()
    if (f"(https://github.com/users/donb4iu/projects/{EPISODE_PROJECT})" not in body
            or f"({WORK_ROOT}/issues/{EPISODE_ISSUE})" not in body
            or f"**Actions:** {WORK_ROOT}/actions/runs/{run_id}" not in body):
        return None
    fields = episode_fields(body)
    if fields is None:
        return None
    status = re.fullmatch(
        r"`(running|observed|blocked|transport_exercised)` · \*\*Phase:\*\* `(begin|finish)`",
        fields["status"],
    )
    source = re.fullmatch(r"`([a-f0-9]{40})` on `([^`]{1,160})`", fields["source"])
    if not status or not source:
        return None
    if status[1] == "observed" and (source[2] != "main"
                                      or not fields["receipt_sha256"]):
        return None
    if (status[1] == "running") != (status[2] == "begin"):
        return None
    fields.update(status=status[1], phase=status[2], source_sha=source[1],
                  branch=source[2], episode_id=f"{run_id}-{attempt}",
                  comment_url=f"{WORK_ROOT}/issues/{EPISODE_ISSUE}#issuecomment-{comment_id}",
                  run_url=f"{WORK_ROOT}/actions/runs/{run_id}",
                  updated_at=str(comment.get("updated_at", "")))
    return fields


def observe_episode(repo_slug: Optional[str], token: Optional[str]
                    ) -> Tuple[Optional[Dict[str, Any]], str]:
    """Read the latest production episode; never derive Project disposition.

    Args:
        repo_slug: Expected repository identity.
        token: Read-only workflow credential, never a Projects credential.
    """
    if repo_slug != "donb4iu/Kalaxy3" or not token:
        return None, "unavailable: repository identity or read credential absent"
    candidates: List[Dict[str, Any]] = []
    try:
        for page in range(1, 11):
            comments = api_json(
                token, "GET",
                f"/issues/{EPISODE_ISSUE}/comments?per_page=100&page={page}",
                EPISODE_ISSUE,
            )
            if not isinstance(comments, list):
                return None, "unavailable: invalid comment response"
            for comment in comments:
                item = episode_summary(comment)
                if item and item["branch"] == "main":
                    candidates.append(item)
            if len(comments) < 100:
                break
        else:
            return None, "unavailable: comment search incomplete"
    except (EpisodeError, ValueError, TypeError):
        return None, "unavailable: issue observation failed"
    if not candidates:
        return None, "unavailable: no production episode comment observed"
    latest = max(candidates, key=lambda item: item["updated_at"])
    return latest, "observed"


def render_episode(data: Dict[str, Any]) -> str:
    """Render dated source observations; leave work status with its owner.

    Args:
        data: Generated, disposable dashboard projection.
    """
    def esc(value: Any) -> str:
        """Escape all source text before HTML rendering.

        Args:
            value: Source value to render as text.
        """
        return html.escape(str(value), quote=True)

    item = data.get("episode")
    context = (
        '<h2>Work intent and evidence</h2>'
        '<p><a href="' + WORK_ROOT + '/issues/43">Objective #43</a> — '
        'Project-native, participant-independent execution. '
        '<a href="' + PROJECT_URL + '">Open authoritative Project #15</a>.</p>'
        '<p><a href="' + WORK_ROOT + '/issues/45">RACI qualification (#45)</a> · '
        '<a href="' + WORK_ROOT + '/issues/46">End-to-end continuity (#46)</a>. '
        'Read the linked work contracts for current assignments and obligations.</p>'
        '<p>First instrumented work item: <a href="' + WORK_ROOT +
        '/issues/44">#44, Project and RACI readback</a>. '
        '<a href="' + WORK_ROOT +
        '/issues/44#issuecomment-6703559917">Architect acceptance, 7 Nov 2026</a> '
        'is separate from the execution event and does not close the parent.</p>'
    )
    if not item:
        return context + '<p>Episode observation: ' + esc(
            data.get("episode_status", "not acquired")) + '.</p>'
    return (context + '<article><h3>Latest observed production episode</h3>'
            + '<p><strong>Intent:</strong> ' + esc(item["objective"]) + '</p>'
            + '<p><strong>Execution state:</strong> ' + esc(item["status"])
            + ' · recorded ' + esc(item["recorded"]) + '</p>'
            + '<p><strong>Responsibility:</strong> ' + esc(item["raci"]) + '</p>'
            + '<p><strong>Recorded next at that event:</strong> '
            + esc(item["next"]) + '</p>'
            + '<p><strong>Source revision:</strong> <code>'
            + esc(item["source_sha"][:12]) + '</code>. Receipt: <code>'
            + esc(item.get("receipt_sha256") or "not observed") + '</code></p>'
            + '<p><a href="' + esc(item["comment_url"]) + '">Source event</a> · '
            + '<a href="' + esc(item["run_url"]) + '">Actions evidence</a></p>'
            + '<p>Episode state is not Project status, acceptance, current task '
            'assignment, or an Architect decision request. Follow the authoritative '
            'records for subsequent disposition.</p></article>')


def make_projection(repo, repo_slug=None, token=None, generated_at=None):
    now = generated_at or dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        main_sha, branches = branch_snapshot(repo)
        git_state = 'available'
    except (OSError, subprocess.CalledProcessError, ValueError) as ex:
        main_sha, branches = None, []
        git_state = f'unavailable: {type(ex).__name__}'
    prs, pr_state = github_prs(repo_slug, token)
    episode, episode_state = observe_episode(repo_slug, token)
    pr_by_branch = {}
    for pr in prs: pr_by_branch.setdefault(pr['branch'], []).append(pr['number'])
    for branch in branches: branch['open_prs'] = pr_by_branch.get(branch['branch'], [])
    return {'schema_version':'1.0','record_type':'architect-shared-git-observation',
            'generated_at':now, 'source':'remote Git refs and optional GitHub pull requests',
            'repository':repo_slug or 'unspecified', 'main_sha':main_sha,
            'git_status':git_state, 'pr_status':pr_state, 'branches':branches, 'open_pull_requests':prs,
            'episode':episode, 'episode_status':episode_state,
            'workspace_context':'not reported; local-only branches and active workstation branch are unknown',
            'qualification':'Observations only; commit or merge is not runtime proof; absence of observations is not a gate'}



def render(data: Dict[str, Any]) -> str:
    """Render contextual evidence rather than a second Git branch register.

    Args:
        data: Generated projection from Git and issue observations.
    """
    observed = html.escape(str(data["generated_at"]), quote=True)
    baseline = html.escape(str(data["main_sha"] or "Unknown"), quote=True)
    return ('<section aria-label="Shared development activity">'
            '<p><a href="/">Architect operations</a></p>'
            '<p>Projection retrieved: ' + observed + '. Git baseline: '
            + baseline + '.</p>' + render_episode(data)
            + '<p><strong>Live authorities:</strong> <a href="' + WORK_ROOT
            + '/issues">Issues</a> · <a href="' + WORK_ROOT
            + '/pulls">Pull requests</a> · <a href="' + WORK_ROOT
            + '/branches">Branches</a>.</p>'
            '<p>Read-only, dated projection. No change to Project status, '
            'RACI authority, or acceptance; no private Project content.</p></section>')

def publish(out, projection):
    """Atomic replacement of disposable HTML/JSON assets in an explicitly supplied shared static root."""
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    page='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Architect Enabler — development activity</title><style>body{font:16px/1.5 system-ui;max-width:1080px;margin:auto;padding:24px;color:#18283a}td,th{text-align:left;padding:10px;border-bottom:1px solid #ccc}code{word-break:break-all}</style></head><body>'+render(projection)+'</body></html>'
    for name, text in [('git-observations.json',json.dumps(projection,indent=2,ensure_ascii=False)+'\n'),('git-activity.html',page)]:
        destination=out/name; tmp=out/(name+'.tmp')
        tmp.write_text(text,encoding='utf-8');os.replace(tmp,destination)
    return [str(out/'git-observations.json'),str(out/'git-activity.html')]


def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--repository',default=os.getenv('GITHUB_REPOSITORY'));p.add_argument('--no-github-api',action='store_true')
    args=p.parse_args();token=None if args.no_github_api else os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    data=make_projection(args.repo,args.repository,token)
    print(json.dumps({'status':'PROJECTED_NOT_GOVERNED','assets':publish(args.out,data),'main_sha':data['main_sha'],'branch_count':len(data['branches']),'git_status':data['git_status'],'pr_status':data['pr_status']},indent=2))

if __name__=='__main__':main()
