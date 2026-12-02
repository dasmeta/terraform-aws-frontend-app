mock_provider "aws" {
  override_during = plan

  mock_data "aws_s3_bucket" {
    defaults = {
      id                          = "app.example.com"
      arn                         = "arn:aws:s3:::app.example.com"
      bucket_regional_domain_name = "app.example.com.s3.eu-central-1.amazonaws.com"
    }
  }
}

mock_provider "aws" {
  alias           = "virginia"
  override_during = plan
}

variables {
  domain               = "app.example.com"
  zone                 = "example.com"
  certificate_validate = false
}

run "default_errors" {
  command = plan

  assert {
    condition     = output.s3_config.block_public_acls && output.s3_config.block_public_policy && output.s3_config.ignore_public_acls && output.s3_config.restrict_public_buckets
    error_message = "The default deployment must retain all four private bucket protections."
  }
}

run "spa_errors" {
  command = plan

  variables {
    cdn_configs = {
      custom_error_response = [
        { error_code = 403, response_code = 200, response_page_path = "/index.html", error_caching_min_ttl = 0 },
        { error_code = 404, response_code = 200, response_page_path = "/index.html", error_caching_min_ttl = 0 }
      ]
    }
  }

  assert {
    condition     = output.s3_config.block_public_acls && output.s3_config.block_public_policy && output.s3_config.ignore_public_acls && output.s3_config.restrict_public_buckets
    error_message = "SPA fallback must retain all four private bucket protections."
  }
}
