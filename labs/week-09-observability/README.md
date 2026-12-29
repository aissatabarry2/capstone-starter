# TP9 – Observabilité : Prometheus, Grafana, incident simulé

## Prérequis
Docker Desktop et Docker Compose. Ports libres : 8000 (API), 9090 (Prometheus), 3000 (Grafana).

## 1. Lancer la pile
```powershell
docker compose up -d --build
docker compose ps
```
Services attendus : `api`, `db`, `prometheus`, `grafana`.
Arrêt en fin de séance : `docker compose down`.

## 2. Collecte Prometheus
http://localhost:9090/targets : la cible `capstone-api` est **UP**.
Configuration : `monitoring/prometheus.yml`, cible `api:8000` (nom du service Compose,
pas `localhost`), intervalle de collecte de 5 s.

![Cible Prometheus UP](../../docs/img/tp9-targets-up.png)

## 3. Requêtes PromQL
Les appels vers `/metrics` (faits par Prometheus lui-même) sont exclus avec
`path!~"/metrics.*"` : ils ne représentent pas du trafic utilisateur.

| Mesure | Requête | Valeur observée |
|---|---|---|
| Taux de requêtes | `sum(rate(http_requests_total{path!~"/metrics.*"}[1m]))` | environ 4 à 5 req/s pendant l'envoi de trafic, proche de 0 au repos |
| Taux d'erreurs 5xx | `(sum(rate(http_requests_total{status=~"5..",path!~"/metrics.*"}[1m])) or vector(0)) / sum(rate(http_requests_total{path!~"/metrics.*"}[1m]))` | 0 en fonctionnement normal, environ 80 % pendant l'incident |
| Latence p95 | `histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket{path!~"/metrics.*"}[5m])) by (le))` | environ 4,8 ms |

Remarque sur la latence : la valeur de 4,75 à 4,8 ms est une interpolation dans le premier
intervalle de l'histogramme (jusqu'à 5 ms). Elle signifie que pratiquement toutes les requêtes
durent moins de 5 ms ; il ne faut pas lire cette valeur comme une mesure précise.

## 4. Tableau de bord Grafana
Dashboard `Capstone API` avec 3 panneaux : taux de requêtes, taux d'erreurs 5xx et latence p95
(période de 15 minutes, rafraîchissement toutes les 5 s).
La source de données Prometheus est provisionnée par
`monitoring/grafana/datasources/prometheus.yml`.

![Dashboard Capstone API](../../docs/img/tp9-dashboard.png)

Export JSON versionné : `monitoring/grafana/dashboard-capstone.json`.

## 5. Alerte
`monitoring/alerts.yml` : règle `HighErrorRate`, déclenchée quand plus de 5 % des requêtes
répondent en 5xx pendant 30 secondes.

![Alerte HighErrorRate en FIRING](../../docs/img/tp9-alerte-firing.png)

## 6. SLI, SLO et budget d'erreur

### Définitions
- **SLI** : un indicateur mesuré sur l'API (ce qu'on observe).
- **SLO** : l'objectif fixé pour cet indicateur (ce qu'on vise).
- **Budget d'erreur** : la part d'échecs tolérée par le SLO.

### Tableau des SLI et SLO

| SLI | Ce qu'on mesure | Requête PromQL | SLO proposé |
|---|---|---|---|
| Disponibilité | part des requêtes qui ne répondent pas en 5xx | `1 - (sum(rate(http_requests_total{status=~"5..",path!~"/metrics.*"}[5m])) or vector(0)) / sum(rate(http_requests_total{path!~"/metrics.*"}[5m]))` | 99,5 % sur 30 jours |
| Taux d'erreurs | part des requêtes en 5xx | `(sum(rate(http_requests_total{status=~"5..",path!~"/metrics.*"}[5m])) or vector(0)) / sum(rate(http_requests_total{path!~"/metrics.*"}[5m]))` | moins de 0,5 % |
| Latence | p95 de la durée des requêtes (95 % des requêtes vont plus vite que cette valeur) | `histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket{path!~"/metrics.*"}[5m])) by (le))` | moins de 300 ms |

Mesure observée : p95 d'environ 4,8 ms, très en dessous de l'objectif de 300 ms.

