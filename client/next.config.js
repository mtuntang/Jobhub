/** @type {import('next').NextConfig} */
const nextConfig = {
  // Plain HTML/JS in out/, hosted from S3 + CloudFront. No Next server.
  output: 'export',
  images: { unoptimized: true },
};

module.exports = nextConfig;
