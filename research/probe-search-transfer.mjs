// One bounded comparison of response encodings on the already running local preview.
import fs from 'node:fs';
import http from 'node:http';
import crypto from 'node:crypto';
import { gunzipSync, brotliDecompressSync, constants } from 'node:zlib';
import { performance } from 'node:perf_hooks';

const output = 'research/search-transfer-probe.json';
if (fs.existsSync(output)) throw new Error('Existing probe; do not repeat or overwrite it.');
const file = 'docs/.vitepress/dist/assets/chunks/@localSearchIndexroot.CbouoDwQ.js';
const raw = fs.readFileSync(file);
const hash = data => crypto.createHash('sha256').update(data).digest('hex');
const source = { file, bytes: raw.length, sha256: hash(raw) };
if (source.sha256 !== '845ada87580de3b1daba610990a597dd887a866613e54b2fb82e0fb3fe21c6ce') throw new Error('Source changed');
const url = 'http://127.0.0.1:4294/llm-from-zero/assets/chunks/@localSearchIndexroot.CbouoDwQ.js';
const report = { source, url, node: process.version, default_brotli_quality: constants.BROTLI_DEFAULT_QUALITY,
  scope: 'One sequential identity/gzip/br request each, same existing loopback asset. No browser, query execution, model, lab, load test, or general latency claim.', requests: [] };
for (const accept of ['identity', 'gzip', 'br']) {
  const result = await new Promise((resolve, reject) => {
    const start = performance.now();
    const request = http.get(url, { headers: { 'Accept-Encoding': accept }, agent: false }, response => {
      const headersMs = performance.now() - start;
      const chunks = [];
      let firstDataMs = null;
      response.on('data', chunk => {
        firstDataMs ??= performance.now() - start;
        chunks.push(chunk);
      });
      response.on('error', reject);
      response.on('end', () => {
        const completeMs = performance.now() - start;
        const encoded = Buffer.concat(chunks);
        const encoding = response.headers['content-encoding'] ?? 'identity';
        const decoded = encoding === 'br' ? brotliDecompressSync(encoded) : encoding === 'gzip' ? gunzipSync(encoded) : encoded;
        const row = { accept, status: response.statusCode, encoding, contentType: response.headers['content-type'],
          headersMs, firstDataMs, completeMs, encodedBytes: encoded.length, decodedBytes: decoded.length,
          decodedSha256: hash(decoded), sameContent: hash(decoded) === source.sha256 };
        if (row.status !== 200 || !row.sameContent) return reject(new Error(JSON.stringify(row)));
        resolve(row);
      });
    });
    request.setTimeout(60000, () => request.destroy(new Error('Local response timeout')));
    request.on('error', reject);
  });
  report.requests.push(result);
  fs.writeFileSync(output, JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify(result));
}
report.completed = true;
fs.writeFileSync(output, JSON.stringify(report, null, 2) + '\n');
