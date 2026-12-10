# AWS Frontend Infrastructure (Terraform)

This directory provisions the AWS static frontend hosting stack using a reusable module (`./modules/static_frontend`):
- **S3 Bucket**: Stores the compiled Vite/React `dist/` assets with versioning and SSE-S3 (`AES256`) enabled, and blocks direct public S3 access.
- **CloudFront Distribution**: Terminates HTTPS at the edge, caches static bundles, and rewrites `403`/`404` responses to `/index.html` for SPA routing.
- **S3 Bucket Policy + OAC**: Grants read-only `s3:GetObject` access exclusively to the CloudFront Origin Access Control (`cloudfront.amazonaws.com`) via `AWS:SourceArn`.

## 1. Bootstrap the Remote Backend (One-Time Setup)

`backend.tf` uses an S3 bucket for state storage and a DynamoDB table for state locking. Create these once before your first `terraform init`:

```bash
# 1. Create the Terraform state S3 bucket
aws s3api create-bucket \
  --bucket telemetry-auditor-tfstate \
  --region ap-south-1 \
  --create-bucket-configuration LocationConstraint=ap-south-1

aws s3api put-bucket-versioning \
  --bucket telemetry-auditor-tfstate \
  --versioning-configuration Status=Enabled

aws s3api put-public-access-block \
  --bucket telemetry-auditor-tfstate \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

# 2. Create the DynamoDB state-lock table
aws dynamodb create-table \
  --table-name telemetry-auditor-tflock \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region ap-south-1
```

> **Note:** S3 bucket names are globally unique. If `telemetry-auditor-tfstate` is already taken, update `bucket` in `backend.tf` (or pass `-backend-config="bucket=<your-unique-state-bucket>"` to `terraform init`).

## 2. Usage (`init` / `plan` / `apply` / `destroy`)

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your globally unique frontend bucket_name

# Initialize providers and remote S3 backend
terraform init

# Format and validate syntax/module wiring
terraform fmt -check -recursive
terraform validate

# Preview infrastructure changes without applying
terraform plan -var-file="terraform.tfvars"

# Provision or update resources
terraform apply -var-file="terraform.tfvars"

# Tear down managed resources when no longer needed (empty the S3 bucket first)
terraform destroy -var-file="terraform.tfvars"
```
