output "namespace" {
  description = "Namespace créé"
  value       = module.namespace.name
}

output "configmap_name" {
  description = "ConfigMap créé"
  value       = kubernetes_config_map.app.metadata[0].name
}