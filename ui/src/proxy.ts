import { timingSafeEqual } from "node:crypto";
import { NextResponse, type NextRequest } from "next/server";

const PASSWORD_PROTECTION = "password";
const CHALLENGE = 'Basic realm="kalam", charset="UTF-8"';

function passwordFrom(request: NextRequest): string | null {
  const [scheme, value] = (request.headers.get("authorization") ?? "").split(" ");
  if (scheme?.toLowerCase() === "bearer") return value ?? null;
  if (scheme?.toLowerCase() !== "basic" || !value) return null;
  const login = Buffer.from(value, "base64").toString("utf8");
  return login.slice(login.indexOf(":") + 1);
}

function matches(given: string, expected: string): boolean {
  const left = Buffer.from(given);
  const right = Buffer.from(expected);
  return left.length === right.length && timingSafeEqual(left, right);
}

// The API and the MCP server check the password themselves; passing through here would cut uploads at 10 MB.
export const config = { matcher: "/((?!backend/|mcp$).*)" };

export function proxy(request: NextRequest): NextResponse {
  if (process.env.KALAM_PROTECTION !== PASSWORD_PROTECTION) return NextResponse.next();
  const expected = process.env.KALAM_ACCESS_PASSWORD;
  const given = passwordFrom(request);
  if (expected && given !== null && matches(given, expected)) return NextResponse.next();
  return new NextResponse("password required", { status: 401, headers: { "WWW-Authenticate": CHALLENGE } });
}
