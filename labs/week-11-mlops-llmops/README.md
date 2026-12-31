# TP11 — MLOps & LLMOps

## 1. Objectifs

Ce TP met en pratique plusieurs éléments du MLOps et du LLMOps :

- Suivre les expériences et les métriques d'entraînement avec MLflow.
- Versionner les données avec DVC.
- Déployer un modèle de langage local avec Ollama sur Kubernetes.
- Exposer le modèle à travers une API FastAPI.
- Mesurer les performances de l'API sur plusieurs requêtes.
- Analyser les résultats et les limites des optimisations envisagées.

## 2. Suivi des expériences avec MLflow

Le script `ml/train.py` permet d'entraîner le modèle et d'enregistrer les informations de l'expérience dans MLflow.

Les éléments suivis comprennent :
- Les paramètres d'entraînement.
- Les métriques d'évaluation.
- Le modèle entraîné.

L'URI du serveur MLflow est récupérée depuis la configuration de l'environnement et n'est pas codée en dur dans le script.

### Comparaison des expériences

Deux configurations ont été étudiées :

| Expérience | `n_estimators` | `max_depth` |
|---|---:|---|
| run-faible | 1 | 1 |
| run-fort | 100 | None |

Les expériences et leur comparaison sont illustrées dans les captures suivantes.

![Expériences MLflow](docs/img/tp11-mlflow-runs.png)

![Comparaison MLflow](docs/img/imgtp11-mlflow-compare.png)

![Détails de la comparaison MLflow](docs/img/tp11-mlflow-compare-details.png)

Les valeurs détaillées des métriques sont consultables dans les résultats MLflow présentés dans ces captures.

**Limite identifiée :** l'exécution de l'entraînement dans GitHub Actions a rencontré une erreur de connexion au serveur MLflow (`Connection refused` sur `127.0.0.1:5000`). Le serveur n'étant pas disponible dans cet environnement d'exécution, cette tentative ne permet pas de conclure à une validation complète du workflow CI avec MLflow.

## 3. Versionnement des données avec DVC

DVC est utilisé pour versionner les données d'entraînement.

Fichiers concernés :
- `data/train.csv`
- `data/train.csv.dvc`

Le fichier `data/train.csv.dvc` est suivi par Git. Il contient les informations nécessaires pour identifier la version des données gérée par DVC.

La commande utilisée pour ajouter le jeu de données :

```bash
dvc add data/train.csv
```

Le fichier CSV lui-même est exclu du suivi Git au profit de son fichier de métadonnées DVC.

**Limite :** aucun remote DVC partagé n'est configuré. La synchronisation des données avec un stockage distant n'est donc pas démontrée dans ce TP.

## 4. Déploiement d'Ollama sur Kubernetes

Le déploiement d'Ollama est défini dans :

`k8s/ollama.yaml`

Les ressources Kubernetes comprennent :

- Un Deployment utilisant l'image `ollama/ollama:0.32.5`.
- Un Service nommé `ollama`.
- Un PersistentVolumeClaim de 5 Gi pour les modèles.
- Un port de service `11434`.
- Une sonde de disponibilité.
- Des demandes et limites de ressources mémoire.

Le modèle utilisé est :

`llama3.2:1b`

La capture suivante montre le déploiement :

![Déploiement Ollama](docs/img/tp11-ollama.png)

Une capture documente également un incident lié à la mémoire rencontré pendant les essais :

![Incident mémoire Ollama](docs/img/tp11-ollama-oom.png)

Cet incident souligne l'importance du dimensionnement des ressources pour l'exécution locale d'un LLM.

## 5. API FastAPI — Endpoint `/ask`

L'API est implémentée dans :

`app/main.py`

L'endpoint `/ask` permet d'envoyer une question au modèle Ollama et de récupérer une réponse.

Les informations retournées comprennent :

- `answer` : réponse générée.
- `latency_s` : durée de traitement en secondes.
- `tokens_in` : nombre de tokens en entrée.
- `tokens_out` : nombre de tokens en sortie.
- `tokens_per_s` : débit de génération.

L'API prévoit également la gestion des erreurs de communication avec le service de génération, notamment les erreurs HTTP 503 et 504.

![Endpoint Ask](docs/img/tp11-ask.png)

## 6. Tests de l'API

