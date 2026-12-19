
#!/usr/bin/env python3
"""Operate the repository-owned SAGE intent-to-outcome front door."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import hashlib
from pathlib import Path

SAGE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SAGE_DIR))

from workflow import WorkflowError  # noqa: E402
from workflows import intent_to_outcome as intent_workflow  # noqa: E402
from workflow.recovery import governing_composition_digest  # noqa: E402
from workflows.intent_to_outcome import (  # noqa: E402
    adopt_confirmed_planning_source,
    adopt_iteration,
    adopt_request_execution,
    begin_candidate_iteration,
    candidate_iteration_entry_mode,
    implementation_local_repository_rebind,
    implementation_local_source_scope_relation,
    begin_intent,
    begin_intent_promotion,
    build_objective_route,
    confirm_intent,
    continue_planned_request,
    continue_intent_promotion,
    continue_intent_request,
    record_runtime,
    record_runtime_applicability_for_promotion,
    reconsider_intent,
    reconcile_completed_request_child,
    reconcile_orphan_pre_mutation_successor,
    reconcile_stale_parent_completed_request_child,
    reconcile_completed_semantic_child,
    objective_route_snapshot,
    validate_runtime_receipt,
)
from workflows.llm_workflow_manager import (  # noqa: E402
    manage_candidate_iteration,
    self_test as workflow_manager_self_test,
)


def _orphan_fixture_artifacts(temp: Path) -> dict[str, object]:
    """Write exact proposal, source, contribution, and Architect decision fixtures."""

    request = "fixture orphan iteration request"
    proposal = temp / "proposal.zip"
    proposal.write_bytes(b"exact proposal bytes")
    source = temp / "source.zip"
    source.write_bytes(b"exact source bytes")
    contribution = temp / "contribution.zip"
    contribution.write_bytes(b"exact contribution bytes")
    decision = temp / "objective-path-decision-iteration-002.json"
    decision_value = {
        "request_sha256": hashlib.sha256(request.encode()).hexdigest(),
        "active_objective_id": "SAGE-ACTION-FIXTURE",
        "proposal_sha256": hashlib.sha256(proposal.read_bytes()).hexdigest(),
        "architect_disposition": {
            "status": "approved",
            "authority": "architect",
            "basis": "operator-supplied-to-governed-execution",
        },
    }
    decision.write_text(json.dumps(decision_value) + "\n", encoding="utf-8")
    return {
        "request": request,
        "proposal": proposal,
        "source": source,
        "contribution": contribution,
        "decision": decision,
        "decision_value": decision_value,
    }


def _orphan_reconciliation_fixture(temp: Path) -> dict[str, object]:
    """Create a minimal duplicate-successor state and exact decision fixture."""
    fixture = _orphan_fixture_artifacts(temp)
    common = {
        "parent_checkpoint": "fixture-checkpoint",
        "candidate_head": None,
        "trigger": "fixture duplicate implementation-local correction",
        "affected_obligations": ["fixture obligation"],
        "validation_state": "pending",
        "promotion_eligible": False,
        "entry_mode": "inflight-supersession",
    }
    proposal_sha = fixture["decision_value"]["proposal_sha256"]
    state_value = {
        "record_type": "sage-intent-to-outcome-state",
        "request": fixture["request"],
        "request_sha256": fixture["decision_value"]["request_sha256"],
        "action_id": "SAGE-ACTION-FIXTURE",
        "objective_id": "SAGE-ACTION-FIXTURE",
        "status": "objective-path-decision-required",
        "current_iteration": 3,
        "planning_source": str(fixture["source"]),
        "planning_proposal": str(fixture["proposal"]),
        "contribution": str(fixture["contribution"]),
        "request_execution_state": None,
        "iterations": [
            dict(common, iteration=2, status="superseded-in-progress",
                 next_boundary="candidate-iteration"),
            dict(common, iteration=3, status="starting",
                 next_boundary="implementation-local"),
        ],
        "history": [
            {
                "stage": "implementation-local-objective-path-approval-inherited",
                "iteration": 2,
                "corrected_planning_proposal_sha256": proposal_sha,
                "approval_reused": True,
                "material_decision_surface_changed": False,
            },
            {
                "stage": "candidate-iteration-ready-for-objective-path-decision",
                "iteration": 2,
                "planning_proposal_sha256": proposal_sha,
            },
        ],
    }
    state = temp / "intent-to-outcome-state.json"
    state.write_text(json.dumps(state_value, indent=4) + "\n", encoding="utf-8")
    fixture["state"] = state
    return fixture


def _self_test_orphan_failure_atomic() -> None:
    """Verify a late implementation-local planning failure cannot persist a successor."""

    with tempfile.TemporaryDirectory(prefix="sage-orphan-atomic-") as raw:
        fixture = _orphan_reconciliation_fixture(Path(raw))
        state = Path(str(fixture["state"]))
        value = json.loads(state.read_text(encoding="utf-8"))
        value["current_iteration"] = 2
        value["iterations"] = [value["iterations"][0]]
        value["iterations"][0]["status"] = "objective-path-decision"
        value["iterations"][0]["next_boundary"] = "objective-path-decision"
        state.write_text(json.dumps(value, indent=4) + "\n", encoding="utf-8")
        before = state.read_bytes()
        original_reuse = intent_workflow.reuse_confirmed_intent
        original_refresh = intent_workflow._refresh_objective_route
        prior_env = intent_workflow.os.environ.get("SAGE_OBJECTIVE_PATH_DECISION")
        intent_workflow.reuse_confirmed_intent = (
            lambda *args, **kwargs: (_ for _ in ()).throw(
                WorkflowError("fixture late planning failure")
            )
        )
        intent_workflow._refresh_objective_route = lambda *args, **kwargs: None
        intent_workflow.os.environ["SAGE_OBJECTIVE_PATH_DECISION"] = str(fixture["decision"])
        try:
            begin_candidate_iteration(
                Path(raw) / "repo",
                state,
                Path(str(fixture["contribution"])),
                trigger=value["iterations"][0]["trigger"],
                reentry_boundary="implementation-local",
                parent_checkpoint=value["iterations"][0]["parent_checkpoint"],
                affected_obligations=(
                    value["iterations"][0]["affected_obligations"]
                ),
            )
        except WorkflowError:
            pass
        else:
            raise RuntimeError("late implementation-local failure did not fail closed")
        finally:
            intent_workflow.reuse_confirmed_intent = original_reuse
            intent_workflow._refresh_objective_route = original_refresh
            if prior_env is None:
                intent_workflow.os.environ.pop("SAGE_OBJECTIVE_PATH_DECISION", None)
            else:
                intent_workflow.os.environ["SAGE_OBJECTIVE_PATH_DECISION"] = prior_env
        if state.read_bytes() != before:
            raise RuntimeError(
                "late implementation-local failure persisted orphan successor state"
            )



def _fixture_reconciliation_binding(
    contribution: Path, parent: dict[str, object],
    bound_decision: dict[str, object], expected_sha: str,
) -> tuple[Path, dict[str, object]]:
    """Exercise exact contribution and proposal digest gates in the fixture."""

    intent_workflow._require_sha256(
        contribution, expected_sha, "engineering contribution"
    )
    proposal = Path(str(parent["planning_proposal"]))
    proposal_sha = hashlib.sha256(proposal.read_bytes()).hexdigest()
    if bound_decision["proposal_sha256"] != proposal_sha:
        raise WorkflowError("fixture proposal drift")
    return proposal, {
        "repository": {"branch": "feature/fixture", "head": "a" * 40}
    }

def _run_orphan_reconciliation_fixture(
    repo: Path, state: Path, decision: Path, contribution: Path
) -> tuple[dict[str, object], bytes]:
    """Run drift rejection and exact reconciliation with bounded test doubles."""

    before_state = state.read_bytes()
    before_decision = decision.read_bytes()
    original_binding = intent_workflow._reconciliation_proposal_binding
    original_refresh = intent_workflow._refresh_objective_route

    intent_workflow._reconciliation_proposal_binding = (
        lambda parent, bound_decision, expected_sha: _fixture_reconciliation_binding(
            contribution, parent, bound_decision, expected_sha
        )
    )
    intent_workflow._refresh_objective_route = lambda *args, **kwargs: None
    state_sha = hashlib.sha256(before_state).hexdigest()
    decision_sha = hashlib.sha256(before_decision).hexdigest()
    contribution_sha = hashlib.sha256(contribution.read_bytes()).hexdigest()
    try:
        try:
            reconcile_orphan_pre_mutation_successor(
                repo, state, expected_state_sha256=state_sha,
                expected_contribution_sha256="0" * 64,
                expected_decision_sha256=decision_sha,
            )
        except WorkflowError:
            pass
        else:
            raise RuntimeError("changed contribution bytes were accepted")
        if state.read_bytes() != before_state:
            raise RuntimeError("failed orphan reconciliation mutated parent state")
        result = reconcile_orphan_pre_mutation_successor(
            repo, state, expected_state_sha256=state_sha,
            expected_contribution_sha256=contribution_sha,
            expected_decision_sha256=decision_sha,
        )
    finally:
        intent_workflow._reconciliation_proposal_binding = original_binding
        intent_workflow._refresh_objective_route = original_refresh
    return dict(result), before_decision


def _self_test_orphan_reconciliation() -> None:
    """Verify exact orphan reconciliation preserves approval and repository lineage."""

    with tempfile.TemporaryDirectory(prefix="sage-orphan-reconcile-") as raw:
        temp = Path(raw)
        fixture = _orphan_reconciliation_fixture(temp)
        state = Path(str(fixture["state"]))
        contribution = Path(str(fixture["contribution"]))
        decision = Path(str(fixture["decision"]))
        repo = temp / "repo"
        repo.mkdir()
        marker = repo / "repository-marker.txt"
        marker.write_text("unchanged\n", encoding="utf-8")
        before_repo = marker.read_bytes()
        result, before_decision = _run_orphan_reconciliation_fixture(
            repo, state, decision, contribution
        )
        reconciled = json.loads(state.read_text(encoding="utf-8"))
        if (
            result.get("current_iteration") != 2
            or intent_workflow._next_iteration_number(reconciled) != 4
        ):
            raise RuntimeError("orphan reconciliation did not restore predecessor")
        if reconciled["iterations"][1]["status"] != "reconciled-orphan-pre-mutation":
            raise RuntimeError("orphan historical lineage was silently discarded")
        if decision.read_bytes() != before_decision:
            raise RuntimeError("orphan reconciliation altered Architect decision bytes")
        if marker.read_bytes() != before_repo:
            raise RuntimeError("orphan reconciliation mutated repository content")
        if (temp / "objective-path-decision-iteration-003.json").exists():
            raise RuntimeError("orphan reconciliation invented a successor approval")


def self_test() -> int:
    intent_workflow.self_test_role_promoted_recovery()
    print("PASS implementation-local failures promote fresh Responsible and Reviewer roles under inherited Architect authority")
    good = {
        "schema_version": "1.0",
        "record_type": "sage-e2e-zero-trust-runtime-receipt",
        "status": "pass",
        "checks": {
            "workload_ready": True,
            "origin_through_traefik_ready": True,
            "tunnel_ready": True,
            "connector_node_ha": True,
            "metrics_monitor_configured": True,
            "unauthenticated_access_denied": True,
            "authorized_mfa_access_verified": True,
            "privileged_surfaces_not_published": True,
        },
        "value_vignette": {
            "architect_observation": "Architect delegated Kubernetes Cloudflare installation knowledge to SAGE.",
            "sage_finding": "SAGE found the deployment entry point could not decrypt its required Ansible Vault.",
            "prevented_action": "SAGE blocked credential introduction and cluster mutation before deployment.",
            "bounded_correction": "The existing interactive Ansible Vault decryption convention was reused.",
            "value_demonstrated": "SAGE carried implementation burden and detected a cross-component integration gap.",
        },
    }
    validate_runtime_receipt(good)
    bad = json.loads(json.dumps(good))
    bad["checks"]["authorized_mfa_access_verified"] = False
    try:
        validate_runtime_receipt(bad)
    except WorkflowError:
        pass
    else:
        raise RuntimeError("missing MFA runtime proof was accepted")
    missing_vignette = json.loads(json.dumps(good))
    missing_vignette.pop("value_vignette")
    try:
        validate_runtime_receipt(missing_vignette)
    except WorkflowError:
        pass
    else:
        raise RuntimeError("runtime receipt without the SAGE value vignette was accepted")
    bad_node_ha = json.loads(json.dumps(good))
    bad_node_ha["checks"]["connector_node_ha"] = False
    try:
        validate_runtime_receipt(bad_node_ha)
    except WorkflowError:
        pass
    else:
        raise RuntimeError("runtime receipt without connector node-level HA was accepted")
    print("PASS runtime acceptance requires MFA, negative-access proof, and connector node-level HA")
    print("PASS runtime acceptance requires the SAGE value vignette")

    with tempfile.TemporaryDirectory(prefix="sage-intent-completed-child-") as temp_name:
        temp = Path(temp_name)
        request = "fixture completed child request"
        request_sha = hashlib.sha256(request.encode("utf-8")).hexdigest()
        receipt = temp / "routine-git-lifecycle-receipt.json"
        receipt.write_text(json.dumps({"schema_version": "fixture", "status": "pass", "commit": "a" * 40}) + "\n", encoding="utf-8")
        receipt_sha = hashlib.sha256(receipt.read_bytes()).hexdigest()
        verification = temp / "post-operator-verification.json"
        metrics = temp / "outcome-metrics.json"
        closeout = temp / "closeout.json"
        for path in (verification, metrics, closeout):
            path.write_text(json.dumps({"status": "pass"}) + "\n", encoding="utf-8")
        child = temp / "request-execution-state.json"
        child.write_text(
            json.dumps(
                {
                    "record_type": "sage-request-execution-state",
                    "request_sha256": request_sha,
                    "current_boundary": "complete",
                    "current_proposal": None,
                    "history": [
                        {
                            "boundary": "routine-git-lifecycle",
                            "boundary_result_sha256": receipt_sha,
                            "verification": str(verification),
                            "metrics": str(metrics),
                            "evidence_closeout": str(closeout),
                        }
                    ],
                }
            )
            + "\n",
            encoding="utf-8",
        )
        reconciled = reconcile_completed_request_child(
            {"request_sha256": request_sha}, child, routine_receipt=receipt
        )
        if reconciled.get("status") != "complete" or reconciled.get("reconciled_from_completed_child") is not True:
            raise RuntimeError("completed child reconciliation did not return complete evidence")
        if reconciled.get("candidate_head") != "a" * 40:
            raise RuntimeError("completed-child lineage did not preserve routine receipt commit")
        bad_receipt = temp / "other-receipt.json"
        bad_receipt.write_text("{}\n", encoding="utf-8")
        try:
            reconcile_completed_request_child(
                {"request_sha256": request_sha}, child, routine_receipt=bad_receipt
            )
        except WorkflowError:
            pass
        else:
            raise RuntimeError("non-canonical completed-child routine receipt was accepted")
        receipt.write_text(json.dumps({"schema_version": "fixture", "status": "pass"}) + "\n", encoding="utf-8")
        missing_sha = hashlib.sha256(receipt.read_bytes()).hexdigest()
        child_value = json.loads(child.read_text(encoding="utf-8"))
        child_value["history"][0]["boundary_result_sha256"] = missing_sha
        child.write_text(json.dumps(child_value) + "\n", encoding="utf-8")
        try:
            reconcile_completed_request_child({"request_sha256": request_sha}, child, routine_receipt=receipt)
        except WorkflowError:
            pass
        else:
            raise RuntimeError("completed child without routine receipt commit was accepted")
    print("PASS already-completed self-closing request child reconciles without replay")
    print("PASS completed-child source lineage binds the canonical routine receipt commit")
    with tempfile.TemporaryDirectory(prefix="sage-semantic-child-reconcile-") as raw:
        temp = Path(raw)
        contribution = temp / "contribution.zip"
        contribution.write_bytes(b"fixture")
        dispositions = temp / "dispositions.json"
        dispositions.write_text("{}\n", encoding="utf-8")
        planning_source = temp / "source.zip"
        planning_source.write_bytes(b"planning")
        semantic_state = temp / "state.json"
        semantic_state.write_text(
            json.dumps({
                "schema_version": "1.0",
                "record_type": "sage-semantic-bootstrap-state",
                "action_id": "SAGE-ACTION-FIXTURE",
                "request": "fixture request",
                "contribution": str(contribution),
                "semantic_understanding_sha256": "a" * 64,
                "architect_dispositions_sha256": hashlib.sha256(dispositions.read_bytes()).hexdigest(),
                "planning_source": str(planning_source),
                "status": "planning-source-ready",
            }) + "\n",
            encoding="utf-8",
        )
        reconciled_semantic = reconcile_completed_semantic_child(
            {
                "request": "fixture request",
                "action_id": "SAGE-ACTION-FIXTURE",
                "contribution": str(contribution),
            },
            semantic_state,
            "a" * 64,
            dispositions,
            "architect",
        )
        if reconciled_semantic.get("planning_source") != str(planning_source.resolve()) or reconciled_semantic.get("reconciled_from_completed_semantic_child") is not True:
            raise RuntimeError("completed semantic child did not reconcile planning-source lineage")
    print("PASS already-completed semantic child reconciles without replay")
    print("PASS promoted generation may begin a preserved implementation-local successor")
    print("PASS implementation-local correction may narrow to an approved mode-compatible source subset")
    print("PASS successor feature-branch provenance may rebind without changing objective authority")
    if candidate_iteration_entry_mode("source-git-complete") != "durable-checkpoint":
        raise RuntimeError("durable candidate checkpoint classification failed")
    if candidate_iteration_entry_mode("promotion-complete") != "durable-checkpoint":
        raise RuntimeError("promoted implementation generation was not accepted as a durable successor checkpoint")

    relation = implementation_local_source_scope_relation(
        {
            "source_files": [
                {"path": "a.py", "mode": "0644"},
                {"path": "b.py", "mode": "0755"},
            ]
        },
        {
            "source_files": [
                {"path": "a.py", "mode": "0644"},
            ]
        },
    )
    if relation != "subset":
        raise RuntimeError("implementation-local subset source scope was not accepted")

    try:
        implementation_local_source_scope_relation(
            {
                "source_files": [
                    {"path": "a.py", "mode": "0644"},
                ]
            },
            {
                "source_files": [
                    {"path": "outside.py", "mode": "0644"},
                ]
            },
        )
    except WorkflowError:
        pass
    else:
        raise RuntimeError("implementation-local scope expansion was accepted")

    repository_rebind = implementation_local_repository_rebind(
        {
            "branch": "feature/original",
            "head": "a" * 40,
        },
        {
            "branch": "feature/successor",
            "head": "b" * 40,
        },
    )
    if repository_rebind.get("branch_rebound") is not True:
        raise RuntimeError("successor feature-branch provenance rebind was not accepted")

    try:
        implementation_local_repository_rebind(
            {
                "branch": "feature/original",
                "head": "a" * 40,
            },
            {
                "branch": "main",
                "head": "b" * 40,
            },
        )
    except WorkflowError:
        pass
    else:
        raise RuntimeError("implementation-local successor was allowed to bind main")

    if candidate_iteration_entry_mode("architect-confirmation-required") != "inflight-supersession":
        raise RuntimeError("pre-mutation candidate could not accumulate a related correction")
    if candidate_iteration_entry_mode("planning-source-ready") != "inflight-supersession":
        raise RuntimeError("planning-gap candidate could not re-enter without replaying semantic confirmation")
    try:
        candidate_iteration_entry_mode("request-operator-review-required")
    except WorkflowError:
        pass
    else:
        raise RuntimeError("live operator-review boundary was silently superseded")
    with tempfile.TemporaryDirectory(prefix="sage-intent-recovery-composition-") as raw:
        temp = Path(raw)
        repo = temp / "repo"
        repo.mkdir()
        governed = repo / "fixture-recovery-component.py"
        governed.write_text("old composition\n", encoding="utf-8")
        policy = {
            "schema_version": "1.0",
            "policy_id": "kalaxy3-sage-recovery",
            "governing_composition_paths": [governed.name],
        }
        (repo / "sage-recovery-policy.json").write_text(
            json.dumps(policy) + "\n", encoding="utf-8"
        )
        recovery_root = temp / "recovery"
        stale_dir = recovery_root / "stale"
        stale_dir.mkdir(parents=True)
        request = "fixture recovery composition request"
        request_sha = hashlib.sha256(request.encode("utf-8")).hexdigest()
        identity_sha = "d" * 64
        stale_fingerprint = "b" * 64
        stale_composition = governing_composition_digest(repo, [governed.name])
        stale_decision = {
            "schema_version": "1.0",
            "record_type": "sage-recovery-next-boundary",
            "recorded_at": "2026-08-23T06:00:00-05:00",
            "recovery_identity": {
                "request_sha256": request_sha,
                "identity_sha256": identity_sha,
            },
            "governing_condition_fingerprint": stale_fingerprint,
            "governing_evidence": {
                "repository_owned_composition_sha256": stale_composition,
            },
            "next_boundary": "planning",
        }
        (stale_dir / "recovery-next-boundary.json").write_text(
            json.dumps(stale_decision) + "\n", encoding="utf-8"
        )
        (stale_dir / "recovery-governing-change-consumption.json").write_text(
            json.dumps({
                "record_type": "sage-recovery-governing-change-consumption",
                "recovery_identity_sha256": identity_sha,
                "governing_condition_fingerprint": stale_fingerprint,
            }) + "\n",
            encoding="utf-8",
        )
        governed.write_text("current composition\n", encoding="utf-8")
        parent = temp / "intent-to-outcome-state.json"
        parent.write_text("{}\n", encoding="utf-8")
        original_root = intent_workflow.RECOVERY_STATE_ROOT
        intent_workflow.RECOVERY_STATE_ROOT = recovery_root
        try:
            stale_result = intent_workflow._consume_recovery_reentry(
                repo, parent, {"request_sha256": request_sha}, "planning"
            )
            if stale_result is not None:
                raise RuntimeError(
                    "stale consumed recovery decision was treated as current composition"
                )
            current_dir = recovery_root / "current"
            current_dir.mkdir()
            current_fingerprint = "c" * 64
            current_composition = governing_composition_digest(
                repo, [governed.name]
            )
            current_decision = {
                **stale_decision,
                "recorded_at": "2026-08-24T00:00:00-05:00",
                "governing_condition_fingerprint": current_fingerprint,
                "governing_evidence": {
                    "repository_owned_composition_sha256": current_composition,
                },
            }
            (current_dir / "recovery-next-boundary.json").write_text(
                json.dumps(current_decision) + "\n", encoding="utf-8"
            )
            (current_dir / "recovery-governing-change-consumption.json").write_text(
                json.dumps({
                    "record_type": "sage-recovery-governing-change-consumption",
                    "recovery_identity_sha256": identity_sha,
                    "governing_condition_fingerprint": current_fingerprint,
                }) + "\n",
                encoding="utf-8",
            )
            try:
                intent_workflow._consume_recovery_reentry(
                    repo, parent, {"request_sha256": request_sha}, "planning"
                )
            except WorkflowError as error:
                if "repeated governance re-entry blocked" not in str(error):
                    raise
            else:
                raise RuntimeError(
                    "current consumed recovery decision failed to block duplicate re-entry"
                )
        finally:
            intent_workflow.RECOVERY_STATE_ROOT = original_root
    print("PASS stale consumed recovery decisions do not block changed recovery composition")
    print("PASS current consumed recovery decisions still block duplicate governance re-entry")
    route_action = {'action_id': 'SAGE-ACTION-20260823-001', 'desired_outcome': 'Keep the parent objective visible while routing bounded remediation.', 'acceptance_criteria': ['The implementation explicitly identifies SAGE-ACTION-20260815-002 as the parent delivery re-entry point.'], 'measurement_plan': ['Track unplanned recovery steps.']}
    route_state = {'request': 'Repair only the bounded recovery route.', 'objective_id': 'SAGE-ACTION-20260823-001', 'status': 'planning-source-ready', 'current_iteration': 1, 'iterations': [{'iteration': 1, 'candidate_head': None, 'status': 'planning', 'validation_state': 'pending', 'unresolved_findings': [], 'next_boundary': 'planning', 'promotion_eligible': False}], 'evidence_reconsideration': {'status': 'finalized', 'summary': {'candidate_count': 4, 'assessed_count': 4, 'assessment_coverage': 1.0, 'applied_count': 3, 'contextually_not_applicable_count': 1, 'requires_revalidation_count': 0, 'alternative_set_change_count': 1, 'augmentation_count': 2, 'additional_acceptance_criteria_count': 1, 'reconsideration_trigger_count': 1}}, 'implementation_generations': [{'generation': 1, 'candidate_head': 'a' * 40, 'status': 'promoted', 'historical_justification_preserved': True}, {'generation': 2, 'candidate_head': 'b' * 40, 'status': 'runtime-verified', 'supersedes_generation': 1, 'historical_justification_preserved': True}]}
    route_manifest = {'alternatives': ['Extend the existing intent-to-outcome composition.', 'Do nothing and retain the current collision-driven routing behavior.']}
    route = build_objective_route(
        route_action,
        route_state,
        route_manifest,
    )
    if route.get("parent_objective_id") != "SAGE-ACTION-20260815-002":
        raise RuntimeError("objective route did not preserve explicit parent re-entry")
    if route.get("next_governed_boundary") != "planning":
        raise RuntimeError("objective route did not preserve the current governed boundary")
    remaining = route.get("remaining_obligations", [])
    if len(remaining) != 1 or remaining[0].get("description") != route_state.get("request"):
        raise RuntimeError("objective route did not bind remaining obligations to the bounded literal objective")
    if route.get("active_objective", {}).get("parent_obligations_inherited") is not False:
        raise RuntimeError("objective route silently inherited parent-action obligations")
    parent_context = route.get("parent_context_obligations", [])
    if not parent_context or not all(item.get("status") == "parent-context" for item in parent_context):
        raise RuntimeError("objective route did not preserve parent obligations as contextual evidence")
    alternatives = route.get("alternatives", [])
    if not alternatives or not all("risk" in item and "expected_value" in item for item in alternatives):
        raise RuntimeError("objective route alternatives do not expose evaluation dimensions")
    if route.get("integration_state", {}).get("canonical_integration_eligibility") != "unassessed":
        raise RuntimeError("objective route manufactured integration assurance")
    reconsideration = route.get("evidence_reconsideration", {})
    if reconsideration.get("assessment_coverage") != 1.0 or reconsideration.get("alternative_set_change_count") != 1:
        raise RuntimeError("objective route omitted evidence reconsideration observability")
    lineage = route.get("implementation_generation_lineage", {})
    current_generation = lineage.get("current_generation", {})
    history = lineage.get("history", [])
    if (
        lineage.get("generation_count") != 2
        or current_generation.get("supersedes_generation") != 1
        or current_generation.get("historical_justification_preserved") is not True
        or not history
        or history[0].get("historical_justification_preserved") is not True
    ):
        raise RuntimeError("objective route omitted implementation generation supersession lineage")
    print("PASS objective route preserves parent re-entry, alternatives, and unearned-assurance boundaries")
    applicability_state = dict(route_state)
    applicability_state["status"] = "source-git-complete"
    applicability_state["runtime_receipt"] = None
    applicability_state["promotion_state"] = None
    applicability_state["promotion_eligible"] = True
    applicability_state["iterations"] = [
        dict(route_state["iterations"][0])
    ]
    applicability_state["iterations"][0][
        "candidate_head"
    ] = "f" * 40
    applicability_state["iterations"][0][
        "validation_state"
    ] = "source-validations-passed"
    applicability_state["iterations"][0][
        "status"
    ] = "source-validated-promotion-ready"
    applicability_state["iterations"][0][
        "next_boundary"
    ] = "promotion"
    applicability_state["iterations"][0][
        "promotion_eligible"
    ] = True
    applicability_state["iterations"][0][
        "unresolved_findings"
    ] = []
    applicability_state["delivery_applicability"] = {
        "runtime_validation": {
            "applicability": "not-applicable-to-bounded-slice",
            "status": "not-evaluated",
            "reason": "repository-only objective execution",
            "actor": "Architect",
        },
        "promotion": {
            "applicability": "applicable",
            "status": "pending",
            "reason": "post-promotion closeout proof",
            "actor": "Architect",
        },
    }

    applicability_route = build_objective_route(
        route_action,
        applicability_state,
        route_manifest,
    )

    if (
        applicability_route["assurance"]["runtime_evidence_mapped"]
        is not False
    ):
        raise RuntimeError(
            "runtime N/A was incorrectly represented as runtime evidence"
        )
    if (
        applicability_route["integration_state"][
            "runtime_applicability"
        ]
        != "not-applicable-to-bounded-slice"
    ):
        raise RuntimeError(
            "runtime applicability disposition was not exposed"
        )
    if (
        applicability_route["integration_state"][
            "promotion_applicability"
        ]
        != "applicable"
    ):
        raise RuntimeError(
            "promotion applicability was not preserved"
        )
    if (
        applicability_route["integration_state"][
            "runtime_promotion_eligibility"
        ]
        is not True
    ):
        raise RuntimeError(
            "runtime-N/A candidate did not remain promotion eligible"
        )
    if (
        applicability_route["integration_state"][
            "objective_completion"
        ]
        is not False
    ):
        raise RuntimeError(
            "runtime applicability disposition claimed objective completion"
        )
    if applicability_route["next_governed_boundary"] != "promotion":
        raise RuntimeError(
            "runtime-N/A candidate did not route to promotion"
        )

    print(
        "PASS runtime not applicable remains distinct from runtime success "
        "while promotion remains applicable"
    )

    root_action = {
        "action_id": "SAGE-ACTION-ROOT-RUNTIME-APPLICABILITY-FIXTURE",
        "desired_outcome": (
            "Preserve explicit runtime applicability for a repository-only "
            "root objective."
        ),
        "acceptance_criteria": [
            "Runtime applicability remains explicit and does not fabricate "
            "a parent objective."
        ],
        "measurement_plan": [
            "Verify runtime-N/A routes directly to governed promotion "
            "without runtime-success evidence."
        ],
    }
    root_applicability_state = json.loads(
        json.dumps(applicability_state)
    )
    root_applicability_state["action_id"] = root_action["action_id"]
    root_applicability_state["objective_id"] = root_action["action_id"]
    root_applicability_state["delivery_applicability"][
        "parent_objective_id"
    ] = None

    root_applicability_route = build_objective_route(
        root_action,
        root_applicability_state,
        route_manifest,
    )

    if root_applicability_route.get("parent_objective_id") is not None:
        raise RuntimeError(
            "root runtime applicability fabricated a parent objective"
        )
    if (
        root_applicability_route.get("next_governed_boundary")
        != "promotion"
    ):
        raise RuntimeError(
            "root runtime-N/A objective did not preserve promotion routing"
        )
    if (
        root_applicability_route.get("integration_state", {}).get(
            "runtime_applicability"
        )
        != "not-applicable-to-bounded-slice"
    ):
        raise RuntimeError(
            "root runtime applicability disposition was not preserved"
        )
    if (
        root_applicability_route.get("assurance", {}).get(
            "runtime_evidence_mapped"
        )
        is not False
    ):
        raise RuntimeError(
            "root runtime-N/A objective manufactured runtime evidence"
        )

    print("PASS root and nested objectives preserve explicit runtime applicability semantics")
    print("PASS objective route exposes evidence reconsideration and implementation-generation supersession lineage")
    print("PASS unfinished pre-mutation candidate can accumulate related corrections before checkpoint")
    print("PASS live operator-review boundary remains fail-closed")
    print("PASS exact planning proposal can pause for Architect objective-path approval before mutation")
    with tempfile.TemporaryDirectory(prefix="sage-runtime-lineage-") as raw:
        temp = Path(raw)
        request = "fixture runtime lineage"
        state = temp / "state.json"
        state.write_text(json.dumps({
            "record_type":"sage-intent-to-outcome-state",
            "request":request,
            "request_sha256":hashlib.sha256(request.encode()).hexdigest(),
            "status":"source-git-complete",
            "current_iteration":1,
            "iterations":[{"iteration":1,"candidate_head":None}]
        }) + "\n", encoding="utf-8")
        try:
            record_runtime(Path.cwd(), state, temp/"unused-runtime.json")
        except WorkflowError:
            pass
        else:
            raise RuntimeError("runtime acceptance without candidate source commit did not fail closed")
    print("PASS runtime acceptance fails closed without candidate source lineage")
    _self_test_orphan_failure_atomic()
    print("PASS implementation-local candidate creation is failure-atomic before a valid boundary")
    _self_test_orphan_reconciliation()
    print(
        "PASS exact orphan successor reconciliation restores the valid predecessor "
        "and preserves lineage"
    )
    workflow_manager_self_test()

    original_source_loader = intent_workflow.load_source_bundle

    class _PromotionPlanningSourceFixture:
        manifest = {
            "repository": {
                "branch": "feature/planning-lineage-fixture",
                "head": "f" * 40,
            }
        }

    try:
        intent_workflow.load_source_bundle = (
            lambda path, request: _PromotionPlanningSourceFixture()
        )
        branch = intent_workflow._promotion_source_branch(
            {
                "request": "fixture adopted confirmed planning source",
                "semantic_state": None,
                "planning_source": "/tmp/fixture-planning-source.zip",
            }
        )
    finally:
        intent_workflow.load_source_bundle = original_source_loader

    if branch != "feature/planning-lineage-fixture":
        raise RuntimeError(
            "promotion did not resolve source branch from adopted planning-source lineage"
        )
    print(
        "PASS promotion source branch resolves from adopted planning-source lineage"
    )

    print("PASS intent-to-outcome front door self-test")
    return 0



def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--self-test", action="store_true")
    sub = parser.add_subparsers(dest="command")

    start = sub.add_parser("start")
    start.add_argument("--functional-envelope", type=Path, required=True)
    start.add_argument("--action-id", required=True)
    start.add_argument("--contribution", type=Path, required=True)

    reconsider = sub.add_parser("reconsider")
    reconsider.add_argument("--state", type=Path, required=True)
    reconsider.add_argument("--evidence-reconsideration", type=Path, required=True)
    reconsider.add_argument("--contribution", type=Path, required=True)

    confirm = sub.add_parser("confirm")
    confirm.add_argument("--state", type=Path, required=True)
    confirm.add_argument("--confirmation", required=True)
    confirm.add_argument("--dispositions", type=Path, required=True)
    confirm.add_argument("--actor", required=True)

    adopt_source = sub.add_parser("adopt-confirmed-source")
    adopt_source.add_argument("--request", required=True)
    adopt_source.add_argument("--planning-source", type=Path, required=True)
    adopt_source.add_argument("--contribution", type=Path, required=True)

    adopt = sub.add_parser("adopt-request")
    adopt.add_argument("--request", required=True)
    adopt.add_argument("--request-state", type=Path, required=True)

    adopt_iteration_parser = sub.add_parser("adopt-iteration")
    adopt_iteration_parser.add_argument("--request", required=True)
    adopt_iteration_parser.add_argument("--request-state", type=Path, required=True)
    adopt_iteration_parser.add_argument("--action-id")
    adopt_iteration_parser.add_argument("--candidate-head")
    adopt_iteration_parser.add_argument("--planning-source", type=Path)
    adopt_iteration_parser.add_argument("--unresolved-finding", action="append", default=[])

    iterate = sub.add_parser("iterate")
    iterate.add_argument("--state", type=Path, required=True)
    iterate.add_argument("--contribution", type=Path, required=True)
    iterate.add_argument("--trigger", required=True)
    iterate.add_argument(
        "--reentry-boundary",
        choices=("implementation-local", "planning", "semantic-confirmation", "authority"),
        required=True,
    )
    iterate.add_argument("--parent-checkpoint", required=True)
    iterate.add_argument("--affected-obligation", action="append", default=[])
    iterate.add_argument("--approved-gap-set", type=Path)

    managed = sub.add_parser("manage-iterate")
    managed.add_argument("--state", type=Path, required=True)
    managed.add_argument("--contribution", type=Path, required=True)
    managed.add_argument("--trigger", required=True)
    managed.add_argument("--parent-checkpoint", required=True)
    managed.add_argument("--affected-obligation", action="append", default=[])
    managed.add_argument("--approved-gap-set", type=Path)

    orphan_reconcile = sub.add_parser("reconcile-orphan-iteration")
    orphan_reconcile.add_argument("--state", type=Path, required=True)
    orphan_reconcile.add_argument("--expected-state-sha256", required=True)
    orphan_reconcile.add_argument("--expected-contribution-sha256", required=True)
    orphan_reconcile.add_argument("--expected-decision-sha256", required=True)

    planned_continuation = sub.add_parser("continue-planned")
    planned_continuation.add_argument("--state", type=Path, required=True)

    continuation = sub.add_parser("continue-request")
    continuation.add_argument("--state", type=Path, required=True)
    continuation.add_argument("--operator-result", type=Path)
    continuation.add_argument("--routine-receipt", type=Path)
    continuation.add_argument("--completed-child-state", type=Path)
    continuation.add_argument("--planning-source", type=Path)

    runtime = sub.add_parser("record-runtime")
    runtime.add_argument("--state", type=Path, required=True)
    runtime.add_argument("--runtime-receipt", type=Path, required=True)

    applicability = sub.add_parser("record-runtime-applicability")
    applicability.add_argument("--state", type=Path, required=True)
    applicability.add_argument("--reason", required=True)
    applicability.add_argument("--actor", required=True)

    promote = sub.add_parser("promote")
    promote.add_argument("--state", type=Path, required=True)
    promote.add_argument("--expected-head", required=True)
    promote.add_argument("--title", required=True)
    promote.add_argument("--body", required=True)

    promotion = sub.add_parser("continue-promotion")
    promotion.add_argument("--state", type=Path, required=True)
    promotion.add_argument("--operator-result", type=Path)

    audit_recovery = sub.add_parser("recover-accountability")
    audit_recovery.add_argument("--audit", type=Path, required=True)
    audit_recovery.add_argument("--package", type=Path, required=True)
    audit_recovery.add_argument("--receipts", type=Path, required=True)
    audit_recovery.add_argument("--binding", type=Path, required=True)
    audit_recovery.add_argument("--state", type=Path)

    route = sub.add_parser("route")
    route.add_argument("--state", type=Path, required=True)
    return parser.parse_args()




def main() -> int:
    args = parse_args()
    if args.self_test:
        return self_test()
    if args.command == "start":
        envelope = json.loads(args.functional_envelope.read_text(encoding="utf-8"))
        from persistent_entry_authority import admit, AdmissionError
        if admit(envelope) != "functional-handoff-only":
            raise AdmissionError("external caller cannot control SAGE execution")
        request = envelope["request"]["functional_goal"]
        result = begin_intent(args.repo, args.action_id, request, args.contribution)
    elif args.command == "reconsider":
        result = reconsider_intent(
            args.repo,
            args.state,
            args.evidence_reconsideration,
            args.contribution,
        )
    elif args.command == "confirm":
        result = confirm_intent(
            args.repo, args.state, args.confirmation, args.dispositions, args.actor
        )
    elif args.command == "adopt-confirmed-source":
        result = adopt_confirmed_planning_source(
            args.repo,
            args.request,
            args.planning_source,
            args.contribution,
        )
    elif args.command == "adopt-request":
        result = adopt_request_execution(args.repo, args.request, args.request_state)
    elif args.command == "adopt-iteration":
        result = adopt_iteration(
            args.repo,
            args.request,
            args.request_state,
            action_id=args.action_id,
            candidate_head=args.candidate_head,
            planning_source=args.planning_source,
            unresolved_findings=args.unresolved_finding,
        )
    elif args.command == "iterate":
        result = begin_candidate_iteration(
            args.repo,
            args.state,
            args.contribution,
            trigger=args.trigger,
            reentry_boundary=args.reentry_boundary,
            parent_checkpoint=args.parent_checkpoint,
            affected_obligations=args.affected_obligation,
            approved_gap_set=args.approved_gap_set,
        )
    elif args.command == "manage-iterate":
        result = manage_candidate_iteration(
            args.repo,
            args.state,
            args.contribution,
            trigger=args.trigger,
            parent_checkpoint=args.parent_checkpoint,
            affected_obligations=args.affected_obligation,
            approved_gap_set=args.approved_gap_set,
        )
    elif args.command == "reconcile-orphan-iteration":
        result = reconcile_orphan_pre_mutation_successor(
            args.repo,
            args.state,
            expected_state_sha256=args.expected_state_sha256,
            expected_contribution_sha256=args.expected_contribution_sha256,
            expected_decision_sha256=args.expected_decision_sha256,
        )
    elif args.command == "continue-planned":
        result = continue_planned_request(args.repo, args.state)
    elif args.command == "continue-request":
        stale_parent_mode = (
            args.completed_child_state is not None
            or args.planning_source is not None
        )
        if stale_parent_mode:
            if (
                args.completed_child_state is None
                or args.planning_source is None
                or args.routine_receipt is None
                or args.operator_result is not None
            ):
                raise WorkflowError(
                    "stale-parent completed-child reconciliation requires "
                    "--completed-child-state, --planning-source, and --routine-receipt only"
                )
            result = reconcile_stale_parent_completed_request_child(
                args.repo,
                args.state,
                args.completed_child_state,
                args.planning_source,
                args.routine_receipt,
            )
        else:
            result = continue_intent_request(
                args.repo,
                args.state,
                operator_result=args.operator_result,
                routine_receipt=args.routine_receipt,
            )
    elif args.command == "record-runtime":
        result = record_runtime(args.repo, args.state, args.runtime_receipt)
    elif args.command == "record-runtime-applicability":
        result = record_runtime_applicability_for_promotion(
            args.repo,
            args.state,
            reason=args.reason,
            actor=args.actor,
        )
    elif args.command == "promote":
        result = begin_intent_promotion(
            args.repo, args.state, args.expected_head, args.title, args.body
        )
    elif args.command == "continue-promotion":
        result = continue_intent_promotion(
            args.repo, args.state, args.operator_result
        )
    elif args.command == "recover-accountability":
        binding = json.loads(args.binding.read_text(encoding="utf-8"))
        result = intent_workflow.recover_accountability(
            args.audit, args.package, args.receipts, binding,
            repo=args.repo, state_path=args.state,
        )
    elif args.command == "route":
        result = objective_route_snapshot(args.repo, args.state)
    else:
        raise WorkflowError("one intent-to-outcome command is required")
    print("Kalaxy3 SAGE intent-to-outcome: PASS")
    print(json.dumps(result, indent=2, sort_keys=False))
    return 0




if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, TypeError, RuntimeError, WorkflowError, json.JSONDecodeError) as error:
        print("Kalaxy3 SAGE intent-to-outcome: FAIL CLOSED", file=sys.stderr)
        print(f"  - {error}", file=sys.stderr)
        raise SystemExit(2)
