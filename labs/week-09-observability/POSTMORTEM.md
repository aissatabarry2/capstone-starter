# Postmortem – Incident simulé : taux d'erreurs 5xx élevé (TP9)

**Date :** 29/12/2026
**Durée :** environ 4 minutes (de 12:20 environ à 12:24 environ, estimée d'après l'alerte et le dashboard)
**Gravité :** simulée (aucun utilisateur réel concerné)
**Auteur :** Aïssata
**Statut :** résolu

## Résumé
Un pic d'erreurs 5xx a été provoqué volontairement en appelant en boucle la route `/error`
de l'API, mélangée à quelques appels `/health`. L'alerte `HighErrorRate` s'est déclenchée,
puis est revenue à l'état Inactive quand le trafic normal est revenu.

## Impact
- Environ 80 % des requêtes répondaient en 5xx pendant l'incident (panneau « Taux d'erreurs 5xx »).
- La latence p95 est restée stable, autour de 4,8 ms : la route `/error` répond vite,
  l'incident ne se voit donc pas dans la latence.
- Budget d'erreur consommé : environ 1,5 % du budget mensuel (voir le README, section 6).

## Chronologie
| Heure (29/12/2026) | Événement |
|---|---|
| ~12:19 | Début de l'envoi des appels à `/error` (heure estimée) |
| ~12:20 | Le taux d'erreurs dépasse 5 % ; l'alerte passe en `Pending` puis `Firing` |
| ~12:20 à ~12:24 | Taux d'erreurs d'environ 80 % ; alerte `Firing` (capture jointe) |
| ~12:24 | Fin de l'injection d'erreurs |
| ~12:24-12:25 | Le taux revient à 0 ; l'alerte repasse à `Inactive` |

## Cause racine
Appels répétés à la route `/error`, qui renvoie volontairement une erreur 500.
Aucune panne réelle de l'API : l'incident est un exercice.

## Détection
- Le dashboard Grafana montre la hausse du taux d'erreurs.
- Prometheus déclenche `HighErrorRate` (plus de 5 % d'erreurs pendant 30 secondes).
- Délai de détection d'environ 30 secondes à 1 minute, dû au `for: 30s` et à la fenêtre de calcul de 1 minute.

## Ce qui a bien fonctionné
- La cible `capstone-api` était UP et les métriques arrivaient toutes les 5 secondes.
- L'alerte s'est déclenchée, puis est revenue à Inactive toute seule.
- L'exclusion de `/metrics` des mesures évite de compter le trafic de Prometheus.

## Ce qui a moins bien fonctionné
- Aucune notification : sans Alertmanager, il faut regarder l'écran pour voir l'alerte.
- Les premiers panneaux ont été créés dans des dashboards séparés, puis regroupés.
- Prometheus n'a pas de volume persistant : les données disparaissent si le conteneur est recréé.
- La latence ne révèle pas ce type d'incident : il faut surveiller le taux d'erreurs.

## Actions correctives
| Action | Responsable | Échéance |
|---|---|---|
| Ajouter Alertmanager pour envoyer une notification | Aïssata | à planifier |
| Ajouter une alerte sur la latence p95 supérieure à 300 ms | Aïssata | à planifier |
| Monter un volume pour conserver les données de Prometheus | Aïssata | à planifier |
| Journaliser un identifiant de requête dans les logs | Aïssata | à planifier |

## Leçons
Les métriques et l'alerte ont permis de détecter l'incident en moins d'une minute,
mais sans notification la détection dépend de la présence d'une personne devant l'écran.
Mesurer plusieurs signaux (erreurs et latence) est nécessaire, car l'un ne révèle pas
toujours ce que l'autre voit. Un postmortem décrit des causes et des actions, pas des fautes.

## Captures
`docs/img/tp9-alerte-firing.png`, `docs/img/tp9-pendant-incident.png`,
`docs/img/tp9-avant-incident.png`, `docs/img/tp9-apres-incident.png`
(les captures avant, pendant et après ont été prises sur les premiers dashboards d'un seul panneau).