Les tests automatisés ont été exécutés avec Pytest.

Résultat obtenu :

```text
6 passed, 2 warnings
```

Les avertissements observés concernent une dépréciation liée à Starlette et HTTPX. Ils n'ont pas empêché la réussite des tests.

Les appels au modèle sont simulés dans les tests afin de vérifier le comportement de l'API sans dépendre d'un serveur Ollama réel.

## 7. Benchmark des performances

Un script PowerShell a été développé :

`labs/week-11-mlops-llmops/bench.ps1`

Il permet de réaliser une phase de préchauffage, puis d'envoyer 20 requêtes à l'API et de collecter les mesures.

Les résultats sont enregistrés dans :

- `labs/week-11-mlops-llmops/bench-avant.csv`
- `labs/week-11-mlops-llmops/bench-apres.csv`

### Résultats mesurés

| Indicateur | Avant | Après |
|---|---:|---:|
| Nombre de requêtes mesurées | 20 | 20 |
| Médiane (s) | 26,07 | 32,02 |
| p95 (s) | 37,99 | 39,80 |
| Tokens d'entrée moyens | 36 | 36 |
| Tokens de sortie moyens | 55 | 55 |

![Benchmark avant](docs/img/tp11-bench-avant.png)

Les résultats montrent que la médiane et le p95 sont plus élevés lors de la seconde série de mesures.

La comparaison ne démontre donc pas de gain de performance.

**Précaution d'interprétation :** la variable `OLLAMA_NUM_PREDICT` a été définie à 64 dans la configuration Kubernetes, mais le code FastAPI vérifié ne transmet pas cette variable dans les options de génération Ollama. Il n'est donc pas possible d'attribuer les différences de performances à une limitation effective du nombre de tokens.

Les deux séries constituent des mesures exploratoires et non une preuve de l'efficacité de cette optimisation.

## 8. Analyse des propositions d'optimisation par IA

Plusieurs pistes ont été envisagées :

| Proposition | État | Analyse |
|---|---|---|
| Réduire le nombre maximal de tokens générés | Configuration à 64, non appliquée dans l'appel Ollama vérifié | Gain non démontré |
| Utiliser `OLLAMA_KEEP_ALIVE` | Non testé | Pourrait limiter les rechargements du modèle après inactivité, avec une occupation mémoire prolongée |
| Utiliser un modèle plus léger ou quantifié | Non testé | Peut réduire les ressources nécessaires, mais nécessite une comparaison de qualité |
| Ajuster les paramètres CPU | Non testé | Le gain dépend de l'environnement et de la charge |

L'analyse montre qu'une proposition de l'IA ne doit pas être considérée comme une optimisation validée sans test et mesure.

Une optimisation doit être évaluée sur deux dimensions :
- Les performances : latence, débit et consommation des ressources.
- La qualité : pertinence, complétude et absence de réponses tronquées.

La qualité des réponses n'a pas fait l'objet d'une évaluation comparative suffisamment contrôlée pour conclure à une amélioration ou une dégradation causée par la configuration testée.

## 9. Bilan et limites

| Élément | Résultat |
|---|---|
| Entraînement et suivi MLflow | Implémentés ; exécution CI avec serveur MLflow non validée |
| Versionnement DVC | Fichier `.dvc` suivi par Git ; remote non configuré |
| Déploiement Ollama | Déployé sur Kubernetes |
| API `/ask` | Implémentée |
| Mesures de performance | Deux séries de 20 requêtes réalisées |
| Tests automatisés | 6 tests réussis |
| Optimisation des performances | Gain non démontré |
| Comparaison de qualité des réponses | Non évaluée de manière contrôlée |

### Conclusion

Ce TP m'a permis de mettre en place une chaîne expérimentale associant entraînement et suivi MLflow, versionnement des données avec DVC, déploiement d'un LLM sur Kubernetes et exposition par une API FastAPI.

Les mesures montrent que la réduction supposée du nombre de tokens n'a pas démontré de gain de performance. La configuration doit encore être reliée correctement au code d'appel Ollama avant de pouvoir refaire une comparaison valable.

Ce travail met en évidence un point essentiel du MLOps et du LLMOps : une amélioration doit être justifiée par des mesures reproductibles et une vérification de la qualité, et non simplement par une modification de configuration.