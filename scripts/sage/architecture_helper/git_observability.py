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
from typing import Any, Dict, List, Optional, Tuple, Union

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sage_episode_visibility import EpisodeError, api_json
from work_evidence import associate, render_association
from workbench_sync import observe_sync, render_sync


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

WORK_ISSUES = (43, EPISODE_ISSUE, 45, 46)
ACCEPTANCE_HEADINGS = {
    "acceptance criteria",
    "definition of done",
    "architect-approved project/raci definition of done",
}


def utc_instant(value: Any) -> dt.datetime:
    """Parse an attributed timestamp; never substitute the retrieval time.

    Args:
        value: ISO timestamp from GitHub or the episode producer.
    """
    if not isinstance(value, str) or len(value) > 48:
        raise ValueError("Invalid source timestamp")
    instant = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if instant.utcoffset() is None:
        raise ValueError("Source timestamp lacks timezone")
    return instant.astimezone(dt.timezone.utc)


def checklist_counts(body: Any) -> Optional[Dict[str, int]]:
    """Count literal task items in named acceptance sections, not other prose.

    Args:
        body: Issue body; used transiently and never stored in the projection.
    """
    if not isinstance(body, str):
        return None
    body = re.sub(r"<!--.*?(?:-->|\Z)", "", body, flags=re.S)
    fence = ""
    section = 0
    total = checked = 0
    for line in body.splitlines():
        if fence:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) +
                            r"{" + str(len(fence)) + r",} *", line):
                fence = ""
            continue
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if opening:
            fence = opening[1]
            continue
        heading = re.fullmatch(r" {0,3}(#{1,6}) +(.+?) *#* *", line)
        if heading:
            level = len(heading[1])
            if section and level <= section:
                section = 0
            if heading[2].strip().rstrip(":").casefold() in ACCEPTANCE_HEADINGS:
                section = level
            continue
        item = re.match(r"^ {0,3}[-*+] +\[([ xX])\] +\S", line)
        if section and item:
            total += 1
            checked += item[1].casefold() == "x"
    if not total:
        return None
    return {"recorded": total, "checked": checked, "unchecked": total - checked}


