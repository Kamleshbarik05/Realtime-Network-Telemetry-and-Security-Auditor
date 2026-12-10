output "s3_bucket_id" {
  description = "Name of the S3 bucket hosting the React frontend."
  value       = module.static_frontend.bucket_id
}

output "s3_bucket_arn" {
  description = "ARN of the S3 bucket hosting the React frontend."
  value       = module.static_frontend.bucket_arn
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID (use for cache invalidations)."
  value       = module.static_frontend.cloudfront_distribution_id
}

output "cloudfront_domain_name" {
  description = "Public CloudFront domain name serving the frontend."
  value       = module.static_frontend.cloudfront_domain_name
}

output "frontend_url" {
  description = "HTTPS URL of the CloudFront-fronted static React application."
  value       = module.static_frontend.frontend_url
}
