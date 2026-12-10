variable "aws_region" {
  description = "AWS region for the S3 frontend bucket (matches deploy_s3.ps1 default)."
  type        = string
  default     = "ap-south-1"
}

variable "bucket_name" {
  description = "Globally unique name for the S3 static frontend bucket."
  type        = string
  default     = "telemetry-auditor-frontend-static"
}

variable "environment" {
  description = "Deployment environment label (e.g., dev, staging, prod)."
  type        = string
  default     = "prod"
}

variable "cloudfront_price_class" {
  description = "CloudFront edge price class (PriceClass_100, PriceClass_200, or PriceClass_All)."
  type        = string
  default     = "PriceClass_100"
}
