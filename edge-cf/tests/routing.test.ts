import { afterAll, beforeAll, expect, mock, test } from "bun:test";
import { exportJWK, generateKeyPair, SignJWT, type JWK } from "jose";

import type { Env } from "../src/env";

const HOST = "kalam.example.com";
const AUDIENCE = "app-audience";
const PERSON = { email: "person@example.com" };
const SERVICE = { common_name: "client.access" };

mock.module("@cloudflare/containers", () => ({
  Container: class {},
  getContainer: (name: string) => ({
    fetch: async (request: Request) => new Response(`${name} ${new URL(request.url).pathname}`),
  }),
}));

const worker = (await import("../src/index")).default;
const keys = await generateKeyPair("RS256", { extractable: true });
let team: ReturnType<typeof Bun.serve>;
let env: Env;

beforeAll(async () => {
  const jwk: JWK = { ...(await exportJWK(keys.publicKey)), kid: "k1", alg: "RS256" };
  team = Bun.serve({ hostname: "127.0.0.1", port: 0, fetch: () => Response.json({ keys: [jwk] }) });
  const names = { API: "api", MCP: "mcp", UI: "ui" };
  env = { ...names, PUBLIC_HOST: HOST, TEAM_DOMAIN: team.url.origin, AUDIENCE } as unknown as Env;
});

afterAll(() => team.stop(true));

function token(claims: Record<string, string>, audience = AUDIENCE): Promise<string> {
  return new SignJWT(claims)
    .setProtectedHeader({ alg: "RS256", kid: "k1" })
    .setIssuer(team.url.origin)
    .setAudience(audience)
    .setExpirationTime("1m")
    .sign(keys.privateKey);
}

async function get(path: string, jwt?: string, host = HOST): Promise<string> {
  const headers = jwt ? { "cf-access-jwt-assertion": jwt } : undefined;
  const response = await worker.fetch(new Request(`https://${host}${path}`, { headers }), env);
  return response.ok ? response.text() : String(response.status);
}

test("one host serves the app, the API and the MCP server by path", async () => {
  const person = await token(PERSON);
  expect(await get("/", person)).toBe("ui /");
  expect(await get("/mcpx", person)).toBe("ui /mcpx");
  expect(await get("/backend/stats", person)).toBe("api /stats");
  expect(await get("/mcp", person)).toBe("mcp /mcp");
  expect(await get("/.well-known/oauth-protected-resource/mcp", person)).toBe("404");
});

test("nothing is served without a valid token for this app and host", async () => {
  for (const path of ["/", "/backend/stats", "/mcp", "/.well-known/oauth-authorization-server"]) {
    expect(await get(path)).toBe("403");
    expect(await get(path, await token(PERSON, "another-app"))).toBe("403");
  }
  expect(await get("/", await token(PERSON), "other.example.com")).toBe("403");
});

test("a service token reaches the MCP server and nothing else", async () => {
  const service = await token(SERVICE);
  expect(await get("/mcp", service)).toBe("mcp /mcp");
  expect(await get("/", service)).toBe("403");
  expect(await get("/backend/stats", service)).toBe("403");
});
