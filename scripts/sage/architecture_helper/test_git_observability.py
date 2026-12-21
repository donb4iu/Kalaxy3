import json
from contextlib import contextmanager
from io import BytesIO
from typing import Any, Dict, Iterator
from urllib.request import Request
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import git_observability as g

class GitProjectionTests(unittest.TestCase):
    def test_integration_and_wip(self):
        with patch.object(g,'branch_snapshot',return_value=('a'*40,[{'branch':'main','sha':'a'*40,'commit_time':'x','subject':'merged','ahead':0,'behind':0,'integrated':True},{'branch':'feature/one','sha':'b'*40,'commit_time':'x','subject':'work','ahead':2,'behind':1,'integrated':False}])),patch.object(g,'github_prs',return_value=([{'number':8,'branch':'feature/one','title':'work','url':'https://example.com','base':'main','draft':False,'updated_at':'x'}],'available')):
            d=g.make_projection('.',generated_at='2026-10-18T10:00:00Z')
        self.assertEqual(d['main_sha'],'a'*40)
        self.assertEqual(d['branches'][1]['open_prs'],[8])
        self.assertIn('/branches',g.render(d))
        self.assertNotIn('feature/one',g.render(d))
        self.assertNotIn('runtime proven',g.render(d).lower())
    def test_no_pr_credentials_is_not_gate(self):
        with patch.object(g,'branch_snapshot',return_value=('a'*40,[])):
            d=g.make_projection('.',repo_slug='owner/repo',token=None)
        self.assertIn('unavailable',d['pr_status'])
    def test_git_failure_is_not_gate(self):
        with patch.object(g,'branch_snapshot',side_effect=__import__('subprocess').CalledProcessError(1,['git'])),patch.object(g,'github_prs',return_value=([],'unavailable')):
            d=g.make_projection('.')
        with tempfile.TemporaryDirectory() as t:
            files=g.publish(t,d)
            self.assertTrue(all(Path(x).is_file() for x in files))
            self.assertIn('unavailable',json.loads(Path(files[0]).read_text())['git_status'])
    def test_escape_untrusted_branch_and_subject(self):
        d={'generated_at':'now','main_sha':None,'git_status':'available','pr_status':'available','workspace_context':'unknown','qualification':'observation', 'branches':[{'branch':'<script>alert(1)</script>','sha':'a'*40,'ahead':0,'behind':1,'integrated':False,'open_prs':[]}]}
        output=g.render(d)
        self.assertNotIn('<script>',output)
        self.assertNotIn('&lt;script&gt;',output)
    def test_atomically_publish_same_names(self):
        d={'generated_at':'now','main_sha':None,'git_status':'unavailable','pr_status':'unavailable','workspace_context':'unknown','qualification':'observation','branches':[]}
        with tempfile.TemporaryDirectory() as t:
            g.publish(t,d); g.publish(t,d)
            self.assertFalse(list(Path(t).glob('*.tmp')))
    def test_workspace_context_is_unknown(self):
        with patch.object(g,'branch_snapshot',return_value=('a'*40,[])),patch.object(g,'github_prs',return_value=([],'unavailable')):
            d=g.make_projection('.')
        self.assertIn('not reported',d['workspace_context'])


    def event_comment(self) -> Dict[str, Any]:
        """Return the attributed production episode fixture."""
        return {
            "user": {"login": "github-actions[bot]", "type": "Bot"},
            "id": 123, "updated_at": "2026-11-07T05:18:02Z",
            "body": "\n".join([
                "<!-- sage-objective-episode:v1:123456-1 -->",
                "**Project:** [#15](https://github.com/users/donb4iu/projects/15) "
                "· **Issue:** [#44](https://github.com/donb4iu/Kalaxy3/issues/44) "
                "· **Episode:** `123456-1`",
                "**Objective:** Test <script>opaque</script>",
                "**Status:** `observed` · **Phase:** `finish`",
                "**RACI:** Responsible: operator; Accountable: Architect",
                "**Source:** `" + "a" * 40 + "` on `main`",
                "**Actor:** `test-actor` · **Recorded:** 2026-11-07T05:18:02Z",
                "**Evidence:** Receipt SHA-256 `" + "b" * 64 + "`",
                "**Next:** Independent audit",
                "**Actions:** https://github.com/donb4iu/Kalaxy3/actions/runs/123456",
            ]),
        }
    def test_episode_source_and_boundary(self) -> None:
        """Accept only attributed production events for the configured issue."""
        event = self.event_comment()
        parsed = g.episode_summary(event)
        self.assertEqual(parsed["status"], "observed")
        self.assertTrue(parsed["comment_url"].endswith("#issuecomment-123"))
        output = g.render_episode({"episode": parsed})
        self.assertIn("&lt;script&gt;", output)
        self.assertNotIn("<script>", output)
        self.assertIn("not Project status", output)
        with patch.object(g, "api_json", return_value=[event]) as api:
            item, state = g.observe_episode("donb4iu/Kalaxy3", "read-only")
        self.assertEqual(state, "observed")
        self.assertEqual(item, parsed)
        self.assertEqual(api.call_args.args[1], "GET")
        original = event["body"]
        event["body"] = original.replace("b" * 64, "invalid")
        self.assertIsNone(g.episode_summary(event))
        event["body"] = original.replace("`main`", "`qualification/test`")
        self.assertIsNone(g.episode_summary(event))
        event["body"] = original
        event["user"]["login"] = "some-user"
        self.assertIsNone(g.episode_summary(event))
        with patch.object(g, "api_json") as api:
            item, state = g.observe_episode("donb4iu/Kalaxy3", None)
        self.assertIsNone(item)
        self.assertIn("unavailable", state)
        api.assert_not_called()

    def test_episode_chronology_and_ambiguity(self) -> None:
        """Select by recorded event time, not last edit; reject duplicate IDs."""
        event = self.event_comment()
        older = {**event, "id": 124, "updated_at": "2026-12-19T12:00:00Z",
                 "body": event["body"].replace("123456", "123455").replace(
                     "2026-11-07T05:18:02Z", "2026-11-06T05:18:02Z")}
        with patch.object(g, "api_json", return_value=[event, older]):
            latest, state = g.observe_episode("donb4iu/Kalaxy3", "read-only")
        self.assertEqual(state, "observed")
        self.assertEqual(latest["episode_id"], "123456-1")
        with patch.object(g, "api_json", return_value=[event, {**event, "id": 125}]):
            latest, state = g.observe_episode("donb4iu/Kalaxy3", "read-only")
        self.assertIsNone(latest)
        self.assertIn("ambiguous", state)

    def test_episode_unavailable_is_not_work_disposition(self) -> None:
        """Render absence explicitly and retain authoritative navigation."""
        output = g.render_episode({"episode_status": "unavailable"})
        self.assertIn("unavailable", output)
        self.assertIn("https://github.com/users/donb4iu/projects/15", output)
        self.assertNotIn("Latest observed production episode", output)


    def test_generated_assets_pass_native_publication_checker(self) -> None:
        """Check actual producer bytes against the repository publication gate."""
        root = Path(__file__).resolve().parents[3]
        verifier = root / (
            "infrastructure/k3s-homelab/cloudflare/"
            "verify-git-observability-artifact.py"
        )
        episode = {
            "objective": "Project and RACI readback", "status": "observed",
            "recorded": "2026-11-07T05:18:02Z",
            "raci": "Responsible: operator; Accountable: Architect",
            "next": "Independent receipt audit",
            "source_sha": "a" * 40,
            "receipt_sha256": "b" * 64,
            "comment_url": "https://github.com/donb4iu/Kalaxy3/issues/44#issuecomment-123",
            "run_url": "https://github.com/donb4iu/Kalaxy3/actions/runs/123",
        }
        for observed in (True, False):
            with self.subTest(observed=observed), tempfile.TemporaryDirectory() as td:
                projection = {
                    "schema_version": "1.0",
                    "record_type": "architect-shared-git-observation",
                    "generated_at": "2026-12-19T00:00:00Z",
                    "main_sha": "c" * 40, "git_status": "available",
                    "branches": [], "episode": episode if observed else None,
                    "episode_status": "observed" if observed else "unavailable",
                }
                g.publish(td, projection)
                command = [sys.executable, str(verifier), td]
                result = subprocess.run(command, check=True, text=True,
                                        capture_output=True)
                receipt = json.loads(result.stdout)
                self.assertEqual(receipt["status"], "publication-input-validated")
                self.assertEqual(receipt["main_sha"], projection["main_sha"])
                markup = Path(td, "git-activity.html").read_text()
                self.assertEqual("Latest observed production episode" in markup,
                                 observed)
                self.assertNotIn("<table", markup)
                Path(td, "git-activity.html").write_text(
                    markup.replace("Shared development activity", "invalid"))
                denied = subprocess.run(command, text=True, capture_output=True)
                self.assertNotEqual(denied.returncode, 0)
                self.assertIn("unexpected static HTML", denied.stderr)

    def work_issue(self, number: int = 44) -> Dict[str, Any]:
        """Return an attributed fixture; private text must not be projected.

        Args:
            number: Linked GitHub Issue number.
        """
        return {
            "id": number + 1000, "number": number,
            "html_url": f"{g.WORK_ROOT}/issues/{number}",
            "title": "Objective <script>unsafe()</script>", "state": "open",
            "updated_at": "2026-12-20T18:00:00Z",
            "assignees": [{"login": "example-user", "email": "PRIVATE_EMAIL"}],
            "body": (
                "## Other tasks\n- [ ] ignored\n"
                "## Architect-approved Project/RACI Definition of Done\n"
                "- [ ] PRIVATE_OBLIGATION\n"
                "- [x] PRIVATE_COMPLETED\n"
                "<!--\n- [ ] hidden\n-->\n"
                "```text\n- [ ] code\n```\n"
                "> - [ ] quotation\n"
                "### Evidence\n- [X] PRIVATE_COMPLETED_2\n"
                "## Notes\n- [ ] unrelated\n"
            ),
            "private_project_field": "PRIVATE_PROJECT_VALUE",
        }

    def test_literal_checklist_only(self) -> None:
        """Count visible named-section checkboxes, never all task-like prose."""
        body = self.work_issue()["body"]
        self.assertEqual(g.checklist_counts(body),
                         {"recorded": 3, "checked": 2, "unchecked": 1})
        self.assertIsNone(g.checklist_counts("## Notes\n- [ ] task"))
        self.assertIsNone(g.checklist_counts(None))
        self.assertIsNone(g.checklist_counts(
            "~~~md\n## Acceptance criteria\n- [ ] example\n~~~~"))
        self.assertEqual(g.checklist_counts(
            "## Acceptance criteria:\n- [x] checked"),
            {"recorded": 1, "checked": 1, "unchecked": 0})

    def test_minimal_issue_observation(self) -> None:
        """Persist only bounded metadata, timestamp and literal counts."""
        item = g.normalize_work_issue(self.work_issue(), 44)
        self.assertEqual(item["issue_state"], "open")
        self.assertEqual(item["assignees"], ["example-user"])
        self.assertIsNotNone(g.utc_instant(item["retrieved_at_utc"]))
        data = json.dumps(item)
        self.assertNotIn("PRIVATE_", data)
        self.assertNotIn('"body"', data)
        self.assertNotIn('"project_status"', data)
        markup = g.render_work_issue(item)
        self.assertIn("1 unchecked of 3", markup)
        self.assertIn("example-user", markup)
        self.assertIn("&lt;script&gt;", markup)
        self.assertNotIn("<script>", markup)
        self.assertNotIn("PRIVATE_", markup)

    def test_issue_identity_and_unknown_metadata(self) -> None:
        """Reject wrong source identities and retain unknown assignment."""
        raw = self.work_issue()
        for invalid in (
            {"html_url": "https://evil.invalid/issues/44"},
            {"number": 43}, {"pull_request": {}}, {"id": True},
            {"state": "done"}, {"updated_at": "invalid"},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                g.normalize_work_issue({**raw, **invalid}, 44)
        item = g.normalize_work_issue({**raw, "assignees": None}, 44)
        self.assertIsNone(item["assignees"])
        self.assertIn("not retrieved", g.render_work_issue(item))

    def test_partial_read_does_not_invent_state(self) -> None:
        """One missing Issue cannot fabricate disposition or block the others."""
        def read(token: str, method: str, path: str,
                 number: int) -> Dict[str, Any]:
            """Emulate the fixed reader for these fixture inputs.

            Args:
                token: Synthetic test token.
                method: Expected GET method.
                path: Exact expected Issue path.
                number: Expected Issue number.
            """
            self.assertEqual(token, "fixture-only")
            self.assertEqual(method, "GET")
            self.assertEqual(path, f"/issues/{number}")
            if number == 45:
                raise g.EpisodeError("fixture unavailable")
            return self.work_issue(number)

        with patch.object(g, "api_json", side_effect=read) as api:
            items = g.observe_work_issues("donb4iu/Kalaxy3", "fixture-only")
            self.assertEqual(api.call_count, 4)
        self.assertEqual([i["issue_number"] for i in items], list(g.WORK_ISSUES))
        self.assertEqual(items[2]["observation"], "unavailable")
        self.assertNotIn("issue_state", items[2])
        self.assertEqual(items[3]["observation"], "observed")
        with patch.object(g, "api_json") as api:
            missing = g.observe_work_issues("donb4iu/Kalaxy3", None)
        api.assert_not_called()
        self.assertTrue(all(i["observation"] == "unavailable" for i in missing))

    def test_producer_preserves_decision_boundary(self) -> None:
        """Even closed Issues and all checked boxes cannot invent approval."""
        @contextmanager
        def transport(request: Request, timeout: int) -> Iterator[BytesIO]:
            """Supply fixture responses at the real bounded transport seam.

            Args:
                request: Actual repository reader request.
                timeout: Bounded transport timeout.
            """
            self.assertEqual(request.get_method(), "GET")
            self.assertEqual(timeout, 20)
            if "/comments?" in request.full_url:
                value = []
            else:
                number = int(request.full_url.rsplit("/", 1)[1])
                value = self.work_issue(number)
                if number == 44:
                    value.update(state="closed",
                                 body="## Acceptance criteria\n- [x] done")
            yield BytesIO(json.dumps(value).encode())

        with patch.object(g, "branch_snapshot", return_value=("a"*40, [])), \
                patch.object(g, "github_prs", return_value=([], "available")), \
                patch("sage_episode_visibility.urlopen", side_effect=transport) as api:
            projection = g.make_projection(".", "donb4iu/Kalaxy3", "fixture")
        self.assertEqual(api.call_count, 5)
        self.assertEqual(projection["architect_decision_observation"], "not_established")
        self.assertEqual(projection["project_disposition"], "not_retrieved")
        self.assertIn("not independent acceptance", g.render(projection))
        self.assertIn("Architect decision required:</strong> Not established",
                      g.render(projection))
        self.assertIn("0 unchecked of 1", g.render(projection))
        self.assertIn(g.PROJECT_URL, g.render(projection))
        with tempfile.TemporaryDirectory() as td:
            g.publish(td, projection)
            verifier = Path(__file__).resolve().parents[3] / (
                "infrastructure/k3s-homelab/cloudflare/"
                "verify-git-observability-artifact.py"
            )
            result = subprocess.run([sys.executable, str(verifier), td],
                                    check=True, text=True, capture_output=True)
            self.assertEqual(json.loads(result.stdout)["status"],
                             "publication-input-validated")


if __name__=='__main__':unittest.main()
