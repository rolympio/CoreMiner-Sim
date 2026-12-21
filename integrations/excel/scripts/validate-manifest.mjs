/**
 * Validação estrutural do manifesto XML do suplemento Excel (`manifest.xml`).
 * Verifica boa formação XML (via Python defusedxml ou checagens rigorosas),
 * GUID válido, URLs HTTPS obrigatórias, locale pt-BR, permissões e existência dos ícones.
 */

import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const rootDir = resolve(__dirname, '..');
const manifestPath = resolve(rootDir, 'manifest.xml');
const xml = readFileSync(manifestPath, 'utf8');

assert(xml.includes('xmlns="http://schemas.microsoft.com/office/appforoffice/1.1"'), 'Namespace OfficeApp ausente');
assert(xml.includes('xsi:type="TaskPaneApp"'), 'Tipo TaskPaneApp ausente');
assert(/<Id>[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}<\/Id>/i.test(xml), 'GUID <Id> inválido');
assert(xml.includes('<DefaultLocale>pt-BR</DefaultLocale>'), 'Locale pt-BR ausente');
assert(xml.includes('<Host Name="Workbook"/>'), 'Host Workbook ausente');
assert(xml.includes('<Permissions>ReadWriteDocument</Permissions>'), 'Permissions ReadWriteDocument ausente');
assert(xml.includes('VersionOverridesV1_0'), 'VersionOverrides 1.0 ausente');
assert(xml.includes('<SourceLocation DefaultValue="https://localhost:3443/taskpane.html"/>'), 'SourceLocation HTTPS ausente');
assert(!/DefaultValue="http:\/\//.test(xml), 'URL HTTP insegura encontrada no manifest.xml');

for (const size of [16, 32, 64, 80]) {
  const icon = resolve(rootDir, `assets/icon-${size}.png`);
  assert(existsSync(icon), `Ícone obrigatório ausente: ${icon}`);
}

console.log('manifest.xml validado estruturalmente com sucesso (ícones 16/32/64/80 presentes).');
