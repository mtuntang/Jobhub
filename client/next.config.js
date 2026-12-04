/** @type {import('next').NextConfig} */
const nextConfig = {
  // Plain HTML/JS in out/, hosted from S3 + CloudFront. No Next server.
  output: 'export',
  // /jobs/ is written as jobs/index.html. S3 behind CloudFront doesn't resolve folders to index.html on its own:
  // see the CloudFront Function in the README.
  trailingSlash: true,
  images: { unoptimized: true },
};

module.exports = nextConfig;
