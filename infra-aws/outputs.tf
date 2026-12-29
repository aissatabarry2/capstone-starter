output "bucket_name" {
  description = "Nom du bucket créé"
  value       = aws_s3_bucket.models.id
}

output "policy_arn" {
  description = "ARN de la politique de lecture seule"
  value       = aws_iam_policy.read_models.arn
}