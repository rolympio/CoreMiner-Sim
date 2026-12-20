import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(__dirname, '../../..');
const PNG_MAGIC = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);

describe('Validação estrutural dos manifestos Excel e Microsoft 365 Copilot', () => {
  it('valida integrations/excel/manifest.xml e presença de ícones PNG válidos', () => {
    const excelDir = resolve(repoRoot, 'integrations/excel');
    const xml = readFileSync(resolve(excelDir, 'manifest.xml'), 'utf8');
    assert(xml.includes('xmlns="http://schemas.microsoft.com/office/appforoffice/1.1"'));
    assert(xml.includes('<DefaultLocale>pt-BR</DefaultLocale>'));
    assert(xml.includes('<Permissions>ReadWriteDocument</Permissions>'));
    assert(xml.includes('https://localhost:3443/taskpane.html'));
    assert(!/DefaultValue="http:\/\//.test(xml), 'Manifesto não deve conter URLs HTTP');
    for (const size of [16, 32, 64, 80]) {
      const iconPath = resolve(excelDir, `assets/icon-${size}.png`);
      assert(existsSync(iconPath), `Ícone ausente: ${iconPath}`);
      const head = readFileSync(iconPath).subarray(0, 8);
      assert(head.equals(PNG_MAGIC), `Ícone inválido (não PNG): ${iconPath}`);
    }
  });

  it('valida integrations/microsoft/* contra web/openapi.json sem segredos hardcoded', () => {
    const msDir = resolve(repoRoot, 'integrations/microsoft');
    const manifest = JSON.parse(readFileSync(resolve(msDir, 'manifest.json'), 'utf8')) as {
      manifestVersion: string;
      icons: { color: string; outline: string };
      copilotAgents: { declarativeAgents: Array<{ file: string }> };
    };
    const agent = JSON.parse(readFileSync(resolve(msDir, 'declarativeAgent.json'), 'utf8')) as {
      version: string;
      instructions: string;
      actions: Array<{ file: string }>;
    };
    const plugin = JSON.parse(readFileSync(resolve(msDir, 'ai-plugin.json'), 'utf8')) as {
      schema_version: string;
      functions: Array<{ name: string }>;
      runtimes: Array<{ auth: { type: string; reference_id: string } }>;
    };
    const mcpTemplate = JSON.parse(
      readFileSync(resolve(msDir, 'ai-plugin.mcp-remote.example.json'), 'utf8'),
    ) as { runtimes: Array<{ type: string }> };
    const openapi = JSON.parse(readFileSync(resolve(repoRoot, 'web/openapi.json'), 'utf8')) as {
      paths: Record<string, Record<string, { operationId?: string }>>;
    };

    assert.equal(manifest.manifestVersion, '1.19');
    assert.equal(manifest.copilotAgents.declarativeAgents[0]?.file, 'declarativeAgent.json');
    assert.equal(agent.version, 'v1.4');
    assert(agent.instructions.length < 8000);
    assert.equal(agent.actions[0]?.file, 'ai-plugin.json');
    assert.equal(plugin.schema_version, 'v2.4');
    assert.equal(plugin.runtimes[0]?.auth.type, 'OAuthPluginVault');
    assert.equal(plugin.runtimes[0]?.auth.reference_id, '<ENTRA_OAUTH_VAULT_ID>');
    assert.equal(mcpTemplate.runtimes[0]?.type, 'RemoteMCPServer');

    const opIds = Object.values(openapi.paths).flatMap((p) =>
      Object.values(p).map((m) => m.operationId),
    );
    for (const fn of plugin.functions) {
      assert.equal(
        opIds.filter((id) => id === fn.name).length,
        1,
        `operationId "${fn.name}" deve existir unicamente em web/openapi.json`,
      );
    }

    for (const iconName of [manifest.icons.color, manifest.icons.outline]) {
      const p = resolve(msDir, iconName);
      assert(existsSync(p), `Ícone M365 ausente: ${p}`);
      assert(readFileSync(p).subarray(0, 8).equals(PNG_MAGIC));
    }
  });

  it('valida templates de Copilot Studio / Power Automate com aprovação humana obrigatória', () => {
    const csDir = resolve(repoRoot, 'integrations/copilot-studio');
    const card = JSON.parse(
      readFileSync(resolve(csDir, 'adaptive-card-human-approval.json'), 'utf8'),
    ) as { type: string; version: string; actions: unknown[] };
    const flow = JSON.parse(
      readFileSync(resolve(csDir, 'power-automate-reference-flow.json'), 'utf8'),
    ) as { requires_human_approval: boolean; status: string };

    assert.equal(card.type, 'AdaptiveCard');
    assert.equal(card.version, '1.5');
    assert.equal(card.actions.length, 2);
    assert.equal(flow.requires_human_approval, true);
    assert.equal(flow.status, 'reference_template_not_deployed');
  });
});
