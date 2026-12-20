/**
 * Empacota o suplemento Excel Office.js em integrations/excel/dist/ usando esbuild.
 */

import { cpSync, mkdirSync, rmSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const __dirname = dirname(fileURLToPath(import.meta.url));
const rootDir = resolve(__dirname, '..');
const distDir = resolve(rootDir, 'dist');

rmSync(distDir, { recursive: true, force: true });
mkdirSync(resolve(distDir, 'assets'), { recursive: true });

await build({
  entryPoints: [resolve(rootDir, 'src/taskpane.ts')],
  bundle: true,
  format: 'esm',
  target: ['es2022'],
  outfile: resolve(distDir, 'taskpane.js'),
  sourcemap: true,
});

cpSync(resolve(rootDir, 'public/taskpane.html'), resolve(distDir, 'taskpane.html'));
cpSync(resolve(rootDir, 'src/taskpane.css'), resolve(distDir, 'taskpane.css'));
cpSync(resolve(rootDir, 'assets'), resolve(distDir, 'assets'), { recursive: true });

console.log('Build concluído em', distDir);
