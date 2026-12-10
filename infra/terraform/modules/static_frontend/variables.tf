variable "bucket_name" {
  description = "Globally unique S3 bucket name for the static frontend assets."
  type        = string
}

variable "environment" {
  description = "Environment identifier (e.g., dev, staging, prod)."
  type        = string
  default     = "prod"
}

variable "price_class" {
  description = "CloudFront distribution price class."
  type        = string
  default     = "PriceClass_100"
}

variable "default_root_object" {
  description = "Default root document served by CloudFront."
  type        = string
  default     = "index.html"
}
