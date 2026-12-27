data "terraform_remote_state" "neon" {
  count   = var.database_url == null ? 1 : 0
  backend = "local"
  config  = { path = var.neon_state_path }
}

data "terraform_remote_state" "bootstrap" {
  count   = var.workers_ai_token == null ? 1 : 0
  backend = "local"
  config  = { path = var.bootstrap_state_path }
}

locals {
  database_uri     = var.database_url != null ? var.database_url : data.terraform_remote_state.neon[0].outputs.database_url
  workers_ai_token = var.workers_ai_token != null ? var.workers_ai_token : data.terraform_remote_state.bootstrap[0].outputs.workers_ai_token
  database = regex(
    "^postgres(?:ql)?://(?P<user>[^:]+):(?P<password>[^@]+)@(?P<host>[^/:]+)(?::(?P<port>[0-9]+))?/(?P<name>[^?]+)",
    local.database_uri,
  )

  workflows = {
    embed      = { workflow_name = "${var.workflow_prefix}-embed", class_name = "EmbedWorkflow" }
    run        = { workflow_name = "${var.workflow_prefix}-run", class_name = "RunWorkflow" }
    transcribe = { workflow_name = "${var.workflow_prefix}-transcribe", class_name = "TranscribeWorkflow" }
  }
}

resource "cloudflare_hyperdrive_config" "neon" {
  account_id = var.cloudflare_account_id
  name       = var.hyperdrive_name

  origin = {
    scheme   = "postgres"
    host     = local.database.host
    port     = tonumber(coalesce(local.database.port, "5432"))
    database = local.database.name
    user     = local.database.user
    password = local.database.password
  }

  caching = { disabled = true }
}

resource "cloudflare_workers_script" "workflows" {
  account_id         = var.cloudflare_account_id
  script_name        = var.worker_name
  main_module        = "worker.js"
  content_file       = var.worker_bundle
  content_sha256     = filesha256(var.worker_bundle)
  compatibility_date = var.compatibility_date

  compatibility_flags = ["nodejs_compat"]

  bindings = [
    { name = "AI", type = "ai" },
    { name = "MEDIA", type = "r2_bucket", bucket_name = var.media_bucket },
    { name = "HYPERDRIVE", type = "hyperdrive", id = cloudflare_hyperdrive_config.neon.id },
    { name = "LLM_MODEL", type = "plain_text", text = var.llm_model },
    { name = "CLOUDFLARE_ACCOUNT_ID", type = "plain_text", text = var.cloudflare_account_id },
    { name = "CLOUDFLARE_API_TOKEN", type = "secret_text", text = local.workers_ai_token },
  ]
}

resource "cloudflare_workflow" "jobs" {
  for_each = local.workflows

  account_id    = var.cloudflare_account_id
  workflow_name = each.value.workflow_name
  class_name    = each.value.class_name
  script_name   = cloudflare_workers_script.workflows.script_name
}
