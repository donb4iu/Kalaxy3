# Permanent internal inference HTTPS

Use https://openwebui.kalaxy3.home.arpa/ollama for native Ollama requests.
The route uses the existing Traefik websecure entrypoint and OpenWebUI
authentication; raw Ollama is not newly exposed. Existing OpenWebUI HTTP
LoadBalancer remains unchanged in this increment; avoid sending credentials
over it. Internal OpenWebUI-to-Ollama and Traefik-to-OpenWebUI TLS are not
claimed; migrate them independently under shared TLS lifecycle.

Recovery sequence:
1. Recover existing OpenBao custody, encrypted Raft snapshot, and service
   root; reconcile cert-manager and the already scoped cert-manager ingress
   NetworkPolicy. No new CA or widening.
2. Recover OpenWebUI with its existing playbook; verify anonymous API
   denial. Original OpenWebUI deployment, models, and credentials unchanged.
3. Restore the exact issuer role and policy using the explicit controller
   custody operation below. This reuses the previously qualified
   kalaxy3-service-pki-foundation-v2 and kalaxy3-minio-issuer-v1 helpers
   in Downloads, verified by SHA-256. Full repository integration of those
   prior custody helpers remains an outstanding separate contribution.
4. Run the repository-owned playbook:
   `playbooks/openwebui-https.yml`. It orders namespace identity,
   certificate issuance, then ingress; validates API admission and uses the
   service root for TLS and anonymous denial. Do not bypass verification.
5. Manage the controller private hosts entry via the same playbook's
   `--tags controller_dns --ask-become-pass`. Use existing private DNS or
   equivalent managed hosts entries on additional LAN clients.
6. Use an existing authorized OpenWebUI API key (or create a dedicated
   non-admin key through existing access management). Configure client
   application trust to the existing public root; never use HTTP or
   skip certificate verification.

Controller custody operation, after source review and promotion:
`python3 infrastructure/k3s-homelab/scripts/openwebui_https.py configure`.
Use existing recovery passphrase and off-host SMB snapshot target.
No extra workload, credentials, scheduler, CA, or Cloudflare public route.

Observability: the existing OpenWebUI monitoring remains unchanged;
the playbook emits HTTPS and anonymous denial observations. Existing shared
certificate readiness/expiration alerts apply once the Certificate exists.
Application HTTPS endpoint scrape/availability and real renewal are not yet
qualified. No incremental workload resource request; existing components
handle the route. Measure incremental utilization if material.

Rollback: remove only the new named Ingress from its namespace and approved
hosts entry after consumers are stopped, preserving certificate and existing
services. Do not remove any CA or change existing backend addresses.
