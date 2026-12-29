variable "region" {
  description = "Région AWS (factice pour LocalStack)"
  type        = string
  default     = "us-east-1"
}

variable "endpoint" {
  description = "URL de l'émulateur LocalStack"
  type        = string
  default     = "http://localhost:4566"
}

variable "bucket_name" {
  description = "Nom du bucket des modèles"
  type        = string
  default     = "capstone-models"
}

variable "tags" {
  description = "Tags obligatoires appliqués à toutes les ressources"
  type        = map(string)
  default = {
    Project     = "capstone-devops"
    Environment = "dev"
    Owner       = "student"
    ManagedBy   = "terraform"
  }

  validation {
    condition     = alltrue([for k in ["Project", "Environment", "Owner"] : contains(keys(var.tags), k)])
    error_message = "Les tags Project, Environment et Owner sont obligatoires."
  }
}

variable "models_prefix" {
  description = "Préfixe autorisé en lecture"
  type        = string
  default     = "models/"
}
