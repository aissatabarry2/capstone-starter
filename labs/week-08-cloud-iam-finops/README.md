# TP8 – Cloud local : S3, IAM et FinOps

## Objectif

Ce TP consiste à découvrir les services cloud AWS à travers
un environnement local utilisant LocalStack et Terraform.

Les objectifs principaux sont :

- Simuler des services AWS sans déployer de ressources dans le cloud réel.
- Créer et gérer un bucket Amazon S3.
- Définir une politique IAM respectant le principe du moindre privilège.
- Sécuriser le stockage contre les accès publics.
- Automatiser l'infrastructure avec Terraform.
- Vérifier les ressources avec AWS CLI.
- Comparer deux architectures cloud et leurs coûts.
- Comparer les services AWS, Google Cloud et Microsoft Azure.
- Utiliser l'intelligence artificielle de manière critique.

---

## 1. Prérequis et environnement

### 1.1 Outils utilisés

| Outil | Utilisation |
|---|---|
| Windows PowerShell | Exécution des commandes |
| Docker Desktop | Exécution de LocalStack |
| LocalStack | Émulation locale des services AWS |
| Terraform | Infrastructure as Code |
| AWS CLI | Vérification des ressources |
| Visual Studio Code | Développement et documentation |
| Git et GitHub | Versionnement du projet |

Versions : `docker --version`, `terraform version`, `aws --version`.

### 1.2 Émulateur choisi

L'émulateur utilisé est LocalStack, image Docker `localstack/localstack`,
avec authentification par Auth Token.

La version téléchargée nécessitait une authentification. Sans token,
le conteneur s'arrêtait avec le code 55. Après configuration du token,
le conteneur a démarré correctement.

---

## 2. Démarrage de LocalStack

### 2.1 Authentification

Le token LocalStack est transmis à Docker par une variable d'environnement
PowerShell (`$env:LOCALSTACK_AUTH_TOKEN`). Aucun token réel n'est enregistré
dans le dépôt Git.

### 2.2 Démarrage du conteneur

```powershell
docker run -d --name localstack -p 4566:4566 -e LOCALSTACK_AUTH_TOKEN=$env:LOCALSTACK_AUTH_TOKEN localstack/localstack
docker ps --filter name=localstack
```

Résultat observé :

```text
CONTAINER ID   IMAGE                   STATUS
47e5a09d7100   localstack/localstack   Up 30 seconds (healthy)
```

### 2.3 Vérification de l'API

```powershell
Invoke-RestMethod http://localhost:4566/_localstack/health
```

Cette commande interroge l'endpoint de santé de LocalStack (port 4566).

---

## 3. Configuration de l'AWS CLI

Des identifiants fictifs sont utilisés. Ils ne correspondent à aucun compte AWS réel.

```powershell
$env:AWS_ACCESS_KEY_ID = "test"
$env:AWS_SECRET_ACCESS_KEY = "test"
$env:AWS_DEFAULT_REGION = "us-east-1"
$env:AWS_PAGER = ""
aws --endpoint-url=http://localhost:4566 s3 ls
```

Une réponse vide est normale tant qu'aucun bucket n'existe.

---

## 4. Infrastructure Terraform

### 4.1 Organisation du projet

Dossier `infra-aws/` :

- `provider.tf` : fournisseur AWS pointant vers LocalStack, `default_tags`.
- `main.tf` : bucket S3, blocage d'accès public, politique IAM.
- `variables.tf` : paramètres (région, endpoint, bucket, tags, préfixe).
- `outputs.tf` : nom du bucket et ARN de la politique.
- `.terraform.lock.hcl` : version du provider figée.

### 4.2 Initialisation et validation

```powershell
terraform init
terraform fmt -recursive
terraform validate
terraform plan -out=tfplan
```

Résultat de la validation : `Success! The configuration is valid.`

### 4.3 Plan initial

Le plan prévoyait la création de trois ressources :

1. `aws_s3_bucket.models`
2. `aws_s3_bucket_public_access_block.models`
3. `aws_iam_policy.read_models`

