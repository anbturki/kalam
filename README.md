# Kalam

Search your own talks, videos and voice notes by meaning, in Arabic and English, and land on the moment it was said.

![Kalam's search page: an English question answered by timed passages from an Arabic talk](site/public/screens/search.png)

Kalam (كلام, "speech") takes YouTube videos, caption files or recordings, and makes every passage searchable by what it means. It has a web app, an API, a command line and an MCP server. It also translates English into spoken Egyptian Arabic, runs prompt workflows, and plans video series. You run it yourself; the models run on your own Cloudflare account.

## Install

You need [Docker](https://docs.docker.com/get-started/get-docker/), [uv](https://docs.astral.sh/uv/getting-started/installation/) and a Cloudflare account with a Workers AI token.

```
uvx --from git+https://github.com/anbturki/kalam kalam setup
```

Setup asks a few questions, checks your credentials, and starts everything at http://localhost:3550. It can load four short sample talks to try.

Documentation: **[kalam.aliturki.com](https://kalam.aliturki.com)**, with every [setting](https://kalam.aliturki.com/docs/configuration), [MCP](https://kalam.aliturki.com/docs/mcp), [self-hosting](https://kalam.aliturki.com/docs/self-host) and [security](https://kalam.aliturki.com/docs/security).

## Limits

- Text to embed or translate, and audio to transcribe, is sent to Cloudflare Workers AI. Use beyond the free allowance is billed to your account.
- There are no user accounts: one shared password, or a proxy that signs people in.
- YouTube downloads depend on yt-dlp and can be refused by YouTube.

## Develop

```
git clone https://github.com/anbturki/kalam && cd kalam
uv run kalam setup
uv run pytest && uv run ruff check
```

See [Development](https://kalam.aliturki.com/docs/development) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

[MIT](LICENSE). The teleprompter in `ui/vendor` is part of [Sabbura](https://github.com/anbturki/sabbura) and is Apache-2.0.

The Docker images also carry software under other licences. The API image has ffmpeg with x264 and mutagen (GPL-2.0 or later) and psycopg (LGPL-3.0); the web app image has libvips (LGPL-3.0 or later). `/app/THIRD_PARTY_NOTICES` in each image lists everything, with the licence texts and where the source code is.
