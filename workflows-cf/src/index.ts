import type { Env } from "./env";

export { EmbedWorkflow } from "./embed-workflow";
export { RunWorkflow } from "./workflow-run";
export { TranscribeWorkflow } from "./transcribe-workflow";

export default {
  async fetch(): Promise<Response> {
    return Response.json({ service: "kalam-workflows", ok: true });
  },
} satisfies ExportedHandler<Env>;
