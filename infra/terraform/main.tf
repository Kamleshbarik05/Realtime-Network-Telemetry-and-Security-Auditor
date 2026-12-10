module "static_frontend" {
  source = "./modules/static_frontend"

  bucket_name = var.bucket_name
  environment = var.environment
  price_class = var.cloudfront_price_class
}
