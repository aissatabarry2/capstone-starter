terraform {
  required_version = ">= 1.5"

  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.30"
    }
  }
}

provider "kubernetes" {
  config_path    = var.kubeconfig_path
  config_context = var.kube_context
}

module "namespace" {
  source = "./modules/namespace"
  name   = var.namespace
}

# Dit à Terraform que la ressource a changé d'adresse : pas de destruction/recréation
moved {
  from = kubernetes_namespace.app
  to   = module.namespace.kubernetes_namespace.this
}

resource "kubernetes_config_map" "app" {
  metadata {
    name      = "api-config"
    namespace = module.namespace.name
  }

  data = {
    LOG_LEVEL = var.log_level
  }
}