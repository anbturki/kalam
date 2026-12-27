resource "neon_project" "kalam" {
  name       = var.project_name
  org_id     = var.org_id
  region_id  = var.region_id
  pg_version = var.pg_version

  branch {
    name          = "main"
    role_name     = var.role_name
    database_name = var.database_name
  }
}
