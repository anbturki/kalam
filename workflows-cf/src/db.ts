import postgres from "postgres";

import type { Env } from "./env";

export type Sql = postgres.Sql;

const MAX_CONNECTIONS = 5;

export function connect(env: Env): Sql {
  return postgres(env.HYPERDRIVE.connectionString, { max: MAX_CONNECTIONS, fetch_types: false });
}
