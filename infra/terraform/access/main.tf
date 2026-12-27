data "terraform_remote_state" "bootstrap" {
  backend = "local"
  config  = { path = var.bootstrap_state_path }
}

data "cloudflare_zero_trust_organization" "team" {
  account_id = var.cloudflare_account_id
}

locals {
  hostname = data.terraform_remote_state.bootstrap.outputs.hostname
}

resource "cloudflare_zero_trust_access_service_token" "client" {
  account_id = var.cloudflare_account_id
  name       = "${var.name}-mcp-client"
  duration   = var.service_token_duration
}

resource "cloudflare_zero_trust_access_policy" "client" {
  account_id = var.cloudflare_account_id
  name       = "${var.name} service token"
  decision   = "non_identity"
  include    = [{ service_token = { token_id = cloudflare_zero_trust_access_service_token.client.id } }]
}

resource "cloudflare_zero_trust_access_policy" "people" {
  account_id       = var.cloudflare_account_id
  name             = "${var.name} people"
  decision         = "allow"
  include          = [for email in var.allowed_emails : { email = { email = email } }]
  session_duration = var.session_duration
}

# One application covers the whole host, so no path can be left open and Access serves the OAuth metadata for /mcp
# from the root of the same host. Browsers get the login page; other clients get a 401 that points to that metadata.
resource "cloudflare_zero_trust_access_application" "app" {
  account_id       = var.cloudflare_account_id
  name             = var.name
  type             = "self_hosted"
  domain           = local.hostname
  session_duration = var.session_duration
  policies = [
    { id = cloudflare_zero_trust_access_policy.client.id, precedence = 1 },
    { id = cloudflare_zero_trust_access_policy.people.id, precedence = 2 },
  ]

  oauth_configuration = {
    enabled = true
    dynamic_client_registration = {
      enabled                = true
      allowed_uris           = var.oauth_redirect_uris
      allow_any_on_localhost = true
      allow_any_on_loopback  = true
    }
    grant = {
      access_token_lifetime = "15m"
      session_duration      = "336h"
    }
  }
}
