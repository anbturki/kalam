resource "cloudflare_r2_bucket" "media" {
  account_id = var.cloudflare_account_id
  name       = var.media_bucket
  location   = var.media_bucket_location

  lifecycle {
    prevent_destroy = true
  }
}

resource "cloudflare_account_token" "media_r2" {
  account_id = var.cloudflare_account_id
  name       = "${var.name}-media-r2"

  policies = [{
    effect            = "allow"
    permission_groups = [{ id = one(local.permission_group_ids["Workers R2 Storage Bucket Item Write"]) }]
    resources = jsonencode({
      "com.cloudflare.edge.r2.bucket.${var.cloudflare_account_id}_default_${cloudflare_r2_bucket.media.name}" = "*"
    })
  }]
}
