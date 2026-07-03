---
name: stack-k8s-openshift
description: Kubernetes + OpenShift conventions — manifests, kustomize/helm, dry-run oracles, OpenShift deltas, prod safety. Use for any infra/deploy task.
---
# K8s / OpenShift

## Manifest discipline
- Declarative only: kustomize overlays (base/ overlays/{env}) or helm —
  match repo; never `kubectl edit`-style drift.
- Every workload: resources requests+limits, liveness+readiness probes,
  securityContext (runAsNonRoot, no privileged), labels
  app.kubernetes.io/{name,instance,part-of}.
- Config via ConfigMap; secrets via Secret refs (SealedSecrets/ESO if
  repo has them) — NEVER inline secret values in manifests or values
  files.
- Networking: Service + Ingress (K8s) / Route (OpenShift); state which
  target each manifest serves.

## OpenShift deltas (state target platform per file)
- Routes ≠ Ingress; SCCs ≠ PSS (default restricted-v2: no root, no
  fixed UIDs — images must tolerate arbitrary UIDs); DeploymentConfig
  is legacy — use Deployment; ImageStreams only if repo already does;
  `oc` mirrors kubectl + adds routes/projects.

## External oracles (run before ANY review)
`kubectl apply --dry-run=server -f …` (or `oc apply --dry-run=server`) ·
`kustomize build overlays/{env} > /dev/null` · `helm lint && helm
template` · kubeconform if in repo.

## Prod safety (absolute)
- Mutating commands (apply/rollout/scale) hit permission ask: present
  context+namespace, resources, and the ROLLBACK command before asking.
- delete/scale-to-zero: never. Rollback = `kubectl rollout undo` or
  git-revert + re-apply (GitOps repos: revert only, let the operator
  reconcile).
- Runbook per change: deploy steps + expected output per step + rollback.
references/: openshift-scc-notes.md, probe-patterns.md, gitops-flow.md