def normalize_work_issue(raw: Any, number: int) -> Dict[str, Any]:
    """Keep minimal repo-visible issue metadata, not Project or acceptance facts.

    Args:
        raw: Response from the fixed repository Issue GET endpoint.
        number: Expected work-contract issue number.
    """
    url = f"{WORK_ROOT}/issues/{number}"
    if (number not in WORK_ISSUES or not isinstance(raw, dict)
            or type(raw.get("number")) is not int or raw["number"] != number
            or raw.get("html_url") != url or "pull_request" in raw
            or type(raw.get("id")) is not int or raw["id"] <= 0
            or raw.get("state") not in ("open", "closed")):
        raise ValueError("Issue identity or state not established")
    title = raw.get("title")
    if not isinstance(title, str) or not title.strip() or len(title) > 256:
        raise ValueError("Issue title unavailable")
    utc_instant(raw.get("updated_at"))
    people = raw.get("assignees")
    assignees = None
    if isinstance(people, list) and len(people) <= 10 and all(
        isinstance(person, dict) and isinstance(person.get("login"), str)
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}(?:\[bot\])?",
                         person["login"])
        for person in people
    ):
        assignees = [person["login"] for person in people]
    return {
        "issue_number": number, "issue_url": url, "observation": "observed",
        "title": title, "issue_state": raw["state"],
        "issue_updated_at": raw["updated_at"], "assignees": assignees,
        "acceptance_checklist": checklist_counts(raw.get("body")),
        "retrieved_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    }


def observe_work_issues(repo_slug: Optional[str], token: Optional[str]
                        ) -> List[Dict[str, Any]]:
    """Read only the four existing linked Issues using the ordinary repo token.

    Args:
        repo_slug: Expected repository identity.
        token: Job-scoped repository credential; never a Projects credential.
    """
    result = []
    for number in WORK_ISSUES:
        missing = {
            "issue_number": number, "issue_url": f"{WORK_ROOT}/issues/{number}",
            "observation": "unavailable",
        }
        if repo_slug != "donb4iu/Kalaxy3" or not token:
            result.append({**missing, "reason": "repository read not configured"})
            continue
        try:
            raw = api_json(token, "GET", f"/issues/{number}", number)
            result.append(normalize_work_issue(raw, number))
        except (EpisodeError, ValueError, TypeError):
            result.append({**missing, "reason": "issue read or identity failed"})
    return result


def escape(value: Any) -> str:
    """Escape source-provided text for static HTML.

    Args:
        value: Display value, never trusted markup.
    """
    return html.escape(str(value), quote=True)


def render_work_issue(item: Dict[str, Any]) -> str:
    """Render minimal issue metadata with its canonical source link.

    Args:
        item: Normalized bounded issue observation.
    """
    number = item["issue_number"]
    url = f"{WORK_ROOT}/issues/{number}"
    if item.get("observation") != "observed":
        return (f'<article class="work-item"><h3><a href="{url}">Issue #{number}'
                '</a></h3><p>Issue observation unavailable. Open its source.</p>'
                '</article>')
    count = item["acceptance_checklist"]
    checklist = ("No supported acceptance checklist observed" if count is None
                 else f"{count['unchecked']} unchecked of {count['recorded']} "
                 "recorded acceptance checklist items")
    assignees = item["assignees"]
    assigned = ("not retrieved" if assignees is None
                else ", ".join(assignees) or "none listed")
    return (f'<article class="work-item"><h3><a href="{url}">#{number} · '
            + escape(item["title"]) + '</a></h3>'
            + '<p><strong>Issue state:</strong> ' + escape(item["issue_state"])
            + ' · updated ' + escape(item["issue_updated_at"]) + '</p>'
            + '<p><strong>Issue assignees:</strong> ' + escape(assigned) + '</p>'
            + '<p><strong>Checklist:</strong> ' + escape(checklist) + '</p>'
            + '<p class="context">Retrieved ' + escape(item["retrieved_at_utc"])
            + '. Open the Issue for the actual obligations.</p></article>')


def render_work_issues(data: Dict[str, Any]) -> str:
    """Display the existing linked contracts without a duplicate backlog.

    Args:
        data: Disposable projection; never authoritative work disposition.
    """
    items = data.get("work_issues")
    header = (
        '<h2>Work disposition and outstanding obligations</h2>'
        '<p><a href="' + PROJECT_URL + '">Open Project #15 for current '
        'disposition and priority</a>. Project fields are not retrieved '
        'by this projection.</p>'
        '<p class="context">Scoped to the four linked Issues #43–#46, not a '
        'complete Project inventory. Issue state is not Project status; '
        'Issue assignees are not verified RACI assignments. Checklist '
        'counts describe source checkboxes, not independent acceptance.</p>'
    )
    if not items:
        return header + '<p>Issue metadata not acquired in this artifact.</p>'
    return header + '<div class="work-grid">' + ''.join(
        render_work_issue(item) for item in items) + '</div>'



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
    owner, body = comment.get("user"), comment.get("body")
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
    try:
        utc_instant(fields["recorded"])
        utc_instant(comment.get("updated_at"))
    except ValueError:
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
    if len({item["episode_id"] for item in candidates}) != len(candidates):
        return None, "unavailable: ambiguous episode identity"
    latest = max(candidates, key=lambda item: utc_instant(item["recorded"]))
    return latest, "observed"


def render_episode(data: Dict[str, Any]) -> str:
    """Render dated source observations; leave work status with its owner.

    Args:
        data: Generated, disposable dashboard projection.
    """
    item = data.get("episode")
    context = (
        '<h2>Execution evidence and decisions</h2>'
        '<p>Initial instrumented work item: <a href="' + WORK_ROOT +
        '/issues/44">#44, Project and RACI readback</a>. '
        '<a href="' + WORK_ROOT +
        '/issues/44#issuecomment-6703559917">Architect acceptance, 7 Nov 2026</a>'
        ' is separate from the execution event and does not close the parent. '
        '<a href="' + PROJECT_URL + '">Current Project disposition</a>.</p>'
        '<p><strong>Architect decision required:</strong> Not established by '
        'the available episode evidence. Missing evidence and blocked '
        'execution do not themselves constitute an Architect escalation.</p>'
    )
    if not item:
        return context + '<p>Episode observation: ' + escape(
            data.get("episode_status", "not acquired")) + '.</p>'
    return (context + '<article><h3>Latest observed production episode</h3>'
            + '<p><strong>Recorded intent:</strong> ' + escape(item["objective"]) + '</p>'
            + '<p><strong>Execution state:</strong> ' + escape(item["status"])
            + ' · recorded ' + escape(item["recorded"]) + '</p>'
            + '<p><strong>Recorded RACI:</strong> ' + escape(item["raci"]) + '</p>'
            + '<p><strong>Recorded next action at that event:</strong> '
            + escape(item["next"]) + '</p>'
            + '<p><strong>Source revision:</strong> <code>'
            + escape(item["source_sha"][:12]) + '</code>. Receipt: <code>'
            + escape(item.get("receipt_sha256") or "not observed") + '</code></p>'
            + '<p><a href="' + escape(item["comment_url"]) + '">Source event</a> · '
            + '<a href="' + escape(item["run_url"]) + '">Actions evidence</a></p>'
            + '<p>Episode state is not Project status, acceptance, current task '
            'assignment, or an Architect decision request. Follow the authoritative '
            'records for subsequent disposition.</p></article>')


def make_projection(
    repo: Union[Path, str], repo_slug: Optional[str] = None,
    token: Optional[str] = None, generated_at: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a disposable, attributed Git and Issue observation.

    Args:
        repo: Existing repository checkout.
        repo_slug: Expected GitHub repository identity.
        token: Ordinary repository read credential.
        generated_at: Optional observation timestamp for deterministic tests.
    """
    now = generated_at or dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        main_sha, branches = branch_snapshot(repo)
        git_state = 'available'
    except (OSError, subprocess.CalledProcessError, ValueError) as ex:
        main_sha, branches = None, []
        git_state = f'unavailable: {type(ex).__name__}'
    prs, pr_state = github_prs(repo_slug, token)
    episode, episode_state = observe_episode(repo_slug, token)
    work_issues = observe_work_issues(repo_slug, token)
    pr_by_branch = {}
    for pr in prs: pr_by_branch.setdefault(pr['branch'], []).append(pr['number'])
    for branch in branches: branch['open_prs'] = pr_by_branch.get(branch['branch'], [])
    return {'schema_version':'1.0','record_type':'architect-shared-git-observation',
            'generated_at':now, 'source':'remote Git refs and optional GitHub PR and Issue observations',
            'repository':repo_slug or 'unspecified', 'main_sha':main_sha,
            'git_status':git_state, 'pr_status':pr_state, 'branches':branches, 'open_pull_requests':prs,
            'episode':episode, 'episode_status':episode_state,
            'work_issues':work_issues, 'project_disposition':'not_retrieved',
            'architect_decision_observation':'not_established',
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
            + baseline + '.</p>' + render_work_issues(data)
            + render_episode(data)
            + render_association(data)
            + render_sync(data)
            + '<p><strong>Live authorities:</strong> <a href="' + WORK_ROOT
            + '/issues">Issues</a> · <a href="' + WORK_ROOT
            + '/pulls">Pull requests</a> · <a href="' + WORK_ROOT
            + '/branches">Branches</a>.</p>'
            '<p>Read-only, dated projection. No change to Project status, '
            'RACI authority, or acceptance; no private Project content.</p></section>')

def publish(out: Union[Path, str], projection: Dict[str, Any]) -> List[str]:
    """Atomically replace the two existing disposable projection assets.

    Args:
        out: Explicit static publication candidate directory.
        projection: Source-attributed observations.
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    page = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>SAGE — work disposition and decisions</title><style>'
        'body{font:16px/1.5 system-ui;max-width:1080px;margin:auto;'
        'padding:24px;color:#18283a}'
        'code{word-break:break-all}'
        '.work-grid{display:grid;grid-template-columns:'
        'repeat(auto-fit,minmax(min(270px,100%),1fr));gap:14px}'
        '.work-item{border:1px solid #c7d1da;border-radius:10px;'
        'padding:14px;background:#f7f9fb}'
        '.work-item h3{font-size:1.05rem;margin-top:0}'
        '.context{font-size:.9rem;color:#495766}'
        'a{color:#165384}</style></head><body>'
        + render(projection) + '</body></html>'
    )
    for name, value in (
        ('git-observations.json',
         json.dumps(projection, indent=2, ensure_ascii=False) + '\n'),
        ('git-activity.html', page),
    ):
        destination = out / name
        tmp = out / (name + '.tmp')
        tmp.write_text(value, encoding='utf-8')
        os.replace(tmp, destination)
    return [str(out / 'git-observations.json'), str(out / 'git-activity.html')]


def main():
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--repository',default=os.getenv('GITHUB_REPOSITORY'));p.add_argument('--no-github-api',action='store_true')
    p.add_argument('--linked-evidence', action='store_true')
    p.add_argument('--private-project-readback', type=Path)
    p.add_argument('--evidence-pr', type=int)
    p.add_argument('--evidence-dir', type=Path)
    p.add_argument('--project-readback', type=Path)
    args=p.parse_args();token=None if args.no_github_api else os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    data=make_projection(args.repo,args.repository,token)
    if args.linked_evidence:
        if args.repository != 'donb4iu/Kalaxy3' or args.no_github_api:
            p.error('Linked evidence requires Kalaxy3 GitHub access')
        data['workbench_sync'] = observe_sync(
            token, args.private_project_readback)
    elif args.private_project_readback:
        p.error('Private Project readback requires linked evidence')
    if args.evidence_pr is not None:
        if (args.evidence_pr <= 0 or not args.evidence_dir
                or not args.project_readback or args.no_github_api
                or args.repository != 'donb4iu/Kalaxy3'):
            p.error('Evidence inputs require the Kalaxy3 repo and paths')
        data['work_evidence'] = associate(
            args.evidence_pr, token, args.evidence_dir,
            args.project_readback)
        data['publication_authority'] = 'none'
    print(json.dumps({'status':'PROJECTED_NOT_GOVERNED','assets':publish(args.out,data),'main_sha':data['main_sha'],'branch_count':len(data['branches']),'git_status':data['git_status'],'pr_status':data['pr_status']},indent=2))

if __name__=='__main__':main()
