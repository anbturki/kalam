output "project_id" {
  value = neon_project.kalam.id
}

output "database_url" {
  value     = neon_project.kalam.connection_uri
  sensitive = true
}

output "database_url_pooler" {
  value     = neon_project.kalam.connection_uri_pooler
  sensitive = true
}
