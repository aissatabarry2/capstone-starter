# TP7 – Terraform sur le cluster local

## Prérequis
Cluster kind-devops, Terraform (version : X.Y.Z), kubectl.

## Structure de infra/
main.tf, variables.tf, outputs.tf, modules/namespace/, .terraform.lock.hcl

## Cycle init / plan / apply
cd infra
terraform init
terraform fmt -check -recursive && terraform validate
terraform plan -out=tfplan
→ Plan: 2 to add, 0 to change, 0 to destroy.   (voir plan-output.txt)
terraform apply tfplan
kubectl get ns capstone
kubectl -n capstone get configmap
(capture : docs/img/tp7-apply.png)

## Test de drift
(le compte rendu de 5 lignes de l'étape 6, avec la sortie du plan)

## Module namespace
Appel dans main.tf, bloc moved, plan : 0 to add, 0 to change, 0 to destroy.

## Backend distant (lecture)
(3 à 4 lignes : stockage, lock, chiffrement)

## Destruction
terraform destroy → Resources: 2 destroyed.
kubectl get ns capstone → NotFound

## Sécurité
tfstate, .terraform/, tfplan, *.tfvars dans .gitignore et jamais commités.
.terraform.lock.hcl commité.

## Exercice IA
- Prompt : …  - Proposition : …  - Corrections : …  - Validation : fmt + validate + plan