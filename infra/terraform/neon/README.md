# Neon project

Creates the `kalam` Neon project (Postgres 17, `main` branch, `kalam` role and database). Run from this folder.

```
export NEON_API_KEY=<your Neon API key>
terraform init
terraform plan  -var org_id=<neon-org-id>
terraform apply -var org_id=<neon-org-id>
```

The connection string is a sensitive output and lands in the local, gitignored state file:

```
terraform output -raw database_url
```

Give it to `kalam setup` when it asks for your own Postgres.
