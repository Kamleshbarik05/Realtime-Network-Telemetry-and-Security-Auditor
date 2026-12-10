terraform {
  backend "s3" {
    bucket         = "telemetry-auditor-tfstate"
    key            = "frontend/terraform.tfstate"
    region         = "ap-south-1"
    dynamodb_table = "telemetry-auditor-tflock"
    encrypt        = true
  }
}
