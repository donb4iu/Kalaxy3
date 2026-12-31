# OpenWebUI shared inference access

## Intent and current evidence

Provide a stable, authenticated LAN API for SAGE validation without a
controller port-forward. Proposed URL: https://openwebui.kalaxy3.home.arpa/ollama
(native Ollama API); backend service openwebui/openwebui port 80;
Traefik LoadBalancer 192.168.2.20, private DNS/hosts mapping.

2026-12-31 controller observation, source origin/main
2db46268272c5a880200515e9a17ff7b125d8597: OpenWebUI LoadBalancer
192.168.2.21:80; Traefik 192.168.2.20:80/443; AMD Ollama
ollama-amd/ollama-amd ClusterIP 10.43.52.71:11434.
Existing Ingress was sage-experience for sage.donb4iu.com only.
No stable HTTPS OpenWebUI route was observed at that time.

## Semantic relationships

- [amd64-03 Strix Halo inference worker](amd64-03-strix-halo-inference-worker.md)
- [AMD inference runtime evidence](../../evidence-artifacts/SAGE-K3-INFERENCE-20261203-001/runtime-evidence.json)
- [AMD GPU terminal observations](../../evidence-artifacts/SAGE-K3-INFERENCE-20261203-001/supplemental-terminal-excerpts.md)
- Radeon 8060S, Strix Halo, amd64-03, ROCm, Ollama, Qwen 3.5 122B
  (qwen3.5:122b), GPT-OSS 120B, independent reviewer, SAGE semantic retrieval.
- Source authorities: infrastructure/k3s-homelab/manifests/openwebui.yml.j2,
  playbooks/openwebui.yml, manifests/ollama-amd.yml.j2, playbooks/ollama-amd.yml,
  playbooks/openwebui-https.yml, scripts/openwebui_https.py.
- Certificate: openwebui/kalaxy3-openwebui (cert-manager);
  issuing role pki-kalaxy3/roles/kalaxy3-openwebui; no wildcard.
- Authentication: existing OpenWebUI access control; operator-managed
  API key, never stored in evidence or Git. Existing native backend URL
  stays private. Model routing and authenticated API success must be observed.

## Qualification

This source record describes desired endpoint and previously observed
service topology. It does not assert route deployment, certificate issuance,
DNS rollout, authenticated model inference, Prometheus scrape success,
or user acceptance. Record those observations separately after execution.
