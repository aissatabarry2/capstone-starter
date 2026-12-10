# TP6 – Kubernetes 2 : config, sondes, limites, HPA, Helm

## Prérequis
Cluster kind-devops, image capstone-api:0.1 (avec /ready), kubectl, helm.

## 1. Configuration
kubectl apply -f k8s/config.yaml
kubectl get cm,secret
kubectl exec deploy/capstone-api -- printenv LOG_LEVEL   # info
(le Secret ne contient qu'un placeholder, valeur non affichée)

## 2. Sondes et ressources
Liveness /health (délai 10 s), readiness /ready (délai 5 s).
requests 100m / 128Mi, limits 500m / 256Mi. Explication : …
kubectl describe pod -l app=capstone-api | grep -A3 -i probe

## 3. metrics-server et HPA
Installation + option --kubelet-insecure-tls (TP uniquement).
kubectl top pods
kubectl get hpa      (capture : docs/img/tp6-hpa.png)
Test de charge : CPU 3 % → XX %, réplicas 2 → X.

## 4. Sonde cassée et rollback
Readiness /ready-casse → nouveau Pod 0/1, anciens Pods toujours Ready.
kubectl rollout undo deploy/capstone-api → retour à 2/2 Ready.

## 5. Helm
helm lint capstone-chart       # 0 chart(s) failed
helm template api ./capstone-chart
helm install api ./capstone-chart --dry-run=client
Installation réelle dans helm-demo puis uninstall.

## Exercice IA
- Prompt : …  - Proposition : …  - Corrections : …  - Validation : lint + dry-run OK