La disponibilité et le taux d'erreurs mesurent la même chose vue de deux côtés
(disponibilité = 1 − taux d'erreurs). Ils sont conservés séparément parce que le TP
demande trois SLI.

### Pourquoi ces seuils
- **99,5 %** : un objectif réaliste pour une API de projet hébergée sur une seule machine.
  Viser 99,99 % n'aurait pas de sens sans redondance.
- **0,5 % d'erreurs** : c'est l'autre face du même objectif (100 % − 99,5 %).
- **p95 < 300 ms** : au-delà, l'utilisateur perçoit une API lente ; l'API est simple,
  cet objectif est atteignable.
- **p95 plutôt que la moyenne** : la moyenne cache les requêtes lentes, le p95 les révèle.

### Budget d'erreur
SLO de 99,5 % sur 30 jours → 0,5 % de requêtes peuvent échouer.
En équivalent de temps d'indisponibilité totale : 30 jours = 43 200 minutes ;
43 200 × 0,005 = **216 minutes, soit 3 h 36 min**.

Limites : ce calcul en temps suppose un trafic régulier (le budget se compte en réalité en
requêtes). Les requêtes du TP sont mesurées sur une fenêtre de 5 minutes, car la pile est
récente et ne conserve pas 30 jours de données.

### Impact de l'incident simulé sur le budget
Le taux d'erreurs est monté à environ 80 % vers 12:20 le 29/12/2026. L'incident a duré environ 4 minutes (alerte FIRING vers 12:20, retour à Inactive vers 12:24), soit 4 × 0,8 = 3,2 minutes d'indisponibilité équivalente sur 216, c'est-à-dire environ 1,5 % du budget d'erreur mensuel (3,2 / 216 = 1,48 %). Le taux d'erreurs (80 %) était environ 160 fois supérieur à l'objectif de 0,5 %, ce qui a déclenché l'alerte `HighErrorRate`. La durée est approximative (à une minute près) : elle est déduite des heures de l'alerte et de la courbe du dashboard.

## 7. Incident simulé et postmortem
L'incident a été provoqué en appelant `/error` en boucle, mélangé à quelques appels `/health` :

```powershell
1..400 | ForEach-Object {
  curl.exe -s -o NUL http://localhost:8000/error
  if ($_ % 4 -eq 0) { curl.exe -s -o NUL http://localhost:8000/health }
  Start-Sleep -Milliseconds 100
}
```

- Vers 12:20 : le taux d'erreurs monte, l'alerte `HighErrorRate` passe à FIRING.
- Vers 12:24-12:25 : les erreurs s'arrêtent, l'alerte repasse à Inactive.

Les logs de l'API conservent 410 lignes `GET /error` en 500 (les 400 appels de la boucle plus environ 10 appels de tests précédents), ce qui confirme que l'incident a bien eu lieu et que l'API a répondu comme prévu (`docker compose logs api --no-log-prefix | Select-String "GET /error"`).

Analyse détaillée : voir [POSTMORTEM.md](POSTMORTEM.md).

| Avant l'incident | Pendant l'incident | Après l'incident |
|---|---|---|
| ![avant](../../docs/img/tp9-avant-incident.png) | ![pendant](../../docs/img/tp9-pendant-incident.png) | ![après](../../docs/img/tp9-apres-incident.png) |

Les captures avant, pendant et après ont été prises sur les premiers dashboards, qui ne
contenaient qu'un panneau chacun (taux d'erreurs). Le dashboard final regroupe les trois panneaux.

## 8. Exercice IA : résumé de logs comparé à mon analyse

L'IA utilisée est Claude. Les logs analysés sont les 100 dernières lignes de l'API,
obtenues avec `docker compose logs api --tail 100` (aucune donnée sensible).

Prompt : « Résume ces logs et identifie l'incident. »

### Mon analyse
Dans ces 100 lignes, je vois surtout des appels à `/metrics` en 307 puis `/metrics/` en 200,
répétés très régulièrement : c'est Prometheus qui collecte les métriques. Je vois aussi des
appels à `/health` en 200 environ toutes les 30 secondes, depuis 127.0.0.1. Je ne vois aucune
ligne `/error` ni aucun code 5xx : l'incident n'est pas dans cet extrait.

### Résumé proposé par l'IA
- Les logs montrent un fonctionnement normal : collecte Prometheus toutes les 5 secondes
  (une redirection 307 puis une réponse 200 à chaque fois) et un contrôle `/health` toutes
  les 30 secondes, depuis l'intérieur du conteneur (le `HEALTHCHECK` du Dockerfile).
- Aucun incident n'est visible : pas de `/error`, pas de 4xx ni de 5xx. L'extrait couvre
  environ 4 minutes (46 collectes), alors que l'incident est plus ancien.
- Observations : tout le trafic vient d'une seule connexion Prometheus réutilisée, les logs
  n'ont pas d'horodatage, et la redirection de `/metrics` double le nombre de lignes.

### Comparaison
- **Ce que l'IA a vu juste** : l'origine des appels (Prometheus et le HEALTHCHECK), la
  cadence, et surtout l'absence d'incident dans l'extrait, ce qui correspond à mon analyse.
- **Ce qu'elle a ajouté** : la période couverte (environ 4 minutes, déduite du nombre de
  collectes) et les pistes d'amélioration (horodatage, redirection).
- **Ce qu'elle ne pouvait pas deviner** : que l'incident était volontaire, qu'il a eu lieu
  vers 12:20, et ce que mes captures et l'alerte montrent. Un résumé de logs ne remplace pas
  les métriques : c'est le dashboard et l'alerte qui ont révélé l'incident.
- **Vérification** : j'ai recoupé avec la configuration (`scrape_interval: 5s`, `HEALTHCHECK
  --interval=30s` dans le Dockerfile) : les cadences correspondent.
- **Piste d'amélioration identifiée, non appliquée** : mettre `metrics_path: /metrics/` dans
  `prometheus.yml` supprimerait la redirection 307 et diviserait par deux les lignes de log.

## Sécurité et limites
- Aucun mot de passe ni jeton n'est commité. Le mot de passe admin par défaut de Grafana doit
  être changé hors TP (Grafana le demande à la première connexion).
- Labels de métriques : `method`, `path` et `status`. Le label `path` ne prend que quelques
  valeurs fixes (`/health`, `/error`, `/metrics`, `/metrics/`), donc la cardinalité reste faible.
  Avec des identifiants dans l'URL, elle exploserait ; il faudrait alors regrouper les chemins.
- Configuration de TP : collecte toutes les 5 s (en production, 15 à 60 s), pas de
  notification d'alerte (Alertmanager non installé), pas de volume persistant pour Prometheus.
- Logs sans horodatage ni identifiant de requête : difficiles à corréler avec les métriques.