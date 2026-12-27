variable "cloudflare_account_id" {
  description = "Cloudflare account that runs the Worker, the Workflows and Workers AI."
  type        = string
}

variable "cloudflare_deploy_token" {
  description = "Scoped deploy token (bootstrap output workflows_deploy_token): Workers Scripts Write and Hyperdrive Write."
  type        = string
  sensitive   = true
  ephemeral   = true
}

variable "worker_name" {
  type    = string
  default = "kalam-workflows"
}

variable "worker_bundle" {
  description = "Built Worker module (bun run build in workflows-cf)."
  type        = string
  default     = "../../../workflows-cf/dist/worker.js"
}

variable "bootstrap_state_path" {
  description = "Local state of the infra/terraform/bootstrap root; supplies the Workers AI token the run workflow calls the model with."
  type        = string
  default     = "../bootstrap/terraform.tfstate"
}

variable "llm_model" {
  description = "Workers AI text model the run workflow uses unless a step names its own."
  type        = string
  default     = "@cf/openai/gpt-oss-120b"
}

variable "compatibility_date" {
  type    = string
  default = "2026-10-01"
}

variable "neon_state_path" {
  description = "Local state of the infra/terraform/neon root; supplies the database connection."
  type        = string
  default     = "../neon/terraform.tfstate"
}

variable "media_bucket" {
  description = "R2 bucket (bootstrap root) that holds the audio windows a transcription reads."
  type        = string
  default     = "kalam-media"
}

variable "database_url" {
  description = "Postgres address, when the database was not created by infra/terraform/neon."
  type        = string
  default     = null
  sensitive   = true
}

variable "workers_ai_token" {
  description = "Workers AI token, when it was not created by infra/terraform/bootstrap."
  type        = string
  default     = null
  sensitive   = true
}

variable "hyperdrive_name" {
  type    = string
  default = "kalam-neon"
}

variable "workflow_prefix" {
  description = "Start of each Workflow name: PREFIX-embed, PREFIX-run and PREFIX-transcribe."
  type        = string
  default     = "kalam"
}
