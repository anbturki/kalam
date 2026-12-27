import type { NextConfig } from "next";

const API_URL = process.env.KALAM_API_URL ?? "http://127.0.0.1:3551";
const MCP_URL = process.env.KALAM_MCP_URL ?? "http://127.0.0.1:3553";
const BACKEND_TIMEOUT_MS = 300_000;

const SECURITY_HEADERS = [
  { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
];

const nextConfig: NextConfig = {
  output: "standalone",
  compress: false,
  transpilePackages: ["sabbura-teleprompter"],
  images: { remotePatterns: [{ protocol: "https", hostname: "i.ytimg.com" }] },
  headers: async () => [{ source: "/:path*", headers: SECURITY_HEADERS }],
  rewrites: async () => [
    { source: "/backend/:path*", destination: `${API_URL}/:path*` },
    { source: "/mcp", destination: `${MCP_URL}/mcp` },
  ],
  experimental: { proxyTimeout: BACKEND_TIMEOUT_MS },
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
