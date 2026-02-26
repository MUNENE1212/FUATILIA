import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Enable standalone output for Docker production builds
  // This creates a minimal production build without node_modules
  output: "standalone",

  // Enable strict mode for better development experience
  reactStrictMode: true,

  // Optimize images
  images: {
    // Disable image optimization in production if using external CDN
    unoptimized: process.env.NODE_ENV === "production",
    // Or configure remote patterns if using external images
    remotePatterns: [
      {
        protocol: "https",
        hostname: "**",
      },
    ],
  },

  // Security headers
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          {
            key: "X-Frame-Options",
            value: "DENY",
          },
          {
            key: "X-Content-Type-Options",
            value: "nosniff",
          },
          {
            key: "Referrer-Policy",
            value: "strict-origin-when-cross-origin",
          },
          {
            key: "X-XSS-Protection",
            value: "1; mode=block",
          },
        ],
      },
    ];
  },

  // Redirects (example)
  // async redirects() {
  //   return [];
  // },

  // Rewrites (example)
  // async rewrites() {
  //   return [];
  // },
};

export default nextConfig;
