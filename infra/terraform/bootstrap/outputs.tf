output "workers_ai_token_id" {
  value = cloudflare_account_token.workers_ai.id
}

output "workers_ai_token" {
  value     = cloudflare_account_token.workers_ai.value
  sensitive = true
}

output "r2_endpoint" {
  value = "https://${var.cloudflare_account_id}.r2.cloudflarestorage.com"
}

output "r2_credentials" {
  value = {
    access_key_id     = cloudflare_account_token.media_r2.id
    secret_access_key = cloudflare_account_token.media_r2.value == null ? null : sha256(cloudflare_account_token.media_r2.value)
  }
  sensitive = true
}

output "workflows_run_token" {
  value     = cloudflare_account_token.workflows_run.value
  sensitive = true
}

output "workflows_deploy_token" {
  value     = cloudflare_account_token.workflows_deploy.value
  sensitive = true
}

output "access_deploy_token" {
  value     = cloudflare_account_token.access_deploy.value
  sensitive = true
}

output "app_deploy_token" {
  value     = cloudflare_account_token.app_deploy.value
  sensitive = true
}

output "hostname" {
  value = var.hostname
}

output "media_bucket" {
  value = cloudflare_r2_bucket.media.name
}
