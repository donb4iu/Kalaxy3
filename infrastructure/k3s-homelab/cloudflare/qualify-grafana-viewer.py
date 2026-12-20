"""Qualify Grafana Viewer mapping on an isolated GitHub-hosted runner."""
import base64
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

IMAGE = (
    "docker.io/grafana/grafana@sha256:"
    "7cb8c64c4d57a57e734073f3cc94620adb24a0acb929bd80ba9f14017e3a975b"
)
ISSUER = "https://sage-qualification.invalid"
AUDIENCE = "sage-grafana-viewer-fixture"
DASHBOARD = "sage-qualification-fixture"
HEADER = "Cf-Access-Jwt-Assertion"
# No real Cloudflare identity, signing key, account, or production data.


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keep every test request bound to its loopback destination."""

    def redirect_request(self, req: urllib.request.Request, fp: Any,
                         code: int, msg: str, headers: Any,
                         newurl: str) -> None:
        """Reject any redirected request.

        Args:
            req: Original request.
            fp: Original response stream.
            code: Redirect status.
            msg: HTTP status text.
            headers: Response headers.
            newurl: Proposed destination.
        """
        return None


OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}), NoRedirect())


def require(value: Any, message: str) -> None:
    """Require a test condition.

    Args:
        value: Truthy test result.
        message: Failure disposition.
    """
    if not value:
        raise RuntimeError(message)


def command(args: List[str], data: Optional[bytes] = None,
            timeout: int = 30) -> bytes:
    """Execute a local command without leaking subprocess output.

    Args:
        args: Exact command arguments.
        data: Optional input bytes.
        timeout: Command deadline in seconds.
    """
    result = subprocess.run(
        args, input=data, capture_output=True, timeout=timeout)
    require(result.returncode == 0,
            f"{args[0]} operation failed (exit {result.returncode})")
    return result.stdout


def runner_docker() -> List[str]:
    """Require the authorized GitHub-hosted Linux qualification boundary."""
    require(os.environ.get("GITHUB_ACTIONS") == "true",
            "This test must run in GitHub Actions, not on a controller.")
    require(os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
            and os.environ.get("RUNNER_OS") == "Linux"
            and sys.platform.startswith("linux"),
            "GitHub-hosted Linux runner required.")
    require(os.environ.get("GITHUB_REPOSITORY") == "donb4iu/Kalaxy3"
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF", "").startswith(
                "refs/heads/qualification/sage-grafana-viewer-"),
            "Not the authorized qualification branch.")
    require(shutil.which("docker") and shutil.which("openssl"),
            "Docker or OpenSSL unavailable on the hosted runner.")
    require(not os.environ.get("DOCKER_HOST")
            and not os.environ.get("DOCKER_CONTEXT"),
            "Docker endpoint override present; refusing.")
    require(Path("/var/run/docker.sock").is_socket(),
            "Local runner Docker socket unavailable.")
    docker = ["docker", "--host", "unix:///var/run/docker.sock"]
    command([*docker, "info", "--format", "{{.ServerVersion}}"])
    print("PASS: GitHub-hosted Linux runner, local Docker socket", flush=True)
    return docker


def b64(data: bytes) -> str:
    """Encode bytes for a JWT segment.

    Args:
        data: Binary input.
    """
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def make_keys(directory: Path) -> Tuple[Path, Path]:
    """Generate an ephemeral RSA fixture key pair.

    Args:
        directory: Temporary private fixture directory.
    """
    private = directory / "fixture-private.pem"
    public = directory / "fixture-public.pem"
    command(["openssl", "genpkey", "-algorithm", "RSA",
             "-pkeyopt", "rsa_keygen_bits:2048", "-out", str(private)])
    private.chmod(0o600)
    command(["openssl", "pkey", "-in", str(private), "-pubout",
             "-out", str(public)])
    public.chmod(0o644)
    return private, public


def token(private: Path, updates: Optional[Dict[str, Any]] = None) -> str:
    """Sign synthetic claims for positive and negative test cases.

    Args:
        private: Ephemeral private key.
        updates: Overrides for a negative or escalation attempt.
    """
    now = int(time.time())
    claims = {"iss": ISSUER, "aud": [AUDIENCE], "iat": now,
              "nbf": now - 2, "exp": now + 900,
              "sub": "sage-fixture-observer",
              "email": "observer@example.invalid"}
    claims.update(updates or {})
    payload = b64(json.dumps(claims).encode())
    message = (b64(b'{"alg":"RS256","typ":"JWT"}') + "." + payload).encode()
    signature = command(["openssl", "dgst", "-sha256", "-sign", str(private)],
                        data=message)
    return message.decode() + "." + b64(signature)


def api(origin: str, path: str, headers: Optional[Dict[str, str]] = None,
        method: str = "GET", payload: Optional[Dict[str, Any]] = None
        ) -> Tuple[int, Any]:
    """Call only the disposable loopback Grafana API.

    Args:
        origin: Verified local Grafana origin.
        path: Native API path.
        headers: Synthetic authorization headers.
        method: HTTP method.
        payload: Optional synthetic test fixture.
    """
    require(origin.startswith("http://127.0.0.1:"),
            "Fixture request destination is not loopback.")
    hdrs = {"Content-Type": "application/json", **(headers or {})}
    body = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(origin + path, headers=hdrs,
                                 method=method, data=body)
    try:
        with OPENER.open(req, timeout=6) as response:
            raw, status = response.read(1_000_000), response.status
    except urllib.error.HTTPError as error:
        raw, status = error.read(1_000_000), error.code
    try:
        parsed = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        parsed = None
    return status, parsed


def fixture_config(directory: Path, password: str) -> Path:
    """Write only synthetic Grafana qualification settings.

    Args:
        directory: Private temporary location.
        password: Random disposable Grafana administrator password.
    """
    settings = {
        "GF_SECURITY_ADMIN_USER": "fixture-admin",
        "GF_SECURITY_ADMIN_PASSWORD": password,
        "GF_AUTH_ANONYMOUS_ENABLED": "false",
        "GF_AUTH_BASIC_ENABLED": "true",
        "GF_AUTH_JWT_ENABLED": "true",
        "GF_AUTH_JWT_HEADER_NAME": HEADER,
        "GF_AUTH_JWT_KEY_FILE": "/etc/grafana/sage-fixture-public.pem",
        "GF_AUTH_JWT_EMAIL_CLAIM": "email",
        "GF_AUTH_JWT_USERNAME_CLAIM": "sub",
        "GF_AUTH_JWT_AUTO_SIGN_UP": "true",
        "GF_AUTH_JWT_EXPECT_CLAIMS": json.dumps(
            {"iss": ISSUER, "aud": [AUDIENCE]}, separators=(",", ":")),
        "GF_AUTH_JWT_ROLE_ATTRIBUTE_PATH": "'Viewer'",
        "GF_AUTH_JWT_ROLE_ATTRIBUTE_STRICT": "true",
        "GF_AUTH_JWT_ALLOW_ASSIGN_GRAFANA_ADMIN": "false",
        "GF_AUTH_JWT_SKIP_ORG_ROLE_SYNC": "false",
        "GF_AUTH_JWT_URL_LOGIN": "false",
        "GF_USERS_ALLOW_SIGN_UP": "false",
        "GF_USERS_AUTO_ASSIGN_ORG_ROLE": "Viewer",
        "GF_ANALYTICS_REPORTING_ENABLED": "false",
        "GF_ANALYTICS_CHECK_FOR_UPDATES": "false",
        "GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES": "false",
    }
    path = directory / "fixture.env"
    path.write_text(
        "".join(f"{key}={value}\n" for key, value in settings.items()))
    path.chmod(0o600)
    return path


def start(docker: List[str], name: str, public: Path, envfile: Path) -> str:
    """Launch an ephemeral non-production container on loopback.

    Args:
        docker: Explicit local Docker context command.
        name: Unique owned fixture name.
        public: Public test key (only file mounted from host).
        envfile: Synthetic instance configuration.
    """
    print("Resolving official Grafana image on the disposable runner.",
          flush=True)
    command([*docker, "pull", IMAGE], timeout=600)
    identity = command([*docker, "image", "inspect", IMAGE, "--format",
                        "{{.Id}}"]).decode().strip()
    digests = command([*docker, "image", "inspect", identity, "--format",
                       "{{json .RepoDigests}}"]).decode().strip()
    print("Fixture image identity:", identity, flush=True)
    print("Resolved image repository digests:", digests, flush=True)
    print("This is native-version proof, not production platform-digest proof.",
          flush=True)
    command([*docker, "run", "--detach", "--rm", "--name", name,
             "--label", "kalaxy3.sage.fixture=viewer-qualification",
             "--cidfile", str(envfile.parent / "fixture.cid"),
             "--publish", "127.0.0.1::3000", "--cap-drop=ALL",
             "--security-opt", "no-new-privileges", "--env-file", str(envfile),
             "--mount", f"type=bind,src={public},"
             "dst=/etc/grafana/sage-fixture-public.pem,readonly",
             identity], timeout=90)
    binding = command([*docker, "port", name, "3000/tcp"]).decode().strip()
    require(binding.startswith("127.0.0.1:") and "\n" not in binding,
            "Fixture did not bind exclusively to loopback.")
    return "http://" + binding


def check(status: int, expected: Tuple[int, ...], label: str) -> None:
    """Require and report one exact HTTP disposition.

    Args:
        status: Observed HTTP status.
        expected: Permitted statuses.
        label: Test description.
    """
    require(status in expected, f"{label}: unexpected HTTP {status}")
    print(f"PASS: {label} (HTTP {status})", flush=True)


def ready(origin: str) -> None:
    """Wait for health and require the exact native Grafana version.

    Args:
        origin: Loopback fixture endpoint.
    """
    deadline = time.monotonic() + 100
    while time.monotonic() < deadline:
        try:
            status, data = api(origin, "/api/health")
            if status == 200 and isinstance(data, dict):
                require(data.get("version") == "13.1.1", "Version mismatch.")
                require(data.get("database") == "ok", "Fixture database unhealthy.")
                print("PASS: Grafana 13.1.1 local fixture ready", flush=True)
                return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(2)
    raise RuntimeError("Grafana fixture did not become ready.")


def identity_tests(origin: str, private: Path, admin: Dict[str, str]
                   ) -> Dict[str, str]:
    """Verify synthetic observer identity and resistance to role escalation.

    Args:
        origin: Loopback fixture endpoint.
        private: Ephemeral JWT signing key.
        admin: Synthetic local administrator headers.
    """
    check(api(origin, "/api/user")[0], (401, 403), "anonymous user denied")
    status, local = api(origin, "/api/user", admin)
    check(status, (200,), "local administrator still authenticates")
    require(isinstance(local, dict) and local.get("isGrafanaAdmin") is True,
            "Fixture admin not confirmed.")
    headers = {HEADER: token(private)}
    status, user = api(origin, "/api/user", headers)
    check(status, (200,), "signed observer authenticated")
    require(isinstance(user, dict) and user.get("isGrafanaAdmin") is False,
            "Observer server admin denial not confirmed.")
    require(type(local.get("orgId")) is int and
            user.get("orgId") == local["orgId"],
            "Fixture administrator and Viewer are not in the same org.")
    print(f"PASS: both synthetic identities use org {local['orgId']}",
          flush=True)
    status, orgs = api(origin, "/api/user/orgs", headers)
    check(status, (200,), "observer organization roles retrieved")
    require(isinstance(orgs, list) and orgs
            and all(org.get("role") == "Viewer" for org in orgs),
            "Observer has non-Viewer organization authority.")
    print("PASS: signed observer has only Viewer organization roles", flush=True)
    elevated = {HEADER: token(private, {"role": "GrafanaAdmin"})}
    status, orgs = api(origin, "/api/user/orgs", elevated)
    check(status, (200,), "signed elevation claim evaluated")
    require(isinstance(orgs, list) and orgs
            and all(org.get("role") == "Viewer" for org in orgs),
            "Signed elevation claim changed role.")
    check(api(origin, "/api/admin/settings", elevated)[0], (403,),
          "elevation claim cannot access server administration")
    return headers


def negative_tokens(origin: str, private: Path) -> None:
    """Reject incorrectly scoped and invalid synthetic access tokens.

    Args:
        origin: Loopback fixture endpoint.
        private: Ephemeral JWT signing key.
    """
    tests = (("incorrect audience", {"aud": ["wrong-audience"]}),
             ("incorrect issuer", {"iss": "https://wrong.invalid"}),
             ("expired token", {"exp": int(time.time()) - 60}))
    for label, updates in tests:
        check(api(origin, "/api/user", {HEADER: token(private, updates)})[0],
              (401, 403), label + " denied")
    valid = token(private)
    head, payload, sig = valid.split(".")
    changed = ("A" if sig[0] != "A" else "B") + sig[1:]
    altered = {HEADER: head + "." + payload + "." + changed}
    check(api(origin, "/api/user", altered)[0],
          (401, 403), "invalid signature denied")


def permission_observation(origin: str, path: str, admin: Dict[str, str],
                           observer: Dict[str, str], phase: str
                           ) -> List[Dict[str, Any]]:
    """Record synthetic dashboard ACL and relevant effective permissions.

    Args:
        origin: Loopback fixture origin.
        path: Exact synthetic dashboard API path.
        admin: Disposable administrator authorization.
        observer: Signed synthetic Viewer authorization.
        phase: Before or after explicit fixture grant.
    """
    status, acl = api(origin, path + "/permissions", admin)
    check(status, (200,), phase + " dashboard ACL read")
    require(isinstance(acl, list) and all(isinstance(x, dict) for x in acl),
            "Dashboard permissions response is not an ACL list.")
    summary = [{"role": item.get("role"), "permission": item.get("permission"),
                "direct_user": bool(item.get("userId")),
                "direct_team": bool(item.get("teamId"))} for item in acl]
    print(f"OBSERVATION {phase} ACL: {json.dumps(summary, sort_keys=True)}",
          flush=True)
    status, effective = api(origin, "/api/access-control/user/permissions"
                            "?reloadcache=true", observer)
    selected = {}
    if isinstance(effective, dict):
        for action in ("dashboards:read", "dashboards:write",
                       "dashboards:delete", "dashboards.permissions:write"):
            selected[action] = effective.get(action, [])
    print(f"OBSERVATION {phase} effective permissions HTTP {status}: "
          f"{json.dumps(selected, sort_keys=True)}", flush=True)
    return acl


def provision_read_scope(origin: str, admin: Dict[str, str],
                         observer: Dict[str, str]) -> Dict[str, Any]:
    """Bind Viewer to one disposable dashboard with explicit View access.

    Args:
        origin: Loopback fixture endpoint.
        admin: Disposable administrator authorization.
        observer: Signed synthetic Viewer authorization.
    """
    dashboard = {"uid": DASHBOARD, "title": "SAGE qualification fixture",
                 "schemaVersion": 39, "version": 0, "panels": []}
    check(api(origin, "/api/dashboards/db", admin, "POST",
              {"dashboard": dashboard, "overwrite": False})[0], (200,),
          "fixture dashboard created by local administrator")
    path = "/api/dashboards/uid/" + DASHBOARD
    status, saved = api(origin, path, admin)
    check(status, (200,), "administrator reads exact fixture dashboard")
    require(isinstance(saved, dict) and
            saved.get("dashboard", {}).get("uid") == DASHBOARD,
            "Fixture dashboard identity differs.")
    before = permission_observation(origin, path, admin, observer, "before")
    status, detail = api(origin, path, observer)
    print(f"OBSERVATION implicit Viewer dashboard read HTTP {status}",
          flush=True)
    require(status in (200, 403),
            f"Unexpected initial dashboard disposition: HTTP {status}")
    if status == 403 and isinstance(detail, dict):
        print("OBSERVATION denial message:",
              str(detail.get("message", ""))[:240], flush=True)
    had_view = any(x.get("role") == "Viewer" and x.get("permission") == 1
                   for x in before)
    print(f"OBSERVATION implicit Viewer View grant present={had_view}")
    grant = {"items": [{"role": "Viewer", "permission": 1}]}
    check(api(origin, path + "/permissions", admin, "POST", grant)[0],
          (200,), "explicit View grant on synthetic dashboard only")
    after = permission_observation(origin, path, admin, observer, "after")
    levels = [x.get("permission") for x in after if x.get("role") == "Viewer"]
    require(levels and all(level == 1 for level in levels),
            "Explicit Viewer dashboard access is not exactly View.")
    status, visible = api(origin, path, observer)
    check(status, (200,), "Viewer reads explicitly authorized dashboard")
    require(isinstance(visible, dict) and
            visible.get("dashboard", {}).get("uid") == DASHBOARD,
            "Viewer did not read the exact synthetic dashboard.")
    return saved["dashboard"]


def mutation_tests(origin: str, admin: Dict[str, str],
                   observer: Dict[str, str]) -> None:
    """Verify read access and denied mutation against disposable objects.

    Args:
        origin: Loopback fixture endpoint.
        admin: Synthetic setup administrator authorization.
        observer: Synthetic signed Viewer authorization.
    """
    dashboard = provision_read_scope(origin, admin, observer)
    path = "/api/dashboards/uid/" + DASHBOARD
    attempted = {**dashboard, "title": "forbidden modification"}
    check(api(origin, "/api/dashboards/db", observer, "POST",
              {"dashboard": attempted, "overwrite": True})[0], (403,),
          "Viewer dashboard write denied")
    check(api(origin, path, observer, "DELETE")[0], (403,),
          "Viewer dashboard deletion denied")
    check(api(origin, path + "/permissions", observer, "POST",
              {"items": [{"role": "Viewer", "permission": 2}]})[0],
          (403,), "Viewer cannot elevate dashboard permissions")
    check(api(origin, "/api/datasources", observer, "POST",
              {"name": "fixture-forbidden", "type": "prometheus",
               "url": "http://127.0.0.1:1", "access": "proxy"})[0], (403,),
          "Viewer data source creation denied")
    check(api(origin, "/api/admin/settings", observer)[0], (403,),
          "Viewer server administration denied")
    status, after = api(origin, path, observer)
    check(status, (200,), "authorized dashboard remains present")
    require(after["dashboard"]["title"] == dashboard["title"] and
            after["dashboard"]["uid"] == dashboard["uid"] and
            after["dashboard"]["version"] == dashboard["version"],
            "Fixture dashboard unexpectedly changed.")
    acl = permission_observation(origin, path, admin, observer, "final")
    levels = [x.get("permission") for x in acl if x.get("role") == "Viewer"]
    require(levels and all(level == 1 for level in levels),
            "Viewer dashboard ACL unexpectedly changed.")

def cleanup(docker: List[str], name: str, cidfile: Path) -> None:
    """Remove only the exact container created for this run.

    Args:
        docker: Verified local Docker context.
        name: Unique fixture name.
        cidfile: Private Docker-generated container identity file.
    """
    if not cidfile.exists():
        print("No created fixture identity to remove.")
        return
    cid = cidfile.read_text().strip()
    require(len(cid) == 64 and all(c in "0123456789abcdef" for c in cid),
            "Invalid fixture identity; no deletion performed.")
    remaining = command([*docker, "ps", "-a", "--no-trunc", "--filter",
                         "id=" + cid, "--format", "{{.ID}}"]).decode().splitlines()
    if not remaining:
        print("PASS: exact fixture already absent", flush=True)
        return
    require(remaining == [cid], "Fixture identity not unique; no deletion.")
    marker = command([*docker, "inspect", "--format",
                      '{{.Name}} {{index .Config.Labels "kalaxy3.sage.fixture"}}',
                      cid]).decode().strip()
    require(marker == "/" + name + " viewer-qualification",
            "Fixture ownership mismatch; no deletion performed.")
    command([*docker, "rm", "-f", cid], timeout=45)
    print("PASS: exact owned disposable Grafana fixture removed", flush=True)


def main() -> None:
    """Run the branch proof and remove only its uniquely named fixture."""
    docker = runner_docker()
    root = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(root.is_dir(), "Runner temporary directory unavailable.")
    for key in ("GITHUB_SHA", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        require(os.environ.get(key), f"Missing run identity: {key}")
        print(f"{key}={os.environ[key]}", flush=True)
    name = "sage-viewer-fixture-" + secrets.token_hex(8)
    password = secrets.token_hex(24)
    admin = {"Authorization": "Basic " + base64.b64encode(
        ("fixture-admin:" + password).encode()).decode()}
    with tempfile.TemporaryDirectory(prefix="viewer-fixture.", dir=root) as tmp:
        directory = Path(tmp)
        private, public = make_keys(directory)
        envfile = fixture_config(directory, password)
        try:
            origin = start(docker, name, public, envfile)
            ready(origin)
            observer = identity_tests(origin, private, admin)
            negative_tokens(origin, private)
            mutation_tests(origin, admin, observer)
        finally:
            cleanup(docker, name, directory / "fixture.cid")
    print("PASS: NATIVE SYNTHETIC VIEWER AUTHORIZATION QUALIFIED")
    print("NOT QUALIFIED: real Cloudflare MFA, production route,")
    print("external denial of alternate login methods, or log query scope.")
    print("No Kubernetes, production deployment, or Cloudflare mutation.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError,
            subprocess.TimeoutExpired, urllib.error.URLError) as error:
        print("BLOCKED:", error if isinstance(error, RuntimeError)
              else type(error).__name__, flush=True)
        sys.exit(2)
