import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Static export: the site is plain HTML/JS served by Render's free static
  // hosting. All dynamic work happens in the FastAPI backend.
  output: "export",
  devIndicators: false,
};

export default nextConfig;
