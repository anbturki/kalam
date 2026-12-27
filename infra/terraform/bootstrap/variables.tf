variable "cloudflare_account_id" {
  description = "Cloudflare account that holds the Workers AI usage and credit."
  type        = string
}

variable "cloudflare_root_token" {
  description = "A token that may create other tokens; only this root uses it."
  type        = string
  sensitive   = true
  ephemeral   = true
}

variable "zone" {
  description = "Domain in this account that holds the host name, for example example.com."
  type        = string
}

variable "hostname" {
  description = "The one host name of your deployment, for example kalam.example.com: the app at /, the MCP server at /mcp."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9.-]+$", var.hostname)) && endswith(var.hostname, var.zone)
    error_message = "Use only the host name, without https://, inside the zone."
  }
}

variable "name" {
  description = "Prefix of the tokens this root creates."
  type        = string
  default     = "kalam"
}

variable "media_bucket" {
  description = "R2 bucket that holds audio while a Workflow transcribes it."
  type        = string
  default     = "kalam-media"
}

variable "media_bucket_location" {
  description = "Where the bucket is: apac, eeur, enam, weur, wnam or oc."
  type        = string
  default     = "eeur"

  validation {
    condition     = contains(["apac", "eeur", "enam", "weur", "wnam", "oc"], var.media_bucket_location)
    error_message = "Use apac, eeur, enam, weur, wnam or oc."
  }
}
