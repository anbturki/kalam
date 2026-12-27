variable "cloudflare_account_id" {
  description = "Cloudflare account that owns the Access apps."
  type        = string
}

variable "cloudflare_access_token" {
  description = "Scoped token (bootstrap output access_deploy_token): Access apps, policies and service tokens."
  type        = string
  sensitive   = true
  ephemeral   = true
}

variable "bootstrap_state_path" {
  description = "Local state of the infra/terraform/bootstrap root; supplies the host name."
  type        = string
  default     = "../bootstrap/terraform.tfstate"
}

variable "allowed_emails" {
  description = "People who may sign in to the app and authorize MCP clients such as claude.ai."
  type        = list(string)
}

variable "oauth_redirect_uris" {
  description = "Redirect URIs a dynamically registered MCP client may use (claude.ai today, claude.com announced)."
  type        = list(string)
  default = [
    "https://claude.ai/api/mcp/auth_callback",
    "https://claude.com/api/mcp/auth_callback",
  ]
}

variable "name" {
  description = "Name of the Access application, policies and service token."
  type        = string
  default     = "kalam"
}

variable "session_duration" {
  description = "How long a person stays signed in."
  type        = string
  default     = "24h"
}

variable "service_token_duration" {
  description = "How long the service token for MCP clients is valid."
  type        = string
  default     = "8760h"
}
