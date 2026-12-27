import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parseEnv } from "node:util";

import { BACKEND_SECRETS } from "../src/secrets";

const ROOT = join(import.meta.dir, "../..");
const INFRA = join(ROOT, "infra/terraform");
const settings = parseEnv(readFileSync(join(ROOT, ".env"), "utf8"));
const REQUIRED = ["KALAM_PUBLIC_HOST", "DATABASE_URL", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"] as const;

function output(root: string, name: string): string {
  const result = Bun.spawnSync(["terraform", `-chdir=${join(INFRA, root)}`, "output", "-raw", name]);
  if (result.exitCode !== 0) throw new Error(`run terraform apply in infra/terraform/${root} first (${name})`);
  return result.stdout.toString().trim();
}

function required(name: string): string {
  const value = settings[name];
  if (!value) throw new Error(`${name} is not set in .env`);
  return value;
}

const host = required("KALAM_PUBLIC_HOST");
REQUIRED.forEach(required);

const planned = output("bootstrap", "hostname");
if (planned !== host) {
  throw new Error(`Terraform protects ${planned}, but KALAM_PUBLIC_HOST is ${host}: apply bootstrap and access again`);
}

const secrets = Object.fromEntries(BACKEND_SECRETS.map((name) => [name, settings[name] ?? ""]));
const directory = mkdtempSync(join(tmpdir(), "kalam-deploy-"));
const secretsFile = join(directory, "secrets.json");

const vars = [
  `PUBLIC_HOST:${host}`,
  `TEAM_DOMAIN:https://${output("access", "team_domain")}`,
  `AUDIENCE:${output("access", "audience")}`,
];
const command = [
  "wrangler", "deploy",
  "--domain", host,
  "--secrets-file", secretsFile,
  ...vars.flatMap((entry) => ["--var", entry]),
  ...process.argv.slice(2),
];

try {
  writeFileSync(secretsFile, JSON.stringify(secrets), { mode: 0o600 });
  const deployed = Bun.spawnSync(["bunx", ...command], {
    stdio: ["inherit", "inherit", "inherit"],
    env: { ...process.env, CLOUDFLARE_API_TOKEN: output("bootstrap", "app_deploy_token") },
  });
  process.exitCode = deployed.exitCode;
} finally {
  rmSync(directory, { recursive: true, force: true });
}
