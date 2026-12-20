/**
 * Gera ícones obrigatórios do pacote Microsoft 365 Copilot (color.png 192x192 e outline.png 32x32)
 * e valida estruturalmente manifest.json, declarativeAgent.json e ai-plugin.json contra
 * web/openapi.json (sem expor localhost nem publicar externamente).
 */

import assert from 'node:assert/strict';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { deflateSync } from 'node:zlib';

const __dirname = dirname(fileURLToPath(import.meta.url));
const msDir = resolve(__dirname, '..');
const repoRoot = resolve(msDir, '../..');

const CRC_TABLE = new Uint32Array(256);
for (let n = 0; n < 256; n += 1) {
  let c = n;
  for (let k = 0; k < 8; k += 1) {
    c = (c & 1) !== 0 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  }
  CRC_TABLE[n] = c >>> 0;
}

function crc32(buf) {
  let c = 0xffffffff;
  for (let i = 0; i < buf.length; i += 1) {
    c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8);
  }
  return (c ^ 0xffffffff) >>> 0;
}

function makeChunk(type, data) {
  const typeBuf = Buffer.from(type, 'ascii');
  const lenBuf = Buffer.alloc(4);
  lenBuf.writeUInt32BE(data.length, 0);
  const crcBuf = Buffer.alloc(4);
  crcBuf.writeUInt32BE(crc32(Buffer.concat([typeBuf, data])), 0);
  return Buffer.concat([lenBuf, typeBuf, data, crcBuf]);
}

function createIconPng(size, outlineOnly) {
  const raw = Buffer.alloc(size * (1 + size * 4));
  const cx = (size - 1) / 2;
  const cy = (size - 1) / 2;
  const outerR = size * 0.42;
  const innerR = size * 0.25;
  for (let y = 0; y < size; y += 1) {
    const rowStart = y * (1 + size * 4);
    raw[rowStart] = 0;
    for (let x = 0; x < size; x += 1) {
      const dx = Math.abs(x - cx);
      const dy = Math.abs(y - cy);
      const hexDist = Math.max(dx * 0.866 + dy * 0.5, dy);
      const off = rowStart + 1 + x * 4;
      if (outlineOnly) {
        const onRing = hexDist <= outerR && hexDist >= innerR;
        raw[off] = 0xff;
        raw[off + 1] = 0xff;
        raw[off + 2] = 0xff;
        raw[off + 3] = onRing ? 0xff : 0x00;
      } else {
        let r = 0x1e;
        let g = 0x20;
        let b = 0x22;
        if (hexDist <= outerR && hexDist >= innerR) {
          r = 0x4c;
          g = 0x9b;
          b = 0xe0;
        } else if (hexDist < innerR * 0.55) {
          r = 0xe6;
          g = 0xe8;
          b = 0xea;
        }
        raw[off] = r;
        raw[off + 1] = g;
        raw[off + 2] = b;
        raw[off + 3] = 0xff;
      }
    }
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(size, 0);
  ihdr.writeUInt32BE(size, 4);
  ihdr[8] = 8;
  ihdr[9] = 6;
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    makeChunk('IHDR', ihdr),
    makeChunk('IDAT', deflateSync(raw)),
    makeChunk('IEND', Buffer.alloc(0)),
  ]);
}

writeFileSync(resolve(msDir, 'color.png'), createIconPng(192, false));
writeFileSync(resolve(msDir, 'outline.png'), createIconPng(32, true));

const manifest = JSON.parse(readFileSync(resolve(msDir, 'manifest.json'), 'utf8'));
const agent = JSON.parse(readFileSync(resolve(msDir, 'declarativeAgent.json'), 'utf8'));
const plugin = JSON.parse(readFileSync(resolve(msDir, 'ai-plugin.json'), 'utf8'));
const openapi = JSON.parse(readFileSync(resolve(repoRoot, 'web/openapi.json'), 'utf8'));

assert.equal(manifest.manifestVersion, '1.19');
assert.equal(manifest.copilotAgents.declarativeAgents[0].file, 'declarativeAgent.json');
assert(existsSync(resolve(msDir, manifest.icons.color)), 'color.png ausente');
assert(existsSync(resolve(msDir, manifest.icons.outline)), 'outline.png ausente');
assert.equal(agent.version, 'v1.4');
assert(agent.instructions.length < 8000, 'instructions excede 8000 caracteres');
assert.equal(agent.actions[0].file, 'ai-plugin.json');
assert.equal(plugin.schema_version, 'v2.4');

const opIds = Object.values(openapi.paths).flatMap((p) => Object.values(p).map((m) => m.operationId));
for (const fn of plugin.functions) {
  assert.equal(
    opIds.filter((id) => id === fn.name).length,
    1,
    `operationId "${fn.name}" não encontrado unicamente em web/openapi.json`,
  );
}

console.log(
  JSON.stringify(
    {
      package: 'integrations/microsoft',
      manifestVersion: manifest.manifestVersion,
      agentVersion: agent.version,
      pluginSchemaVersion: plugin.schema_version,
      verifiedOperationIds: plugin.functions.map((f) => f.name),
      placeholdersPendingCorporateTenant: ['<COREMINER_HTTPS_HOST>', '<COREMINER_HTTPS_BASE_URL>', '<ENTRA_OAUTH_VAULT_ID>'],
      iconsGenerated: ['color.png (192x192)', 'outline.png (32x32)'],
      status: 'structurally_valid_pending_corporate_tenant',
    },
    null,
    2,
  ),
);
