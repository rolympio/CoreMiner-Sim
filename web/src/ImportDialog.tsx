import { describeImport, type ImportPreview } from './importData';
import type { UnitNode } from './model';

const fmt = (value: number) => value.toLocaleString('pt-BR', { maximumFractionDigits: 2 });

/** Tela de conferência: mostra o que a planilha traz e só aplica depois do "Importar". */
export function ImportDialog({
  preview,
  nodes,
  onConfirm,
  onCancel,
}: {
  preview: ImportPreview;
  nodes: UnitNode[];
  onConfirm: () => void;
  onCancel: () => void;
}) {
  const { feeds, measurements } = describeImport(nodes, preview);
  const empty = feeds.length === 0 && measurements.length === 0;
  return (
    <div className="modal-backdrop">
      <div role="dialog" aria-modal="true" aria-labelledby="import-title" className="modal">
        <h2 id="import-title">Conferir antes de importar</h2>
        <p>Nada foi alterado ainda. Confira o que a planilha traz e confirme para aplicar.</p>
        {empty && <p>A planilha não trouxe alimentação nem granulometria medida.</p>}
        {feeds.length > 0 && (
          <section>
            <h3>Alimentações</h3>
            <table>
              <thead>
                <tr>
                  <th>Alimentação</th>
                  <th>Sólidos antes → depois (t/h)</th>
                  <th>Água antes → depois (t/h)</th>
                </tr>
              </thead>
              <tbody>
                {feeds.map((f) => (
                  <tr key={f.key}>
                    <td>{f.key}</td>
                    <td>
                      {fmt(f.before)} → {fmt(f.after)}
                    </td>
                    <td>
                      {fmt(f.waterBefore)} → {fmt(f.waterAfter)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}
        {measurements.length > 0 && (
          <section>
            <h3>Granulometria medida</h3>
            <ul>
              {measurements.map((m) => (
                <li key={m.key}>
                  {m.key}: {m.replaces ? 'substitui a medida atual' : 'nova medida'}
                </li>
              ))}
            </ul>
          </section>
        )}
        {preview.warnings.length > 0 && (
          <section>
            <h3>Avisos</h3>
            <ul role="alert">
              {preview.warnings.map((w) => (
                <li key={w}>{w}</li>
              ))}
            </ul>
          </section>
        )}
        <div className="modal-actions">
          <button type="button" onClick={onCancel}>
            Cancelar
          </button>
          <button type="button" disabled={empty} onClick={onConfirm}>
            Importar
          </button>
        </div>
      </div>
    </div>
  );
}
