# Bootstrap

Creates the scoped Cloudflare tokens that the other roots and the app use, and the R2 bucket for transcription. It is the only root that needs a token that can create tokens. State is local, holds the token values, and is ignored by git.

Steps: [Deploy on Cloudflare](https://kalam.aliturki.com/docs/deploy-cloudflare). List the outputs with `terraform output`.
