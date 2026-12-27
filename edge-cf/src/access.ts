import { createRemoteJWKSet, jwtVerify } from "jose";

import type { Env } from "./env";
import { ROUTE, type Route } from "./routes";

const ACCESS_HEADER = "cf-access-jwt-assertion";
const keySets = new Map<string, ReturnType<typeof createRemoteJWKSet>>();

function keySet(teamDomain: string): ReturnType<typeof createRemoteJWKSet> {
  let keys = keySets.get(teamDomain);
  if (!keys) {
    keys = createRemoteJWKSet(new URL(`${teamDomain}/cdn-cgi/access/certs`));
    keySets.set(teamDomain, keys);
  }
  return keys;
}

// Access already blocks unauthenticated requests at the edge; this check keeps the containers closed if the
// Access app is ever removed or misconfigured. A service token (common_name, no person) may use the MCP server only.
export async function verifyAccess(request: Request, env: Env, route: Route): Promise<boolean> {
  const token = request.headers.get(ACCESS_HEADER);
  if (!token || new URL(request.url).hostname !== env.PUBLIC_HOST) return false;
  try {
    const { payload } = await jwtVerify(token, keySet(env.TEAM_DOMAIN), {
      issuer: env.TEAM_DOMAIN,
      audience: env.AUDIENCE,
    });
    return payload.common_name === undefined || route === ROUTE.MCP;
  } catch {
    return false;
  }
}