Plan sauvegardé dans `plan-output.txt` :

```powershell
terraform show -no-color tfplan | Out-File -Encoding utf8 ..\labs\week-08-cloud-iam-finops\plan-output.txt
```

### 4.4 Application du plan

```powershell
terraform apply tfplan
```

```text
Apply complete! Resources: 3 added, 0 changed, 0 destroyed.
```

### 4.5 Outputs

```text
bucket_name = "capstone-models"
policy_arn = "arn:aws:iam::000000000000:policy/read-models"
```

---

## 5. Exercice 1 – Vérification du bucket S3

### 5.1 Liste des buckets

```powershell
aws --endpoint-url=http://localhost:4566 s3 ls
```

```text
2026-12-24 14:52:30 capstone-models
```

### 5.2 Tags du bucket

```powershell
aws --endpoint-url=http://localhost:4566 s3api get-bucket-tagging --bucket capstone-models
```

| Tag | Valeur |
|---|---|
| Project | capstone-devops |
| Environment | dev |
| Owner | student |
| ManagedBy | terraform |

### 5.3 Test d'écriture dans S3

```powershell
"modele de test" | Set-Content $env:TEMP\model.txt
aws --endpoint-url=http://localhost:4566 s3 cp $env:TEMP\model.txt s3://capstone-models/models/model.txt
aws --endpoint-url=http://localhost:4566 s3 ls s3://capstone-models/ --recursive
```

```text
upload: model.txt to s3://capstone-models/models/model.txt
2026-12-24 14:54:09         16 models/model.txt
```

Le fichier de 16 octets est présent dans le bucket.

---

## 6. Politique IAM initiale

La politique `read-models` définit les permissions de lecture des modèles stockés dans S3.

```powershell
aws --endpoint-url=http://localhost:4566 iam list-policies --scope Local
```

```text
PolicyName: read-models
Arn: arn:aws:iam::000000000000:policy/read-models
DefaultVersionId: v1
```

```powershell
$arn = terraform output -raw policy_arn
aws --endpoint-url=http://localhost:4566 iam get-policy-version --policy-arn $arn --version-id v1
```

Politique initiale (version v1) :

```json
{
  "Statement": [
    {
      "Action": ["s3:GetObject"],
      "Effect": "Allow",
      "Resource": "arn:aws:s3:::capstone-models/*",
      "Sid": "ReadModelObjects"
    }
  ]
}
```

Elle autorise la lecture des objets du bucket `capstone-models` et ne contient
aucune autorisation d'écriture ou de suppression.

---

## 7. Exercice 2 – Restriction au préfixe models/

### 7.1 Objectif

Limiter la lecture au préfixe `models/` au lieu de tout le bucket.

### 7.2 Variable Terraform

```hcl
variable "models_prefix" {
  description = "Préfixe autorisé en lecture"
  type        = string
  default     = "models/"
}
```

### 7.3 Permissions visées

| Permission | Action | Ressource | Condition |
|---|---|---|---|
| ReadModelObjects | `s3:GetObject` | `arn:aws:s3:::capstone-models/models/*` | aucune |
| ListModelsPrefixOnly | `s3:ListBucket` | `arn:aws:s3:::capstone-models` | `s3:prefix` = `models/*` |

### 7.4 Analyse du plan Terraform

Lors du premier essai, Terraform proposait :

```text
Plan: 1 to add, 0 to change, 1 to destroy.
# forces replacement
```

La cause était la modification de la description de la politique IAM, qui force
le remplacement de la ressource. La description d'origine a été conservée :

```hcl
description = "Lecture seule des objets du bucket des modeles"
```

Le plan ne contenait alors plus qu'une modification sur place, qui a été appliquée.

  ### 7.5 Résultats de la restriction IAM

Lors de la première exécution du TP, la politique IAM
read-models a été créée en version v1.

La modification des permissions a ensuite produit une
nouvelle version v2, devenue la version active.

