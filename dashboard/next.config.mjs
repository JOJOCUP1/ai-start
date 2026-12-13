/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // The dashboard is a pure client of the engine API; no server-side secrets.
  env: {
    NEXT_PUBLIC_ENGINE_URL:
      process.env.NEXT_PUBLIC_ENGINE_URL ?? "http://127.0.0.1:8000",
  },
};

export default nextConfig;
