import { NextResponse } from "next/server";

/**
 * Health check endpoint for container health monitoring
 * Used by Docker health checks, Kubernetes probes, and load balancers
 */
export async function GET() {
  return NextResponse.json(
    {
      status: "healthy",
      timestamp: new Date().toISOString(),
      service: "smartbiz-frontend",
      version: process.env.npm_package_version || "2.0.0",
    },
    { status: 200 }
  );
}
