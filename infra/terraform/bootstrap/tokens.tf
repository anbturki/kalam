data "cloudflare_account_api_token_permission_groups_list" "api" {
  account_id = var.cloudflare_account_id
}

locals {
  permission_group_ids = {
    for entry in data.cloudflare_account_api_token_permission_groups_list.api.result : entry.name => entry.id...
  }

  workers_ai_permissions = ["Workers AI Read", "Workers AI Write"]
}

resource "cloudflare_account_token" "workers_ai" {
  account_id = var.cloudflare_account_id
  name       = "${var.name}-workers-ai"

  policies = [{
    effect            = "allow"
    permission_groups = [for name in local.workers_ai_permissions : { id = one(local.permission_group_ids[name]) }]
    resources         = jsonencode({ "com.cloudflare.api.account.${var.cloudflare_account_id}" = "*" })
  }]
}

resource "cloudflare_account_token" "workflows_run" {
  account_id = var.cloudflare_account_id
  name       = "${var.name}-workflows-run"

  policies = [{
    effect            = "allow"
    permission_groups = [{ id = one(local.permission_group_ids["Workers Scripts Write"]) }]
    resources         = jsonencode({ "com.cloudflare.api.account.${var.cloudflare_account_id}" = "*" })
  }]
}

locals {
  workflows_deploy_permissions = ["Workers Scripts Write", "Hyperdrive Write"]
}

resource "cloudflare_account_token" "workflows_deploy" {
  account_id = var.cloudflare_account_id
  name       = "${var.name}-workflows-deploy"

  policies = [{
    effect            = "allow"
    permission_groups = [for name in local.workflows_deploy_permissions : { id = one(local.permission_group_ids[name]) }]
    resources         = jsonencode({ "com.cloudflare.api.account.${var.cloudflare_account_id}" = "*" })
  }]
}

data "cloudflare_zone" "app" {
  filter = { name = var.zone }
}

locals {
  permission_ids_by_scope = {
    for scope in ["com.cloudflare.api.account", "com.cloudflare.api.account.zone"] : scope => {
      for entry in data.cloudflare_account_api_token_permission_groups_list.api.result : entry.name => entry.id
      if contains(entry.scopes, scope)
    }
  }

  access_permissions = [
    "Access: Apps and Policies Write",
    "Access: Service Tokens Write",
    "Access: Organizations Read",
  ]
}

resource "cloudflare_account_token" "access_deploy" {
  account_id = var.cloudflare_account_id
  name       = "${var.name}-access-deploy"

  policies = [{
    effect            = "allow"
    permission_groups = [for name in local.access_permissions : { id = local.permission_ids_by_scope["com.cloudflare.api.account"][name] }]
    resources         = jsonencode({ "com.cloudflare.api.account.${var.cloudflare_account_id}" = "*" })
  }]
}

locals {
  app_account_permissions = [
    "Workers Scripts Write",
    "Workers Containers Write",
    "Cloudchamber Write",
    "Account Settings Read",
  ]
  app_zone_permissions = ["Workers Routes Write", "DNS Write", "Zone Read"]
}

resource "cloudflare_account_token" "app_deploy" {
  account_id = var.cloudflare_account_id
  name       = "${var.name}-app-deploy"

  policies = [
    {
      effect            = "allow"
      permission_groups = [for name in local.app_account_permissions : { id = local.permission_ids_by_scope["com.cloudflare.api.account"][name] }]
      resources         = jsonencode({ "com.cloudflare.api.account.${var.cloudflare_account_id}" = "*" })
    },
    {
      effect            = "allow"
      permission_groups = [for name in local.app_zone_permissions : { id = local.permission_ids_by_scope["com.cloudflare.api.account.zone"][name] }]
      resources         = jsonencode({ "com.cloudflare.api.account.zone.${data.cloudflare_zone.app.zone_id}" = "*" })
    },
  ]
}
