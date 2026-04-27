/** @type {import('next').NextConfig} */
const nextConfig = {
  // `output: "export"` produces a fully static `out/` folder we can drop into
  // Hostinger cPanel's File Manager (public_html/<subdomain>).
  output: "export",
  reactStrictMode: true,
  trailingSlash: true,                 // friendlier for static hosts
  images: { unoptimized: true },       // no Next image server in static mode
  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
  },
};
module.exports = nextConfig;
