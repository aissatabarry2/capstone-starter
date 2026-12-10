# TP5 – Kubernetes 1 : Deployment & Service

## Prérequis
Docker, kind, kubectl. Image `capstone-api:0.1` (TP4).

## Cluster
kind create cluster --name devops
kubectl get nodes        # devops-control-plane   Ready

## Image
docker build -t capstone-api:0.1 .
kind load docker-image capstone-api:0.1 --name devops

## Déploiement
kubectl apply -f k8s/
kubectl rollout status deploy/capstone-api
kubectl get deploy,pods,svc,endpoints
(capture : docs/img/tp5-get-pods.png)

## Test de l'API
kubectl port-forward svc/capstone-api 8080:80
curl -s localhost:8080/health   # résultat : {"status":"ok"}

## Erreur volontaire : ImagePullBackOff
(le compte rendu de 5 lignes de l'étape 8)

## Exercices
- Scale à 4 : …
- Suppression d'un Pod : …
- Changement de tag 0.2 : …

## Exercice IA
- Prompt : …
- Ce que l'IA a dit : …
- Ce que j'ai vérifié / corrigé : …