# TP10 – DevSecOps et GitOps

## Objectif
Ajouter à la CI une détection de secrets, un scan de vulnérabilités et un SBOM, puis déployer
le dossier `k8s/` avec Argo CD (GitOps) sur le cluster kind.

## Prérequis
Docker Desktop, cluster kind `kind-devops`, kubectl, dépôt public GitHub
(`aissatabarry2/capstone-starter`). Argo CD v3.6.7.

## 1. Pipeline de sécurité (`.github/workflows/security.yml`)

| Contrôle | Outil | Comportement |
|---|---|---|
| Secrets | gitleaks-action v3 | analyse de l'historique complet (`fetch-depth: 0`) |
| Dépendances et image | Trivy | rapport HIGH et CRITICAL ; la barrière permanente échoue si CRITICAL (`ignore-unfixed: true`) |
| Inventaire | Syft (sbom-action) | SBOM CycloneDX publié en artefact `sbom` |

Le workflow se déclenche sur les pull requests, sur `main` et à la demande (`workflow_dispatch`).

Résultats sur le code du projet :
- gitleaks : aucun secret détecté ;
- Trivy : 0 vulnérabilité HIGH, 0 CRITICAL (avec `ignore-unfixed`) ;
- SBOM : 2 840 composants.

![Pipeline security vert](../../docs/img/tp10-security-vert.png)

## 2. Chaîne d'approvisionnement
Le 19/03/2026, Trivy 0.69.4 et l'action `trivy-action` ont été compromis : des tags de version
ont été réécrits pour distribuer du code malveillant. Un tag peut être modifié après coup,
un hash de commit non. Les actions tierces (gitleaks v3.0.0, sbom-action v0.24.0,
trivy-action v0.36.0) sont donc épinglées par hash de commit, avec la version en commentaire.

## 3. SBOM
L'artefact `sbom` (format CycloneDX JSON) est publié à chaque exécution, même en cas d'échec
d'un scan. Il contient 2 840 composants (paquets du système de l'image et dépendances Python).

![Artefact SBOM](../../docs/img/tp10-sbom-artifact.png)

## 4. La CI bloque une vulnérabilité (exercice 1)
Une branche jetable (`demo/vulnerable-dependency`, jamais fusionnée) a ajouté
`Werkzeug==0.14.1`, une version ancienne et vulnérable.

- Trivy a signalé **4 vulnérabilités HIGH et aucune CRITICAL** (détail en section 6).
- La barrière permanente de `main` ne bloque que les CRITICAL. Pour démontrer le blocage,
  son seuil a été abaissé temporairement à `HIGH,CRITICAL` sur la branche jetable : le job
  `security` est passé au **rouge**.
- Correction : `Werkzeug>=3.1.3`. Le job est repassé au **vert**.

Limite : aucune faille CRITICAL réelle n'a été observée. Le mécanisme de blocage est démontré
avec le seuil HIGH, et non avec une faille critique.

![Run rouge](../../docs/img/tp10-security-rouge.png)
![Run corrigé](../../docs/img/tp10-security-corrige.png)

## 5. Gestion des faux positifs (exercice 2)
Le scan de l'image `capstone-api:ci` n'a détecté aucune vulnérabilité HIGH ou CRITICAL avec
`ignore-unfixed` activé : aucun faux positif n'a été identifié et aucune exception réelle
n'a été ajoutée.

Le fichier `.trivyignore` est prévu pour les exceptions futures. Chaque exception doit préciser :
- la vulnérabilité concernée (CVE) ;
- la raison de l'exclusion ;
- l'auteur de la décision ;
- la date de création ;
- la date de réexamen.

Une vulnérabilité ne doit pas être ignorée uniquement pour obtenir un pipeline vert.

## 6. Triage des alertes avec une IA (exercice 5)

### Mon analyse
Le scan de `Werkzeug 0.14.1` a détecté quatre vulnérabilités de sévérité HIGH.

| Alerte | Sévérité | Paquet | Version corrigée | Ma décision | Justification | Échéance |
|---|---|---|---|---|---|---|
| CVE-2019-14322 | HIGH | Werkzeug 0.14.1 | 0.15.5 | Corriger | Traversée de chemin pouvant compromettre l'accès aux fichiers. Une version corrigée existe. | Avant toute mise en production |
| CVE-2019-14806 | HIGH | Werkzeug 0.14.1 | 0.15.3 | Corriger | Le PIN du débogueur présente une faiblesse. L'exploitation dépend de l'usage du débogueur, mais une version corrigée existe. | Avant toute mise en production |
| CVE-2023-25577 | HIGH | Werkzeug 0.14.1 | 2.2.3 | Corriger | Consommation excessive de ressources avec des formulaires contenant de nombreux champs : risque pour la disponibilité. | Avant toute mise en production |
| CVE-2024-34069 | HIGH | Werkzeug 0.14.1 | 3.0.3 | Corriger | Exécution de code possible dans certaines conditions liées au débogueur. Une mise à jour réduit le risque. | Avant toute mise en production |

