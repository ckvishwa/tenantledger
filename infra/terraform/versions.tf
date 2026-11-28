# INTENTIONALLY VULNERABLE benchmark target (P01). Never applied: these files exist to be scanned.

terraform {
  required_version = ">= 1.9"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      project = "tenantledger"
      purpose = "benchmark-fixture-do-not-deploy"
    }
  }
}
