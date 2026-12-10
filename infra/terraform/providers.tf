provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "realtime-network-telemetry-auditor"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}