Les vérifications ont confirmé les permissions suivantes :

- s3:GetObject sur arn:aws:s3:::capstone-models/models/*
- s3:ListBucket sur arn:aws:s3:::capstone-models
- Condition s3:prefix limitée à models/*

La politique a été modifiée sans recréation lors de
cette première exécution.

Après la suppression accidentelle du conteneur LocalStack,
un nouvel environnement a été démarré.

Terraform a recréé les trois ressources.

La politique IAM a alors été créée directement avec
les permissions restreintes, en version v1.

Cette seconde exécution a confirmé :

- La création correcte des trois ressources.
- La présence des quatre tags.
- Les restrictions IAM sur models/*.
- Un plan Terraform final sans modification.

Résultat :

No changes. Your infrastructure matches the configuration.

### 7.6 Vérification finale (version v2)

```powershell
aws --endpoint-url=http://localhost:4566 iam get-policy-version --policy-arn $arn --version-id v2
```

Contenu observé :

```json
{
  "Statement": [
    {
      "Action": ["s3:GetObject"],
      "Effect": "Allow",
      "Resource": "arn:aws:s3:::capstone-models/models/*",
      "Sid": "ReadModelObjects"
    },
    {
      "Action": ["s3:ListBucket"],
      "Condition": { "StringLike": { "s3:prefix": ["models/*"] } },
      "Effect": "Allow",
      "Resource": "arn:aws:s3:::capstone-models",
      "Sid": "ListModelsPrefixOnly"
    }
  ],
  "Version": "2012-10-17"
}
```

Vérifié : `s3:GetObject` limité à `models/*`, `s3:ListBucket` limité par la
condition `s3:prefix`, aucune action ni ressource globale, aucune permission
d'écriture ou de suppression.

Limite : `AttachmentCount` vaut 0 (la politique n'est attachée à aucun utilisateur
ou rôle) et LocalStack n'applique pas IAM par défaut. Le contenu de la politique
est donc vérifié par lecture ; son effet de blocage réel n'est pas testé.

Preuves : `iam-policy-v2.json` et la capture `docs/img/tp8-iam-policy-v2.png`.

---

## 8. Exercice 3 – Tags obligatoires

Les tags permettent d'identifier les ressources, de suivre leur propriétaire
et de préparer l'analyse des coûts.

| Tag | Valeur |
|---|---|
| Project | capstone-devops |
| Environment | dev |
| Owner | student |
| ManagedBy | terraform |

- `default_tags` est configuré dans `provider.tf` et applique les tags
  automatiquement aux ressources.
- Un bloc `validation` sur la variable `tags` impose la présence de Project,
  Environment et Owner.
- Les quatre tags ont été observés sur le bucket S3 (`get-bucket-tagging`)
  et sur la politique IAM (`get-policy`).

---

## 9. Checklist IAM – Principe du moindre privilège

1. ✅ Une politique dédiée à un besoin précis : `read-models` concerne uniquement la lecture des modèles stockés dans S3.
2. ✅ Aucune permission globale : les actions sont explicites, sans action `*` ni ressource `*`.
3. ✅ Lecture seule : `s3:GetObject`, sans `s3:PutObject` ni `s3:DeleteObject`.
4. ✅ Restriction au préfixe `models/` : `GetObject` limité à `capstone-models/models/*` (version v2).
5. ✅ `s3:ListBucket` limité par la condition `s3:prefix` = `models/*` (version v2).
6. ⚠️ Identifiants temporaires : le TP utilise des identifiants fictifs LocalStack. Les rôles IAM avec identifiants temporaires sur AWS réel n'ont pas été testés.
7. ✅ Protection des identifiants : les valeurs AWS `test` sont fictives, le véritable Auth Token LocalStack n'est pas enregistré dans Git.
8. ✅ Accès public bloqué : `aws_s3_bucket_public_access_block` active les quatre paramètres de protection.
9. ✅ Ressources identifiées par tags : Project, Environment, Owner et ManagedBy observés sur le bucket et la politique.
10. ✅ Relecture des plans Terraform : les plans sont lus avant application ; un remplacement involontaire de la politique a été détecté et évité lors de l'exercice 2.

---

## 10. Exercice 4 – Estimation de coût et FinOps

### 10.1 Objectif

Comparer le coût de deux architectures capables d'héberger l'application FastAPI,
avec AWS Pricing Calculator (https://calculator.aws).

### 10.2 Architecture A – Services managés

- Amazon ECS Fargate pour exécuter deux tâches API.
- Amazon RDS PostgreSQL pour la base de données.
- Application Load Balancer pour répartir le trafic.
- Amazon S3 pour stocker les modèles.
- Amazon CloudWatch pour la supervision.

Avantages : moins d'administration, composants séparés, haute disponibilité possible.
Inconvénients : plusieurs services facturés séparément, coût plus élevé, configuration plus complexe.

### 10.3 Architecture B – Machine virtuelle

- Une instance Amazon EC2 avec Docker Compose pour l'API.
- PostgreSQL dans un conteneur.
- Amazon S3 pour les modèles.
- CloudWatch pour une supervision minimale.

Avantages : architecture simple, coût inférieur, contrôle direct de la machine.
Inconvénients : point unique de défaillance, sauvegardes et mises à jour système à notre charge.

### 10.4 Hypothèses de dimensionnement

**Région :** Europe (Paris), eu-west-3
**Source :** https://calculator.aws/
**Modèle de tarification :** On-Demand, sans réservation
**Durée de fonctionnement :** 730 heures par mois
**Date de l'estimation :** 20/12/2026

![Estimation architecture A](../../docs/img/tp8-cout-archi-a.pdf)

![Estimation architecture B](../../docs/img/tp8-cout-archi-b.pdf)

#### Architecture A : services managés

| Paramètre | Hypothèse |
|---|---|
| Hébergement | AWS ECS Fargate |
| Nombre de tâches | 2 |
| CPU par tâche | 0,25 vCPU |
| Mémoire par tâche | 0,5 Go |
| Durée | 24 heures par jour |
| Base de données | Amazon RDS PostgreSQL |
| Instance RDS | db.t3.micro, Single-AZ |
| Stockage RDS | 20 Go SSD gp2 |
| Load Balancer | 1 Application Load Balancer |
| Trafic ALB | 0,1 Go/heure |
| Stockage S3 | 10 Go Standard |
| Requêtes S3 | 1 000 PUT/mois, 10 000 GET/mois |
| CloudWatch | 5 métriques, 1 Go de logs/mois, 1 tableau de bord, 2 alarmes |

#### Architecture B : machine virtuelle

| Paramètre | Hypothèse |
|---|---|
| Hébergement | Amazon EC2, 1 instance t3.small (2 vCPU, 2 GiB), Linux |
| Utilisation | 100 % |
| Application | FastAPI avec Docker Compose |
| Base de données | PostgreSQL dans Docker |
| Stockage EBS | 20 Go SSD gp3 |
| Stockage S3 | 10 Go Standard |
| Requêtes S3 | 1 000 PUT/mois, 10 000 GET/mois |
| CloudWatch | 2 métriques, 0,5 Go de logs/mois, 1 tableau de bord, 1 alarme |
| Réseau | 1 adresse IPv4 publique, 10 Go/mois de trafic sortant |

### 10.5 Comparaison financière

| Poste | Architecture A (USD/mois) | Architecture B (USD/mois) |
|---|---:|---:|
| Calcul (Fargate / EC2) | 21,61 | 17,23 |
| Base de données / stockage EBS | 17,99 | 1,86 |
| Load Balancer | 19,93 | 0,00 |
| Adresse IPv4 publique | Non chiffrée séparément | 3,65 |
| Trafic réseau sortant | Non chiffré séparément | 0,90 |
| Amazon S3 | 0,25 | 0,25 |
| Amazon CloudWatch | 2,30 | 1,00 |
| **Total mensuel estimé** | **62,08** | **24,89** |

- Coût annuel : A = 744,96 USD, B = 298,68 USD.
- Différence mensuelle : 37,19 USD, soit environ 60 % d'économie avec l'architecture B.

#### Limites de la comparaison

- Les deux estimations ne sont pas strictement identiques : la supervision CloudWatch
  est plus riche en A (5 métriques, 1 Go de logs, 2 alarmes) qu'en B (2 métriques,
  0,5 Go, 1 alarme), soit environ 1,30 USD d'écart.
- L'architecture A ne chiffre pas séparément le trafic sortant ni un éventuel accès
  réseau pour les tâches Fargate : son coût réel est probablement un peu plus élevé
  que 62,08 USD, donc l'écart avec B est sans doute sous-estimé.
- Il s'agit d'une estimation à la demande, hors taxes et hors consommation réelle,
  et non d'une facture.

### 10.6 Analyse et choix

**Architecture A** : séparation application / base de données, répartition de
charge, PostgreSQL administré par RDS, meilleures possibilités de disponibilité.
Son principal inconvénient est son coût (62,08 USD/mois).

**Architecture B** : une seule instance EC2 héberge FastAPI et PostgreSQL.
Elle est moins chère (24,89 USD/mois) et simple à comprendre, mais elle
représente un point unique de défaillance et demande de gérer soi-même
les sauvegardes et les mises à jour de sécurité.

**Choix retenu** : pour le projet capstone dans un contexte pédagogique,
je retiens l'architecture B. Pour une application de production nécessitant
disponibilité et maintenance facilitée, l'architecture A serait à étudier.
Le choix final dépend du budget, de la charge, des besoins de disponibilité
et des compétences d'administration.

### 10.7 Optimisations FinOps

1. Arrêter les ressources inutilisées (par exemple l'environnement de test hors horaires de travail).
2. Dimensionner correctement les ressources (right-sizing).
3. Utiliser des tags pour suivre les coûts.
4. Définir des budgets et des alertes.
5. Surveiller les consommations CPU et mémoire.
6. Évaluer les Savings Plans pour les usages stables.
7. Réexaminer régulièrement les dépenses.

Dans l'estimation A, l'Application Load Balancer (19,93 USD) coûte presque
autant que la base RDS (17,99 USD) : mutualiser un load balancer entre
plusieurs services est un levier concret.

Les conditions du Free Tier AWS doivent être vérifiées sur le site officiel
avant d'être prises en compte dans une estimation.

---

## 11. Exercice 5 – Comparaison AWS, GCP et Azure

### 11.1 Tableau d'équivalences

| Besoin | AWS | Google Cloud | Microsoft Azure |
|---|---|---|---|
| Stockage objet | Amazon S3 | Cloud Storage | Azure Blob Storage |
| Gestion des accès | AWS IAM | Cloud IAM | Azure RBAC et Microsoft Entra ID |
| Machines virtuelles | Amazon EC2 | Compute Engine | Azure Virtual Machines |
| Kubernetes managé | Amazon EKS | Google Kubernetes Engine | Azure Kubernetes Service |
| Base relationnelle | Amazon RDS | Cloud SQL | Azure Database for PostgreSQL |
| Supervision | Amazon CloudWatch | Cloud Monitoring | Azure Monitor |
| Registre d'images | Amazon ECR | Artifact Registry | Azure Container Registry |

### 11.2 Analyse

Les trois fournisseurs proposent des services répondant à des besoins similaires,
mais leurs fonctionnalités, modèles de facturation et mécanismes d'administration
ne sont pas identiques. Les équivalences ne signifient pas que les services
sont interchangeables.

### 11.3 Sources officielles

- AWS : https://aws.amazon.com/products/
- Google Cloud : https://cloud.google.com/products
- Microsoft Azure : https://azure.microsoft.com/products/

La comparaison des prix doit tenir compte de la région, des ressources allouées,
du stockage, du trafic réseau, des options de disponibilité et du Free Tier.

---

## 12. Exercice IA – Analyse critique

### 12.1 Principe

**L'IA propose, l'humain valide.** Une réponse plausible ne constitue pas
une preuve suffisante.

### 12.2 Prompt utilisé

> Compare les services AWS, Google Cloud et Microsoft Azure pour les besoins
> suivants : stockage objet, gestion IAM, machines virtuelles, Kubernetes managé,
> bases relationnelles, supervision et registre d'images. Présente les résultats
> dans un tableau et précise les limites de chaque équivalence.
> Ne fournis aucun prix sans source officielle.

### 12.3 Point de vigilance principal

- AWS IAM gère les permissions AWS.
- Google Cloud IAM gère les accès aux ressources Google Cloud.
- Microsoft Entra ID gère notamment les identités, tandis qu'Azure RBAC gère
  les autorisations sur les ressources Azure.

Il est donc plus précis d'associer Entra ID et Azure RBAC que de présenter
Entra ID seul comme l'équivalent complet d'AWS IAM.

### 12.4 Ce que l'IA a proposé et ce que j'ai vérifié

| Point de la réponse de l'IA | Source officielle consultée (date) | Résultat |
|---|---|---|
| Entra ID présenté comme équivalent d'IAM | Documentation Azure, « What is Azure RBAC? » et « Microsoft Entra roles and Azure roles », learn.microsoft.com (28/12/2026) | À nuancer : Entra ID gère les identités, Azure RBAC les autorisations sur les ressources |
| Azure Container Registry proposé comme registre gratuit | Page « Azure free account », azure.microsoft.com/pricing/purchase-options/azure-account (28/12/2026) | Exact, mais gratuit 12 mois seulement (registre Standard, 100 Go), facturé ensuite |
| Free Tier présenté comme gratuit sans limite | Même page « Azure free account » (28/12/2026) | Faux : 200 $ de crédit pendant 30 jours, services gratuits 12 mois ou toujours gratuits selon le service, passage obligatoire au paiement à l'usage ensuite |

Aucun prix n'est repris sans vérification sur le site officiel.

### 12.5 Conclusion

L'IA aide à organiser et comparer les informations techniques, mais ses réponses
doivent être confrontées aux sources officielles.

---

## 13. Nettoyage des ressources

### 13.1 Objectif

À la fin du TP8, les ressources créées dans LocalStack
ont été supprimées afin de nettoyer l'environnement.

Avant la destruction, les preuves Terraform et IAM
ont été sauvegardées.

### 13.2 Création du plan de destruction

Commande exécutée :

```powershell
terraform plan -destroy -out=tfplan
```

Résultat observé :

```text
Plan: 0 to add, 0 to change, 3 to destroy.
```

Les ressources concernées étaient :

1. aws_s3_bucket.models
2. aws_s3_bucket_public_access_block.models
3. aws_iam_policy.read_models

Le plan a été sauvegardé avec :

```powershell
terraform show -no-color tfplan | Out-File -Encoding utf8 ..\labs\week-08-cloud-iam-finops\destroy-plan.txt
```

### 13.3 Destruction Terraform

Commande exécutée :

```powershell
terraform apply tfplan
```

Résultat obtenu :

```text
Apply complete! Resources: 0 added, 0 changed, 3 destroyed.
```

Les trois ressources Terraform ont été supprimées.

### 13.4 Vérification de l'état Terraform

Commande :

```powershell
terraform state list
```

Résultat :

Aucune ressource affichée.

Cela confirme que l'état Terraform ne contient plus
de ressources gérées.

### 13.5 Suppression de LocalStack

Depuis la racine du projet :

```powershell
docker rm -f localstack
```

Résultat :

```text
localstack
```

Vérification :

```powershell
docker ps -a --filter name=localstack
```

Résultat :

```text
CONTAINER ID   IMAGE   COMMAND   CREATED   STATUS   PORTS   NAMES
```

Aucun conteneur LocalStack n'apparaît.

### 13.6 Conclusion

Le nettoyage du TP8 a été effectué avec succès.

- Trois ressources Terraform détruites.
- État Terraform vide.
- Conteneur LocalStack supprimé.
- Plan de destruction sauvegardé.

Le résultat respecte les exigences de nettoyage du TP8.

---

## 14. Sécurité Git et gestion des secrets

Vérifications avant les commits :

```powershell
git status
git check-ignore -v infra-aws\terraform.tfstate infra-aws\tfplan
git ls-files infra-aws
git grep -n -i "AUTH_TOKEN" -- .
```

Fichiers qui ne doivent pas être versionnés : `terraform.tfstate*`, `tfplan`,
`.terraform/`, tout identifiant réel et l'Auth Token LocalStack.
`.terraform.lock.hcl` est versionné.

### Résultats des vérifications Git

La commande git check-ignore a confirmé que les fichiers
terraform.tfstate et tfplan sont ignorés par Git.

Les fichiers Terraform destinés au dépôt sont :

- provider.tf
- variables.tf
- main.tf
- outputs.tf
- .terraform.lock.hcl

La commande git add --dry-run infra-aws a confirmé que
seuls ces cinq fichiers étaient proposés à l'ajout.

Aucun fichier tfstate ni tfplan n'était proposé.

La recherche git grep sur AUTH_TOKEN n'a retourné
aucun résultat dans les fichiers déjà suivis.

Une vérification des nouveaux fichiers reste nécessaire
avant le commit définitif.

Le token LocalStack est utilisé comme variable
d'environnement et ne doit pas être enregistré dans Git.

---

## 15. Bilan du TP8

| Critère | État |
|---|---|
| LocalStack opérationnel | Validé |
| Terraform validate | Validé |
| Création de 3 ressources | Validé |
| Bucket S3 | Validé |
| Quatre tags (bucket et politique) | Validé |
| Politique IAM initiale (v1) | Validé |
| Upload S3 | Validé |
| Restriction au préfixe models/ (v2) | Validé |
| Plan final sans changement | Validé |
| Checklist IAM | Rédigée |
| Estimation financière | A : 62,08 USD/mois ; B : 24,89 USD/mois |
| Comparaison des clouds | Rédigée |
| Exercice IA | Rédigé, vérifications à jour dans la section 12.4 |
| Nettoyage | Validé : 3 ressources détruites et LocalStack supprimé |
| Pull Request | À confirmer après fusion sur GitHub |

---

## Annexe – Fichiers de preuve

| Fichier | Contenu |
|---|---|
| `plan-output.txt` | Plan initial (3 ressources à créer) |
| `plan-restrict-prefix.txt` | Plan Terraform de restriction de la politique IAM au préfixe `models/` || `plan-final-no-changes.txt` | Plan final : `No changes` |
| `iam-policy-v2.json` | Contenu de la politique IAM restreinte (v2) |
| `../../docs/img/tp8-iam-policy-v2.png` | Capture de la politique v2 |
| `../../docs/img/tp8-cout-archi-a.png` | Capture de l'estimation A |
| `../../docs/img/tp8-cout-archi-b.png` | Capture de l'estimation B |

---

## Conclusion générale

Ce TP a permis de mettre en pratique plusieurs concepts du Cloud et du DevOps.
Terraform avec LocalStack a permis de créer et vérifier des ressources AWS
simulées : le bucket S3 `capstone-models` a été créé, et un fichier de test
y a été envoyé.

La politique IAM `read-models` a servi à étudier le moindre privilège. Elle a
été restreinte au préfixe `models/` par une modification sur place (version v2),
après avoir détecté et évité un remplacement involontaire grâce à la lecture
du plan.

La comparaison des architectures a mis en évidence les compromis entre services
managés (A, 62,08 USD/mois) et machine virtuelle (B, 24,89 USD/mois), avec les
limites de l'estimation indiquées en section 10.5. L'exercice IA a montré
l'importance de vérifier les propositions sur des sources officielles.