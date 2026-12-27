variable "org_id" {
  type        = string
  description = "Neon organization that owns the project"
}

variable "project_name" {
  type    = string
  default = "kalam"
}

variable "region_id" {
  type    = string
  default = "aws-eu-central-1"
}

variable "pg_version" {
  type    = number
  default = 17
}

variable "database_name" {
  type    = string
  default = "kalam"
}

variable "role_name" {
  type    = string
  default = "kalam"
}
