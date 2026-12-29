# TP6 – Kubernetes 2 : Configuration, sondes, ressources, HPA et Helm

## Objectif

Ce TP consiste à améliorer le déploiement de l'application FastAPI
`capstone-api` dans Kubernetes.

Les principaux objectifs sont :

- Gérer la configuration avec ConfigMap et Secret.
- Configurer les sondes Liveness et Readiness.
- Définir les ressources CPU et mémoire.
- Mettre en place un Horizontal Pod Autoscaler (HPA).
- Tester le comportement de Kubernetes lors d'une montée en charge.
- Vérifier le mécanisme de rollback.
- Déployer l'application avec Helm.
- Utiliser une IA pour proposer une configuration Helm et la valider.

---

## Prérequis

Environnement utilisé :

- Windows avec PowerShell
- Docker Desktop
- Kubernetes avec Kind
- Cluster : `devops`
- Application : `capstone-api`
- Image Docker : `capstone-api:0.1`
- Python 3.12
- kubectl
- Helm

L'application FastAPI expose deux endpoints :

- `/health` : vérifie que l'application fonctionne.
- `/ready` : vérifie que l'application est prête à recevoir du trafic.

La route `/ready` retourne :

```json
{"ready": true}
```

Les tests automatisés ont été exécutés avec :

```powershell
pytest -q
```

Résultat observé :

```text
3 passed, 1 warning in 0.83s
```

Les trois tests ont réussi. Un avertissement de dépréciation
lié à Starlette a été affiché sans provoquer d'échec.

---

## 1. Gestion de la configuration avec ConfigMap et Secret

### 1.1 Objectif

L'objectif est de séparer la configuration de l'application
du code source et de l'image Docker.

Deux ressources Kubernetes sont utilisées :

- `api-config` : ConfigMap contenant la configuration non sensible.
- `api-secret` : Secret contenant une valeur de démonstration.

### 1.2 Configuration

Fichier utilisé :

```text
k8s/config.yaml
```

Le ConfigMap contient notamment :

```yaml
data:
  LOG_LEVEL: "info"
  APP_ENV: "dev"
```

Le Secret contient une clé `API_KEY` avec une valeur fictive
utilisée uniquement pour le TP.

Aucune valeur secrète réelle n'est affichée dans ce rapport.

### 1.3 Application

Commande :

```powershell
kubectl apply -f k8s/config.yaml
```

Vérification :

```powershell
kubectl get configmap,secrets -n capstone
```

Les ressources doivent être présentes dans le namespace
où elles sont utilisées.

### 1.4 Injection dans les Pods

La configuration est injectée dans le Deployment avec `envFrom`.

Vérification :

```powershell
kubectl set env deployment/capstone-api --list
```

Les références attendues sont :

```text
configmap/api-config
secret/api-secret
```

### 1.5 Modification du ConfigMap

Une modification du niveau de journalisation a été réalisée.

Commande utilisée :

```powershell
kubectl -n capstone patch configmap api-config --type merge -p '{"data":{"LOG_LEVEL":"debug"}}'
```

Cette commande correspond à la syntaxe PowerShell.

Résultat observé lors du TP :

```text
configmap/api-config patched
```

La modification a été acceptée par Kubernetes.

---

## 2. Configuration des sondes et des ressources

### 2.1 Liveness Probe

La sonde Liveness vérifie que l'application fonctionne toujours.

Configuration :

```yaml
livenessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 10
  timeoutSeconds: 2
  failureThreshold: 3
```

Si cette sonde échoue plusieurs fois, Kubernetes peut
redémarrer le conteneur.

### 2.2 Readiness Probe

La sonde Readiness vérifie que l'application est prête
à recevoir du trafic.

Configuration :

```yaml
readinessProbe:
  httpGet:
    path: /ready
    port: 8000
  initialDelaySeconds: 5
  periodSeconds: 5
  timeoutSeconds: 2
  failureThreshold: 3
```

Lorsqu'un Pod n'est pas Ready, Kubernetes peut le retirer
des endpoints disponibles du Service.

### 2.3 Vérification

Commande exécutée :

```powershell
kubectl describe pod -l app=capstone-api |
  Select-String -Pattern "Liveness|Readiness"
```

Résultat observé :

```text
Liveness:  http-get http://:8000/health
           delay=10s timeout=2s period=10s

Readiness: http-get http://:8000/ready
           delay=5s timeout=2s period=5s
```

Les deux sondes sont configurées avec les chemins attendus.

### 2.4 Gestion des ressources

Configuration prévue :

| Ressource | Request | Limit |
|-----------|---------|-------|
| CPU | 100m | 500m |
| Mémoire | 128Mi | 256Mi |

Les `requests` indiquent les ressources utilisées par Kubernetes
pour planifier les Pods sur les nœuds.

Les `limits` définissent les plafonds de consommation.

Ces paramètres permettent de mieux contrôler l'utilisation
des ressources et d'éviter qu'un conteneur monopolise
les capacités du cluster.

---

