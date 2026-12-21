/**
 * Gera ícones PNG oficiais do suplemento Excel CoreMiner-Sim (16, 32, 64 e 80 px)
 * usando exclusivamente módulos nativos do Node.js (node:zlib + node:fs).
 * Identidade visual baseada nos design tokens oficiais (#1e2022 e #4c9be0).
 */

import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { deflateSync } from 'node:zlib';

const __dirname = dirname(fileURLToPath(import.meta.url));
const assetsDir = resolve(__dirname, '../assets');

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
  const crcInput = Buffer.concat([typeBuf, data]);
  const crcBuf = Buffer.alloc(4);
  crcBuf.writeUInt32BE(crc32(crcInput), 0);
  return Buffer.concat([lenBuf, typeBuf, data, crcBuf]);
}

function createCoreMinerPng(size) {
  const raw = Buffer.alloc(size * (1 + size * 4));
  const cx = (size - 1) / 2;
  const cy = (size - 1) / 2;
  const outerR = size * 0.44;
  const innerR = size * 0.24;

  for (let y = 0; y < size; y += 1) {
    const rowStart = y * (1 + size * 4);
    raw[rowStart] = 0; // filter none
    for (let x = 0; x < size; x += 1) {
      const dx = Math.abs(x - cx);
      const dy = Math.abs(y - cy);
      // Hexágono estilizado (mineral/cristal) em azul CoreMiner #4c9be0 sobre fundo #1e2022
      const hexDist = Math.max(dx * 0.866 + dy * 0.5, dy);
      const offset = rowStart + 1 + x * 4;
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
      raw[offset] = r;
      raw[offset + 1] = g;
      raw[offset + 2] = b;
      raw[offset + 3] = 0xff;
    }
  }

  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(size, 0);
  ihdr.writeUInt32BE(size, 4);
  ihdr[8] = 8; // bit depth
  ihdr[9] = 6; // RGBA
  ihdr[10] = 0;
  ihdr[11] = 0;
  ihdr[12] = 0;

  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    makeChunk('IHDR', ihdr),
    makeChunk('IDAT', deflateSync(raw)),
    makeChunk('IEND', Buffer.alloc(0)),
  ]);
}

mkdirSync(assetsDir, { recursive: true });
for (const size of [16, 32, 64, 80]) {
  const out = resolve(assetsDir, `icon-${size}.png`);
  writeFileSync(out, createCoreMinerPng(size));
}
console.log('Ícones CoreMiner gerados em', assetsDir);
