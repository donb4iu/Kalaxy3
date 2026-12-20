"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const template = fs.readFileSync(path.join(__dirname, "sage-experience.yaml.j2"), "utf8");
const match = template.match(/<script id="sage-readiness-client">([\s\S]*?)<\/script>/g);
assert.equal(match.length, 1);
const source = match[0].replace(/^<script[^>]*>|<\/script>$/g, "");
const context = vm.createContext({});
vm.runInContext(source, context);
const validate = vm.runInContext("validateReadiness", context);
const now = Date.parse("2026-12-20T22:34:30Z");
const good = {
  schema_version: "1.0",
  source: "kubernetes-deployment-status",
  observed_at: "2026-12-20T22:34:01Z",
  rows: [
    {namespace:"radar", name:"radar", label:"Radar", ready:1, desired:1, state:"ready"},
    {namespace:"observability", name:"kube-prometheus-stack-grafana", label:"Grafana", ready:0, desired:1, state:"degraded"},
    {namespace:"ollama-amd", name:"ollama-amd", label:"AMD inference workload", ready:0, desired:0, state:"scaled-zero"}
  ]
};
assert.equal(validate(good, now).stale, false);
assert.match(validate(good, now).rows[1], /0\/1 replicas ready/);
assert.match(validate(good, now).rows[2], /Scaled to zero/);
assert.equal(validate(good, now + 360000).stale, true);
assert.throws(() => validate({...good, observed_at:"2026-12-21T01:00:00Z"}, now));
assert.throws(() => validate({...good, observed_at:"2026-02-30T01:00:00Z"}, now));
assert.throws(() => validate({...good, rows:[]}, now));
for (const change of [{label:"<script>bad</script>"}, {state:"ready", ready:0}, {desired:"1"}]) {
  const bad = structuredClone(good);
  Object.assign(bad.rows[0], change);
  assert.throws(() => validate(bad, now));
}
const unavailable = structuredClone(good);
unavailable.rows[0] = {...unavailable.rows[0], state:"unavailable"};
assert.match(validate(unavailable, now).rows[0], /Observation unavailable/);
assert.match(source, /cache: "no-store"/);
assert.match(source, /redirect: "error"/);
assert.match(source, /textContent/);
assert.doesNotMatch(source, /innerHTML/);
console.log("PASS actual dashboard client: bounded rows, stale, missing, future and malformed observations");