## 3. Installation de Metrics Server et configuration du HPA

### 3.1 Metrics Server

Metrics Server permet de collecter les métriques CPU
et mémoire utilisées notamment par le HPA.

Lors de l'installation sur Kind, une erreur TLS a été observée :

```text
x509: cannot validate certificate because
it doesn't contain any IP SANs
```

Cette erreur empêchait Metrics Server de récupérer
les métriques du nœud.

La configuration du TP prévoyait l'option :

```text
--kubelet-insecure-tls
```

Cette option désactive la vérification du certificat TLS
du kubelet.

Elle est réservée à cet environnement pédagogique local
et ne doit pas être utilisée comme solution standard
en production.

Commande de vérification :

```powershell
kubectl top pods
```

---

### 3.2 Configuration du HPA

Le Horizontal Pod Autoscaler ajuste le nombre de réplicas
selon l'utilisation des ressources.

Commande :

```powershell
kubectl get hpa
```

Résultat réellement observé :

```text
NAME           REFERENCE                 TARGETS
capstone-api   Deployment/capstone-api   cpu: 3%/70%

MINPODS   MAXPODS   REPLICAS
2         5         2
```

Interprétation :

- CPU observé : 3 %
- Objectif CPU configuré : 70 %
- Nombre minimum de réplicas : 2
- Nombre maximum de réplicas : 5
- Nombre de réplicas observé : 2

Le HPA est présent et sa configuration est visible.

### 3.3 Test de charge

L'objectif du test est de générer des requêtes HTTP
pour augmenter la consommation CPU de l'application.

Le HPA doit ensuite adapter le nombre de réplicas
si les conditions de montée en charge sont réunies.

Résultat disponible :

```text
CPU observé : 3 %
Réplicas observés : 2
Seuil configuré : 70 %
Maximum configuré : 5 réplicas
```

Les sorties conservées ne démontrent pas une augmentation
du nombre de réplicas pendant le test de charge.

La montée en charge reste donc à documenter avec une
capture de `kubectl get hpa` prise pendant le test.

Cette distinction évite de présenter le seuil configuré
de 70 % comme une consommation réellement observée.

---

## 4. Test de sonde cassée et rollback

### 4.1 Objectif

Cet exercice permet de vérifier le comportement de Kubernetes
lorsqu'une nouvelle version du Deployment contient
une configuration incorrecte.

### 4.2 Modification de la Readiness Probe

Le chemin normal :

```text
/ready
```

est temporairement remplacé par :

```text
/ready-casse
```

Ce chemin n'existe pas dans l'application FastAPI.

Le résultat attendu est une erreur HTTP 404 lors
des vérifications de readiness.

Le nouveau Pod peut alors rester :

```text
STATUS: Running
READY: 0/1
```

Un Pod non prêt n'est pas considéré comme disponible
pour recevoir le trafic normal du Service.

### 4.3 Rollback

La commande suivante permet de revenir
à la révision précédente :

```powershell
kubectl rollout undo deploy/capstone-api
```

Résultat observé lors du TP :

```text
deployment.apps/capstone-api rolled back
```

Vérification :

```powershell
kubectl rollout status deploy/capstone-api
```

Résultat observé :

```text
deployment "capstone-api" successfully rolled out
```

### 4.4 Vérification des Pods

Commande :

```powershell
kubectl get pods -l app=capstone-api
```

Résultat observé :

```text
NAME                           READY   STATUS    RESTARTS
capstone-api-fd5cfc75d-c7ffx   1/1     Running   1
capstone-api-fd5cfc75d-ftx67   1/1     Running   1
```

Les deux Pods sont opérationnels au moment
de cette vérification.

Les redémarrages précédents restent visibles
dans la colonne `RESTARTS`.

### 4.5 Historique des révisions

Commande :

```powershell
kubectl rollout history deploy/capstone-api
```

Cette commande permet de consulter les révisions
du Deployment.

La sortie actuelle de l'historique reste à ajouter
comme preuve complémentaire.

---

## 5. Déploiement avec Helm

### 5.1 Objectif

Helm permet de gérer les déploiements Kubernetes
à partir de templates et d'un fichier de configuration.

Le chart utilisé est :

```text
capstone-chart/
```

### 5.2 Configuration attendue

Le fichier `values.yaml` doit définir :

```yaml
replicaCount: 2

image:
  repository: capstone-api
  tag: "0.1"
  pullPolicy: IfNotPresent
```

Le chart doit également utiliser :

- Port du conteneur : 8000
- Liveness : `/health`
- Readiness : `/ready`

### 5.3 Validation du chart

Vérification de la structure :

```powershell
helm lint ./capstone-chart
```

Résultat indiqué dans les notes du TP :

```text
0 chart(s) failed
```

Génération des manifestes :

```powershell
helm template api ./capstone-chart
```

Simulation d'installation :

```powershell
helm install api ./capstone-chart --dry-run=client
```

Ces commandes permettent de contrôler la configuration
avant un déploiement réel.

