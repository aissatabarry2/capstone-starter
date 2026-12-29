
resource "aws_s3_bucket" "models" {
  bucket = var.bucket_name
}

resource "aws_s3_bucket_public_access_block" "models" {
  bucket                  = aws_s3_bucket.models.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_iam_policy" "read_models" {
  name        = "read-models"
  description = "Lecture seule des objets du bucket des modeles"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "ReadModelObjects"
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = "${aws_s3_bucket.models.arn}/${var.models_prefix}*"
      },
      {
        Sid      = "ListModelsPrefixOnly"
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = aws_s3_bucket.models.arn
        Condition = {
          StringLike = { "s3:prefix" = ["${var.models_prefix}*"] }
        }
      }
    ]
  })
}