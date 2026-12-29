terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

# Les clés viennent des variables d'environnement AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY
# (valeurs factices "test" pour LocalStack). Aucune clé dans le code.
provider "aws" {
  region = var.region

  s3_use_path_style           = true
  skip_credentials_validation = true
  skip_metadata_api_check     = true
  skip_requesting_account_id  = true

  endpoints {
    s3  = var.endpoint
    iam = var.endpoint
    sts = var.endpoint
  }

  default_tags {
    tags = var.tags
  }
}