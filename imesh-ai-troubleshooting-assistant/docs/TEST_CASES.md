# Test cases and demonstration record

Run these in the Langflow Playground after the Chroma collection has been populated.

## Case 1 — Concept question
**Question:** What is a Kubernetes Pod, and why can it contain more than one container?

**Expected checks:** The response should identify a Pod as the smallest deployable unit, explain that containers in a Pod share networking and can share volumes, and avoid confusing a Pod with a Deployment.

## Case 2 — Compare concepts
**Question:** What is the difference between a Deployment and a Pod?

**Expected checks:** The response should explain that a Pod is the runtime unit while a Deployment manages desired replicas and rollouts through ReplicaSets.

## Case 3 — Troubleshooting
**Question:** A Pod is stuck in Pending. What should I check first?

**Expected checks:** The response should recommend `kubectl describe pod` and namespace Events, then explain common scheduling causes such as insufficient resources, PVC binding, node selectors/affinity, and taints/tolerations. It should not recommend deleting the Pod as the first action.

## Case 4 — Service connectivity
**Question:** My Service has no endpoints. How do I debug it?

**Expected checks:** Check Service selectors against Pod labels, Pod readiness, endpoints, and targetPort.

## Add actual evidence
Create `docs/screenshots/` and save screenshots from your own Langflow run. Suggested names:
- `01-flow-canvas.png`
- `02-pod-answer.png`
- `03-pending-diagnostics.png`
- `04-retrieved-context.png`

Do not add fabricated screenshots or mark a case as passed without executing it.