J'ai décidé de corriger les quatre : même si certaines demandent des conditions particulières,
elles menacent la sécurité ou la disponibilité, et une version corrigée existe.

### Analyse assistée par une IA
L'IA a analysé les quatre vulnérabilités et recommande de toutes les corriger en mettant à jour
la dépendance.

### Comparaison
Points correctement identifiés par l'IA :
- les quatre vulnérabilités sont de sévérité HIGH ;
- des versions corrigées existent ;
- la mise à jour de Werkzeug est la bonne réponse.

Limites de l'IA :
- elle ne peut pas savoir si les fonctions vulnérables sont réellement utilisées par l'application ;
- elle ne peut pas déterminer si le débogueur est activé ;
- elle ne peut pas garantir qu'une vulnérabilité est exploitable dans notre environnement.

Décision finale : corriger les quatre. `Werkzeug 0.14.1` a été remplacé par `Werkzeug>=3.1.3`
sur la branche de démonstration, et le pipeline est redevenu vert. Cette branche n'a pas été fusionnée.

## 7. Argo CD
Installation (l'option `--server-side` est nécessaire car certaines CRD, comme ApplicationSet,
dépassent la taille d'annotation acceptée par un `kubectl apply` classique) :

```powershell
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl -n argocd port-forward svc/argocd-server 8081:443
```

Accès : https://localhost:8081 (certificat auto-signé). Le mot de passe initial a été changé
et le secret initial supprimé.

Application `argocd/application.yaml` :
- dépôt public (aucun identifiant nécessaire), branche `main`, chemin `k8s` ;
- namespace de destination `default` (les ressources y existaient déjà et sont adoptées) ;
- `rbac-agent.yaml` exclu : il dépend du namespace `capstone`, détruit au TP7 ;
- synchronisation automatique avec `prune` et `selfHeal`.

État final : **Synced** et **Healthy**.

![Application Argo CD Synced](../../docs/img/tp10-argocd-synced.png)

## 8. Dérive et auto-réparation
Après une modification manuelle du Deployment à cinq réplicas
(`kubectl scale deploy/capstone-api --replicas=5`), Argo CD a restauré la configuration
Git à deux réplicas. La durée exacte de la correction n'a pas été mesurée.

![Dérive corrigée](../../docs/img/tp10-argocd-derive.png)

## 9. GitOps : modification par PR et rollback (exercices 3 et 4)

**Modification par PR.** La PR #22 passe le Deployment à 3 réplicas. Le `minReplicas` du HPA
est modifié en même temps : sans cela, le HPA aurait voulu revenir à 2 et Argo CD aurait
remonté à 3, les deux outils se battant. Après la fusion (commit `5b7c1ee`), le cluster est passé
à 3/3 sans aucun `kubectl scale`.

![3 réplicas](../../docs/img/tp10-gitops-3-replicas.png)

**Rollback.** Le changement a été annulé avec `git revert 5b7c1ee`, fusionné sur `main` via une PR.
Argo CD a synchronisé le cluster : Deployment à **2/2**, Application **Synced** et **Healthy**.
Le retour arrière est lui-même un commit : il reste dans l'historique.

![Rollback](../../docs/img/tp10-gitops-revert.png)

## Limites et sécurité
- Le HPA et Argo CD gèrent tous deux le nombre de réplicas : `replicas` et `minReplicas` doivent
  rester cohérents dans Git (ou `/spec/replicas` doit être ignoré par Argo CD en production).
- Argo CD est installé depuis la branche `stable` ; en production, une version précise serait épinglée.
- Le Secret versionné dans `k8s/config.yaml` ne contient qu'un placeholder.
- La barrière Trivy permanente ne bloque que les CRITICAL ; la faire porter sur les HIGH
  demanderait de gérer les failles sans correctif disponible.
- Aucun mot de passe, jeton ni identifiant n'est commité.

## Bilan

| Élément | État |
|---|---|
| Workflow `security.yml` (gitleaks, Trivy, SBOM) | Fait |
| Actions tierces épinglées par hash | Fait |
| SBOM publié en artefact | Fait (2 840 composants) |
| Blocage démontré (seuil HIGH, branche jetable) | Fait, sans faille CRITICAL réelle |
| Triage des alertes et comparaison à l'IA | Fait |
| Argo CD installé, Application Synced et Healthy | Fait |
| Auto-réparation après dérive | Fait