# Access

One Cloudflare Access application for the whole host name of the `edge-cf` Worker.

| Who | How | Reaches |
| --- | --- | --- |
| `allowed_emails` in a browser | Access login page | everything |
| `allowed_emails` in an MCP client | Managed OAuth | everything, `/mcp` in practice |
| The service token | two request headers | `/mcp` only; the Worker refuses the rest |

The Worker verifies the `Cf-Access-Jwt-Assertion` token itself, so the containers stay closed if the application is removed.

Steps: [Deploy on Cloudflare](https://kalam.aliturki.com/docs/deploy-cloudflare).
