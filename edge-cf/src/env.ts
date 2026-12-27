import type { ApiContainer, McpContainer, UiContainer } from "./index";
import type { BackendSecret } from "./secrets";

export type Env = Record<BackendSecret, string | undefined> & {
  API: DurableObjectNamespace<ApiContainer>;
  MCP: DurableObjectNamespace<McpContainer>;
  UI: DurableObjectNamespace<UiContainer>;
  PUBLIC_HOST: string;
  TEAM_DOMAIN: string;
  AUDIENCE: string;
};
