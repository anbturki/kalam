output "app_url" {
  value = "https://${local.hostname}"
}

output "mcp_url" {
  value = "https://${local.hostname}/mcp"
}

output "team_domain" {
  value = data.cloudflare_zero_trust_organization.team.auth_domain
}

output "audience" {
  value = cloudflare_zero_trust_access_application.app.aud
}

output "client_id" {
  value = cloudflare_zero_trust_access_service_token.client.client_id
}

output "client_secret" {
  value     = cloudflare_zero_trust_access_service_token.client.client_secret
  sensitive = true
}
