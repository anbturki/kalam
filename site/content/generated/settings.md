## Cloudflare Workers AI

| Setting | Required | Default | What it does |
| --- | --- | --- | --- |
| `CLOUDFLARE_ACCOUNT_ID` | yes | empty | The Cloudflare account that runs the models. |
| `CLOUDFLARE_API_TOKEN` | yes | empty | API token with Account, Workers AI, Read and Edit. |

## Models and language

| Setting | Required | Default | What it does |
| --- | --- | --- | --- |
| `KALAM_EMBED_MODEL` | no | `bge-m3` | Model that turns text into vectors; run kalam embed after a change. One of `qwen3-0.6b`, `bge-m3`. |
| `KALAM_LLM_MODEL` | no | `@cf/openai/gpt-oss-120b` | Language model for translation and workflows; another Workers AI text model id also works. One of `@cf/openai/gpt-oss-120b`, `@cf/openai/gpt-oss-20b`, `@cf/google/gemma-4-26b-a4b-it`, `@cf/qwen/qwen3.8-27b`, `@cf/meta/llama-4-scout-17b-16e-instruct`. |
| `KALAM_LANGUAGE` | no | `ar` | Spoken language chosen when you add a video or a file. One of `ar`, `en`, `fr`, `de`, `hi`, `id`, `it`, `ja`, `ko`, `fa`, `pt`, `ru`, `es`, `tr`, `ur`. |
| `KALAM_VIDEOS_AT_ONCE` | no | `1` | Videos fetched at the same time; higher numbers can trigger the YouTube bot check. One of `1`, `2`, `4`, `8`. |

## Database

| Setting | Required | Default | What it does |
| --- | --- | --- | --- |
| `KALAM_DATABASE` | no | `docker` | docker starts Postgres for you, external uses your own. One of `docker`, `external`. |
| `DATABASE_URL` | yes | empty | Postgres address used by the command line, with the pgvector extension available. |
| `KALAM_DOCKER_DATABASE_URL` | set for you | empty | The same database as the containers reach it; empty means DATABASE_URL. |
| `KALAM_POSTGRES_PASSWORD` | set for you | empty | Password of the Postgres that setup starts. |

## Ports

| Setting | Required | Default | What it does |
| --- | --- | --- | --- |
| `KALAM_UI_PORT` | no | `3550` | Web app. |
| `KALAM_API_PORT` | no | `3551` | HTTP API, always on this computer only. |
| `KALAM_POSTGRES_PORT` | no | `3552` | Postgres that setup starts, always on this computer only. |
| `KALAM_MCP_PORT` | no | `3553` | MCP server. |

## Who can reach it

| Setting | Required | Default | What it does |
| --- | --- | --- | --- |
| `KALAM_BIND` | no | `127.0.0.1` | Address the web app and MCP server listen on; 0.0.0.0 needs the password protection. One of `127.0.0.1`, `0.0.0.0`. |
| `KALAM_PUBLIC_HOST` | no | empty | The one host name people open, for example kalam.example.com: the app at /, the MCP server at /mcp. |
| `KALAM_ALLOWED_HOSTS` | no | empty | Any other names or addresses it answers to, separated by commas; localhost always works. |
| `KALAM_PROTECTION` | no | `none` | none for this computer only, password, or proxy when a sign-in service in front checks people. One of `none`, `password`, `proxy`. |
| `KALAM_ACCESS_PASSWORD` | no | empty | Shared password of at least 16 characters, when the protection is password. |

## Files

| Setting | Required | Default | What it does |
| --- | --- | --- | --- |
| `KALAM_CONTENT_DIR` | no | `content in the settings folder` | Your glossary, spelling rules, translation prompts and workflow files. |
| `KALAM_DATA_DIR` | no | `data in the settings folder` | Working files of the command line; the containers use their own volume. |
| `KALAM_MAX_UPLOAD_MB` | no | `2048` | Largest upload in the web app, in megabytes, all files of one import together. |

## Cloudflare Workflows and R2

| Setting | Required | Default | What it does |
| --- | --- | --- | --- |
| `CLOUDFLARE_WORKFLOWS_TOKEN` | no | empty | API token with Account, Workers Scripts, Edit; starts and stops Workflows. |
| `KALAM_WORKFLOW_EMBED` | no | empty | Workflow that embeds; empty runs it in the API. |
| `KALAM_WORKFLOW_WORKFLOW` | no | empty | Workflow that runs your workflows; empty runs them in the API. |
| `KALAM_WORKFLOW_TRANSCRIBE` | no | empty | Workflow that transcribes recordings; needs R2; empty transcribes in the API. |
| `KALAM_R2_ENDPOINT` | no | empty | S3 address of the R2 account. |
| `KALAM_R2_BUCKET` | no | empty | Bucket that holds audio while it is transcribed. |
| `KALAM_R2_ACCESS_KEY_ID` | no | empty | R2 access key id. |
| `KALAM_R2_SECRET_ACCESS_KEY` | no | empty | R2 secret access key. |
| `KALAM_R2_PREFIX` | no | `kalam/audio` | Folder inside the bucket. |

## Docker

| Setting | Required | Default | What it does |
| --- | --- | --- | --- |
| `COMPOSE_PROJECT_NAME` | no | `kalam` | Name of this installation in Docker; two installations need two names. |
| `COMPOSE_PROFILES` | set for you | empty | local starts Postgres, empty does not. |
| `KALAM_HOME_ID` | set for you | empty | Marks the Docker volumes of this installation, so another one never uses or deletes them. |
| `KALAM_VERSION` | set for you | empty | Image version; follows the installed command. |
| `KALAM_API_IMAGE` | no | `ghcr.io/anbturki/kalam-api:VERSION` | Image of the API, MCP server and migrations. |
| `KALAM_UI_IMAGE` | no | `ghcr.io/anbturki/kalam-ui:VERSION` | Image of the web app. |
