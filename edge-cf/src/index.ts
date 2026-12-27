import { Container, getContainer } from "@cloudflare/containers";

import { verifyAccess } from "./access";
import type { Env } from "./env";
import { API_PREFIX, ROUTE, routeFor, type Route } from "./routes";
import { BACKEND_SECRETS } from "./secrets";

type ContainerContext = ConstructorParameters<typeof Container<Env>>[0];

function backendEnv(env: Env): Record<string, string> {
  const vars: Record<string, string> = {
    KALAM_PUBLIC_HOST: env.PUBLIC_HOST,
    KALAM_INTERNAL_HOSTS: INTERNAL_HOST,
    KALAM_BIND: LOOPBACK,
    KALAM_PROTECTION: BEHIND_ACCESS,
  };
  for (const name of BACKEND_SECRETS) {
    const value = env[name];
    if (value) vars[name] = value;
  }
  return vars;
}

const INTERNAL_HOST = "container";
// Only this Worker reaches the containers, and it lets nobody through without a valid Access token.
const LOOPBACK = "127.0.0.1";
const BEHIND_ACCESS = "proxy";
const BUSY_URL = `http://${INTERNAL_HOST}/busy`;
const JOBS_FLAG = "kalam:jobs-running";
const PORT_READY_TIMEOUT_MS = 90_000;
const PROXY_RETRIES = 2;
const PROXY_RETRY_DELAY_MS = 1_500;
const PROXY_FAILURE_PREFIXES = ["Error proxying request to container", "Failed to start container"];
const RETRYABLE_STATUSES = [500, 503];

function failure(error: unknown): Response {
  const message = error instanceof Error ? error.message : String(error);
  return new Response(`Failed to start container: ${message}`, { status: 503, headers: { "Retry-After": "5" } });
}

abstract class KalamContainer extends Container<Env> {
  override async fetch(request: Request): Promise<Response> {
    try {
      await this.startAndWaitForPorts(this.defaultPort, {
        portReadyTimeoutMS: PORT_READY_TIMEOUT_MS,
        abort: request.signal,
      });
    } catch (error) {
      return failure(error);
    }
    return super.fetch(request);
  }
}

export class ApiContainer extends KalamContainer {
  override defaultPort = 3551;
  override sleepAfter = "2h";
  override entrypoint = ["sh", "-c", "kalam migrate && exec kalam api --host 0.0.0.0"];

  constructor(ctx: ContainerContext, env: Env) {
    super(ctx, env);
    this.envVars = backendEnv(env);
  }

  override async onActivityExpired(): Promise<void> {
    if (await this.jobsRunning()) return;
    await super.onActivityExpired();
  }

  async revive(): Promise<void> {
    if (this.ctx.container?.running) {
      await this.ctx.storage.put(JOBS_FLAG, await this.jobsRunning());
      return;
    }
    if ((await this.ctx.storage.get<boolean>(JOBS_FLAG)) === false) return;
    await this.startAndWaitForPorts(this.defaultPort, { portReadyTimeoutMS: PORT_READY_TIMEOUT_MS });
    await this.ctx.storage.put(JOBS_FLAG, await this.jobsRunning());
  }

  private async jobsRunning(): Promise<boolean> {
    try {
      const port = this.ctx.container?.getTcpPort(this.defaultPort);
      if (!port) return false;
      const response = await port.fetch(BUSY_URL);
      const { jobs } = (await response.json()) as { jobs: number };
      return jobs > 0;
    } catch {
      return false;
    }
  }
}

export class McpContainer extends KalamContainer {
  override defaultPort = 3553;
  override sleepAfter = "30m";
  override entrypoint = ["kalam", "mcp", "--transport", "streamable-http", "--host", "0.0.0.0", "--port", "3553"];

  constructor(ctx: ContainerContext, env: Env) {
    super(ctx, env);
    this.envVars = backendEnv(env);
  }
}

export class UiContainer extends KalamContainer {
  override defaultPort = 3550;
  override sleepAfter = "30m";
}

async function isProxyFailure(response: Response): Promise<boolean> {
  if (!RETRYABLE_STATUSES.includes(response.status)) return false;
  const body = await response.clone().text();
  return PROXY_FAILURE_PREFIXES.some((prefix) => body.startsWith(prefix));
}

async function withRetry(request: Request, send: (request: Request) => Promise<Response>): Promise<Response> {
  for (let attempt = 0; ; attempt++) {
    const response = await send(request.clone()).catch(failure);
    if (attempt >= PROXY_RETRIES || !(await isProxyFailure(response))) return response;
    await new Promise((resolve) => setTimeout(resolve, PROXY_RETRY_DELAY_MS));
  }
}

function withoutPrefix(request: Request, prefix: string): Request {
  const url = new URL(request.url);
  url.pathname = url.pathname.slice(prefix.length) || "/";
  return new Request(url.href, request);
}

function forward(request: Request, env: Env, route: Route): Promise<Response> {
  switch (route) {
    case ROUTE.MCP:
      return withRetry(request, (r) => getContainer(env.MCP).fetch(r));
    case ROUTE.API:
      return withRetry(request, (r) => getContainer(env.API).fetch(withoutPrefix(r, API_PREFIX)));
    case ROUTE.UI:
      return withRetry(request, (r) => getContainer(env.UI).fetch(r));
    case ROUTE.NONE:
      return Promise.resolve(new Response("Not found", { status: 404 }));
  }
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const route = routeFor(new URL(request.url).pathname);
    if (!(await verifyAccess(request, env, route))) return new Response("Forbidden", { status: 403 });
    return forward(request, env, route);
  },

  async scheduled(_controller: ScheduledController, env: Env): Promise<void> {
    await getContainer(env.API).revive();
  },
} satisfies ExportedHandler<Env>;
