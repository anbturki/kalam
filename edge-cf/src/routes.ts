export const ROUTE = { UI: "ui", API: "api", MCP: "mcp", NONE: "none" } as const;
export type Route = (typeof ROUTE)[keyof typeof ROUTE];

export const API_PREFIX = "/backend";
const MCP_PATH = "/mcp";
const WELL_KNOWN_PREFIX = "/.well-known/";

function isUnder(pathname: string, prefix: string): boolean {
  return pathname === prefix || pathname.startsWith(`${prefix}/`);
}

// Access answers the OAuth metadata paths itself. One that still arrives here must not get the web app's HTML.
export function routeFor(pathname: string): Route {
  if (pathname.startsWith(WELL_KNOWN_PREFIX)) return ROUTE.NONE;
  if (isUnder(pathname, MCP_PATH)) return ROUTE.MCP;
  if (isUnder(pathname, API_PREFIX)) return ROUTE.API;
  return ROUTE.UI;
}