### 5.4 Installation et désinstallation

Le TP prévoit une installation dans le namespace :

```text
helm-demo
```

Puis une désinstallation de la release.

Les résultats détaillés de ces opérations
restent à documenter.

---

## 6. Exercice IA : génération et validation de values.yaml

### 6.1 Objectif

Cet exercice illustre le principe :

**L'IA propose, l'humain valide.**

Une IA peut proposer une configuration Helm,
mais celle-ci doit être contrôlée avant utilisation.

### 6.2 Prompt proposé à l'IA

```text
Génère un fichier values.yaml pour un chart Helm
déployant une application FastAPI dans Kubernetes.

Contraintes :
- Image : capstone-api:0.1
- Deux réplicas
- Port du conteneur : 8000
- Liveness Probe : /health
- Readiness Probe : /ready
- ImagePullPolicy : IfNotPresent
- Service de type ClusterIP

La configuration doit être compatible avec
les templates existants du chart.
```

Ce prompt constitue une proposition reproductible.
Il ne remplace pas la trace du prompt réellement utilisé.

### 6.3 Validation humaine

Les commandes de validation sont :

```powershell
helm lint ./capstone-chart
helm template api ./capstone-chart
helm install api ./capstone-chart --dry-run=client
```

Les éléments à vérifier sont :

1. Le nom de l'image.
2. Le tag de l'image.
3. Le nombre de réplicas.
4. Le port du conteneur.
5. Les chemins des sondes.
6. La compatibilité avec les templates Helm.

### 6.4 Analyse critique

Les informations disponibles ne permettent pas
de confirmer quelles erreurs figuraient dans
la proposition initiale de l'IA.

Aucune correction non observée n'est donc présentée
comme ayant réellement été effectuée.

L'objectif est de conserver une trace des propositions,
des validations et des éventuelles corrections.

---

## 7. Bilan du TP6

| Critère | Résultat |
|---------|----------|
| ConfigMap et Secret | Ressources utilisées |
| Liveness Probe | Configurée sur /health |
| Readiness Probe | Configurée sur /ready |
| Requests et limits | Valeurs documentées |
| HPA | Configuré de 2 à 5 réplicas |
| Metrics Server | Problème TLS diagnostiqué |
| Test de charge | Montée des réplicas non démontrée |
| Rollback | Succès observé |
| Pods | 2 Pods Running et Ready |
| Helm | Validation lint indiquée |
| Exercice IA | Méthode de validation documentée |

---

## Conclusion

Ce TP a permis de renforcer le déploiement Kubernetes
de l'application FastAPI `capstone-api`.

Les principales notions étudiées sont :

- La séparation de la configuration et du code.
- La gestion des sondes de santé.
- Le contrôle des ressources CPU et mémoire.
- L'autoscaling horizontal avec HPA.
- La récupération après une mauvaise mise à jour.
- La gestion des déploiements avec Helm.
- La validation humaine des configurations proposées par l'IA.

Les résultats observés confirment notamment
que les deux Pods de l'application sont Ready
et que les sondes `/health` et `/ready` sont configurées.

Les preuves de montée en charge et certains résultats
détaillés de Helm restent à compléter pour finaliser l'audit.

### Estimation AWS Fargate

Région : Europe (Paris)
Modèle : On-Demand
Nombre de tâches : 2
CPU par tâche : 0,25 vCPU
Mémoire par tâche : 0,5 Go
Durée : 24 h/jour
Hypothèse mensuelle : 730 heures

Résultats AWS Pricing Calculator :

- CPU : 17,74 USD/mois
- Mémoire : 3,87 USD/mois
- Stockage temporaire : 0,00 USD/mois

**Coût total Fargate : 21,61 USD/mois**
 ### Architecture A (conteneurs managés)
Date : 24/12/2026  Région : Europe (Paris)  Source : AWS Pricing Calculator
Hypothèses : 24 h/24 (730 h/mois), à la demande, sans réservation ;
Fargate : 2 tâches <0,25 vCPU> ; RDS PostgreSQL <classe, stockage> ;
ALB : <réglages> ; S3 : 1 Go ; CloudWatch : 1 Go de logs Standard/mois,
rétention 1 mois, 5 métriques, 1 tableau de bord, 2 alarmes.

| Poste | USD/mois |
|---|---|
| AWS Fargate | 21,61 |
| RDS PostgreSQL | 17,99 |
| Application Load Balancer | 19,93 |
| Amazon S3 | 0,25 |
| CloudWatch | 2,30 |
| **Total** | **62,08** |
### Estimation Amazon S3

Région : Europe (Paris)
Classe de stockage : S3 Standard

Hypothèses :
- Stockage : 10 Go
- Requêtes PUT : 1 000/mois
- Requêtes GET : 10 000/mois

Résultats :
- Stockage : 0,24 USD/mois
- PUT : 0,0053 USD/mois
- GET : 0,0042 USD/mois

**Coût total Amazon S3 : 0,25 USD/mois**

Source : AWS Pricing Calculator.