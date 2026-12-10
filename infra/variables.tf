variable "namespace" {
  description = "Nom du namespace Kubernetes à créer"
  type        = string
  default     = "capstone"
}

variable "kube_context" {
  description = "Contexte kubectl du cluster local"
  type        = string
  default     = "kind-devops"
}

variable "kubeconfig_path" {
  description = "Chemin du fichier kubeconfig"
  type        = string
  default     = "~/.kube/config"
}

variable "log_level" {
  description = "Valeur de LOG_LEVEL dans le ConfigMap"
  type        = string
  default     = "info"
}