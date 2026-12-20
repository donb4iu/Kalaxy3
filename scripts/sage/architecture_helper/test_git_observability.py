import json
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


    def test_episode_source_and_boundary(self) -> None:
        """Accept only attributed production events for the configured issue."""
        event = {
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

if __name__=='__main__':unittest.main()
