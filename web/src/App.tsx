import {
  Background,
  type Connection,
  Controls,
  type Edge,
  MarkerType,
  ReactFlow,
  useEdgesState,
  useNodesState,
} from '@xyflow/react';
import { CircleAlert, FolderOpen, Play, Save } from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';
import { api } from './api/client';
import * as history from './history';
import { EquipmentIcon, grouped } from './icons';
import { DesignStudio } from './DesignStudio';
import { PlantStudio } from './PlantStudio';
import { VirtualPlant } from './VirtualPlant';
import { ImportDialog } from './ImportDialog';
import { MappingDialog, type Mapping, type SheetView } from './MappingDialog';
import { applyImport, fileToBase64, type ImportPreview } from './importData';
import { ProjectSettings, UnitInspector } from './Inspector';
import { loadTemplates, saveTemplates, type Template } from './library';
import {
  adaptNodesToSettings,
  edgeBetween,
  type EquipmentType,
  type UserModels,
  format,
  nextId,
  problem,
  pruneEdges,
  renameUnit,
  type Project,
  type Settings,
  type SimulationResult,
  type StreamResult,
  toFlow,
  toProject,
  type UnitData,
  type UnitNode,
} from './model';
import type { Scenario } from './PsdChart';
import { Results } from './Results';
import { fromUm, type SizeUnit, sizeUnitFor } from './size';
import { UnitNodeView } from './UnitNode';

type ExampleKind = 'grinding' | 'pelletizing' | 'iron_ore';
const nodeTypes = { unit: UnitNodeView };
const edgeOptions = { type: 'smoothstep', markerEnd: { type: MarkerType.ArrowClosed } };
const EMPTY: Settings = { name: 'Novo projeto', apertures_um: [], species: [] };
const OFFLINE = 'Núcleo indisponível. Inicie a API e recarregue a página.';
const TABS = [
  ['sim', 'Process Simulation'],
  ['design', 'Circuit Design & Optimization'],
  ['plant', 'Plant Economics'],
  ['vplant', 'Virtual Plant / Simulação Dinâmica'],
] as const;
type Tab = (typeof TABS)[number][0];

/** Chave do que altera o resultado: posições no desenho não contam. */
const physics = (project: Project) =>
  JSON.stringify({
    ...project,
    measurements: [],
    units: project.units.map(({ id, type, params }) => [id, type, params]),
  });

function edgeLabel(stream: StreamResult, unit: SizeUnit): string {
  const parts = [`${format(stream.solids_tph, 1)} t/h`];
  if (typeof stream.solids_percent === 'number') {
    parts.push(`${format(stream.solids_percent, 1)}% sól.`);
  }
  if (typeof stream.p80_um === 'number') {
    parts.push(`P80 ${format(fromUm(stream.p80_um, unit), unit === 'cm' ? 2 : 0)} ${unit}`);
  }
  if (typeof stream.fe_percent === 'number') {
    parts.push(`Fe ${format(stream.fe_percent, 1)}%`);
  }
  if (typeof stream.sio2_percent === 'number') {
    parts.push(`SiO₂ ${format(stream.sio2_percent, 1)}%`);
  }
  return parts.join(' · ');
}

export function App() {
  const [types, setTypes] = useState<EquipmentType[]>([]);
  const [userModels, setUserModels] = useState<UserModels>();
  const [settings, setSettings] = useState<Settings>(EMPTY);
  const [nodes, setNodes, onNodesChange] = useNodesState<UnitNode>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);
  const [run, setRun] = useState<{ result: SimulationResult; key: string } | null>(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0); // recria o painel de propriedades
  const [canvas, setCanvas] = useState(0); // recria o fluxograma: só ao abrir outro projeto
  const fileInput = useRef<HTMLInputElement>(null);
  const sheetInput = useRef<HTMLInputElement>(null);
  const mapInput = useRef<HTMLInputElement>(null);
  const [pendingImport, setPendingImport] = useState<ImportPreview | null>(null);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [showEdgeLabels, setShowEdgeLabels] = useState(true);
  const [tab, setTab] = useState<Tab>('sim');
  const past = useRef(history.start(''));
  const [templates, setTemplates] = useState<Template[]>(loadTemplates);
  const keepTemplates = (list: Template[]) => {
    setTemplates(list);
    saveTemplates(list);
  };

  const load = useCallback(
    (project: Project, known: EquipmentType[]) => {
      const flow = toFlow(project, known);
      setSettings({
        name: project.name,
        apertures_um: project.apertures_um,
        species: project.species,
      });
      setNodes(flow.nodes);
      setEdges(flow.edges);
      setError('');
      setRevision((r) => r + 1);
    },
    [setNodes, setEdges],
  );

  const loadExample = useCallback(
    async (kind: ExampleKind = 'grinding') => {
      try {
        const [equipment, example] = await Promise.all([
          api.GET('/api/equipment'),
          api.GET('/api/projects/example', { params: { query: { kind } } }),
        ]);
        if (!equipment.data || !example.data) throw new Error('resposta vazia');
        setTypes(equipment.data);
        setUserModels((await api.GET('/api/user-models')).data);
        load(example.data, equipment.data);
        setCanvas((c) => c + 1);
        setRun(null);
        setScenarios([]);
        setNotice('');
      } catch {
        setError(OFFLINE);
      }
    },
    [load],
  );

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- só altera estado após o await
    void loadExample();
  }, [loadExample]);

  const project = toProject(settings, nodes, edges);
  const sizeUnit = sizeUnitFor(nodes.map((n) => n.data.type));

  // Registra no histórico quando a edição assenta (digitação e arraste não geram passos).
  const snapshot = settings === EMPTY ? '' : JSON.stringify(project);
  const dragging = nodes.some((n) => n.dragging);
  useEffect(() => {
    if (!snapshot || dragging) return;
    const timer = setTimeout(() => {
      past.current = past.current.present
        ? history.record(past.current, snapshot)
        : history.start(snapshot);
    }, 400);
    return () => {
      clearTimeout(timer);
    };
  }, [snapshot, dragging]);

  const step = useCallback(
    (move: (h: history.History) => history.History) => {
      const next = move(past.current);
      if (next === past.current) return;
      past.current = next;
      load(JSON.parse(next.present) as Project, types);
    },
    [load, types],
  );

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const typing = event.target instanceof HTMLElement && event.target.matches('input, textarea');
      const key = event.key.toLowerCase();
      // Na aba de projeto o projeto da simulação está oculto: não o altera às escondidas.
      if (tab !== 'sim' || typing || !(event.ctrlKey || event.metaKey)) return;
      if (key !== 'z' && key !== 'y') return;
      event.preventDefault();
      step(key === 'y' || event.shiftKey ? history.redo : history.undo);
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
    };
  }, [step, tab]);

  const simulate = async () => {
    setBusy(true);
    setError('');
    let failed: string | undefined;
    try {
      const { data, error: body } = await api.POST('/api/simulate', { body: project });
      if (data) {
        setRun({ result: data, key: physics(project) });
      } else {
        const found = problem(body);
        failed = found.unit;
        setRun(null);
        setError(found.message);
      }
    } catch {
      setError(OFFLINE);
    }
    setNodes((list) => list.map((n) => ({ ...n, data: { ...n.data, failed: n.id === failed } })));
    setBusy(false);
  };

  /** Mostra um projeto já validado como o projeto aberto (arquivo ou aba de projeto). */
  const show = (data: Project) => {
    load(data, types);
    setCanvas((c) => c + 1);
    setRun(null);
    setScenarios([]);
    setNotice('');
  };

  const open = async (file: File) => {
    try {
      const raw = JSON.parse(await file.text()) as Project;
      const { data, error: body } = await api.POST('/api/projects/validate', { body: raw });
      if (data) show(data);
      else setError(problem(body).message);
    } catch {
      setError('Não foi possível abrir: o arquivo não é um JSON válido.');
    }
  };

  const download = (blob: Blob, extension: string, name = settings.name) => {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${name.replace(/[^\p{L}\p{N} _-]/gu, '') || 'projeto'}.${extension}`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const exportAs = async (kind: 'csv' | 'xlsx') => {
    try {
      const { data, error: body } = await api.POST('/api/export/{kind}', {
        params: { path: { kind } },
        body: project,
        parseAs: 'blob',
      });
      if (data) download(data, kind);
      else setError(problem(body).message);
    } catch {
      setError(OFFLINE);
    }
  };

  const downloadTemplate = async () => {
    try {
      const { data, error: body } = await api.POST('/api/template', {
        body: project,
        parseAs: 'blob',
      });
      if (data) download(data, 'xlsx', `planilha-modelo ${settings.name}`);
      else setError(problem(body).message);
    } catch {
      setError(OFFLINE);
    }
  };

  const [mapSource, setMapSource] = useState<{ base64: string; view: SheetView } | null>(null);

  const inspectSheet = async (base64: string, sheet?: string) => {
    try {
      const { data, error: body } = await api.POST('/api/import/inspect', {
        body: { project, file_base64: base64, ...(sheet ? { sheet } : {}) },
      });
      if (data) {
        setError('');
        setMapSource({ base64, view: data });
      } else setError(problem(body).message);
    } catch {
      setError(OFFLINE);
    }
  };

  const previewMapped = async (mapping: Mapping) => {
    if (!mapSource) return;
    try {
      const { data, error: body } = await api.POST('/api/import/mapped', {
        body: { project, file_base64: mapSource.base64, mapping },
      });
      if (data) {
        setError('');
        setMapSource(null);
        setPendingImport(data);
      } else setError(problem(body).message);
    } catch {
      setError(OFFLINE);
    }
  };

  const previewImport = async (file: File) => {
    try {
      const { data, error: body } = await api.POST('/api/import/template', {
        body: { project, file_base64: await fileToBase64(file) },
      });
      if (data) {
        setError('');
        setPendingImport(data);
      } else setError(problem(body).message);
    } catch {
      setError(OFFLINE);
    }
  };

  const confirmImport = () => {
    if (!pendingImport) return;
    setNodes((list) => applyImport(list, pendingImport));
    setRevision((r) => r + 1);
    setNotice('Dados importados. Simule para ver o efeito; Desfazer volta ao estado anterior.');
    setPendingImport(null);
  };

  const addTemplate = (template: Template) => {
    const spec = types.find((t) => t.type === template.type);
    if (!spec) {
      setError(`Tipo não instalado: ${template.type}`);
      return;
    }
    setNodes((list) => [
      ...list,
      {
        id: nextId(template.name.replace(/\./g, ' '), list),
        type: 'unit' as const,
        position: { x: 80 + 30 * list.length, y: 40 + 30 * list.length },
        data: {
          type: template.type,
          params: structuredClone(template.params),
          feeds: {},
          spec,
          ...(template.appearance ? { appearance: template.appearance } : {}),
        },
      },
    ]);
  };

  const rename = (from: string, to: string) => {
    const renamed = renameUnit(nodes, edges, from, to);
    if (!renamed) return false;
    setNodes(renamed.nodes);
    setEdges(renamed.edges);
    return true;
  };

  const duplicate = (node: UnitNode) => {
    // A cópia leva parâmetros, não alimentações nem ligações.
    const { type, params, spec } = node.data;
    setNodes((list) => [
      ...list.map((n) => ({ ...n, selected: false })),
      {
        id: nextId(type, list),
        type: 'unit' as const,
        position: { x: node.position.x + 40, y: node.position.y + 60 },
        data: { type, params: structuredClone(params), feeds: {}, ...(spec ? { spec } : {}) },
        selected: true,
      },
    ]);
  };

  const remove = (id: string) => {
    setNodes((list) => list.filter((n) => n.id !== id));
    setEdges((list) => list.filter((e) => e.source !== id && e.target !== id));
  };

  const reset = async (node: UnitNode) => {
    try {
      const { data, error: body } = await api.GET('/api/equipment/{type_id}/example', {
        params: {
          path: { type_id: node.data.type },
          query: { n_classes: settings.apertures_um.length + 1 },
        },
      });
      if (!data) {
        setError(problem(body).message);
        return;
      }
      // Restaurar também aceita a versão atual do modelo (e do arquivo, se for do usuário).
      update(node.id, {
        ...node.data,
        params: data,
        model_version: node.data.spec?.version ?? '',
        sha256: node.data.spec?.sha256 ?? '',
      });
      setRevision((r) => r + 1);
    } catch {
      setError(OFFLINE);
    }
  };

  const calibrate = async (unit: string, water: number, pressure?: number) => {
    try {
      const { data, error: body } = await api.POST('/api/calibrate/plitt', {
        body: {
          project,
          unit,
          water_to_underflow: water,
          ...(pressure !== undefined ? { pressure_kpa: pressure } : {}),
        },
      });
      if (!data) {
        setError(problem(body).message);
        return;
      }
      setNodes((list) =>
        list.map((n) =>
          n.id === unit
            ? { ...n, data: { ...n.data, params: { ...n.data.params, ...data.params } } }
            : n,
        ),
      );
      setError('');
      setNotice(
        `Calibrado. Desvio RMS no underflow: ${format(data.rms_before_percent)} → ${format(data.rms_after_percent)} pontos %. Simule para conferir. ${data.warning}`,
      );
      setRevision((r) => r + 1);
    } catch {
      setError(OFFLINE);
    }
  };

  const importFeed = async (id: string, port: string, file: File) => {
    try {
      const { data, error: body } = await api.POST('/api/import/feed', {
        params: {
          query: {
            species: settings.species.map((s) => s.id),
            n_classes: settings.apertures_um.length + 1,
          },
        },
        body: file as unknown as string,
        bodySerializer: (raw) => raw as unknown as Blob,
        headers: { 'content-type': 'application/octet-stream' },
      });
      if (!data) {
        setError(problem(body).message);
        return;
      }
      setNodes((list) =>
        list.map((n) => {
          const feed = n.data.feeds[port];
          if (n.id !== id || !feed) return n;
          const feeds = { ...n.data.feeds, [port]: { ...feed, solids_tph: data } };
          return { ...n, data: { ...n.data, feeds } };
        }),
      );
      setError('');
      setRevision((r) => r + 1);
    } catch {
      setError(OFFLINE);
    }
  };

  const save = () => {
    download(new Blob([JSON.stringify(project, null, 2)], { type: 'application/json' }), 'json');
  };

  const add = async (type: EquipmentType) => {
    try {
      const { data, error: body } = await api.GET('/api/equipment/{type_id}/example', {
        params: {
          path: { type_id: type.type },
          query: { n_classes: settings.apertures_um.length + 1 },
        },
      });
      if (!data) {
        setError(problem(body).message);
        return;
      }
      setNodes((list) => [
        ...list,
        {
          id: nextId(type.type, list),
          type: 'unit',
          position: { x: 80 + 30 * list.length, y: 40 + 30 * list.length },
          data: { type: type.type, params: data, feeds: {}, spec: type },
        },
      ]);
    } catch {
      setError(OFFLINE);
    }
  };

  const reloadUserModels = async () => {
    try {
      const status = await api.POST('/api/user-models/reload');
      const equipment = await api.GET('/api/equipment');
      if (status.data) setUserModels(status.data);
      if (equipment.data) setTypes(equipment.data);
      setNotice('Pasta de modelos recarregada.');
    } catch {
      setError(OFFLINE);
    }
  };

  // Cada porta aceita uma única ligação.
  const isFree = (c: Connection | Edge) =>
    !edges.some(
      (e) =>
        (e.source === c.source && e.sourceHandle === c.sourceHandle) ||
        (e.target === c.target && e.targetHandle === c.targetHandle),
    );

  const selected = nodes.find((n) => n.selected);
  const update = (id: string, data: UnitData) => {
    setNodes((list) => list.map((n) => (n.id === id ? { ...n, data } : n)));
    setEdges((list) => pruneEdges(list, id, data));
  };
  const changeSettings = (next: Settings) => {
    const adapted = adaptNodesToSettings(settings, next, nodes);
    setSettings(next);
    if (adapted.nodes !== nodes) {
      setNodes(adapted.nodes);
      setRevision((r) => r + 1);
    }
    if (adapted.notice) setNotice(adapted.notice);
  };

  const unitWarnings = new Map<string, string[]>();
  if (run) {
    for (const warning of run.result.warnings) {
      const sep = warning.indexOf(': ');
      if (sep <= 0) continue;
      const uid = warning.slice(0, sep);
      const list = unitWarnings.get(uid) ?? [];
      list.push(warning.slice(sep + 2));
      unitWarnings.set(uid, list);
    }
  }
  const displayNodes = nodes.map((n) => {
    const warnings = unitWarnings.get(n.id);
    return warnings ? { ...n, data: { ...n.data, warnings } } : n;
  });
  const streamBySource = new Map(
    (run?.result.streams ?? []).map((s) => [`${s.source.unit}.${s.source.port}`, s]),
  );
  const displayEdges = edges.map((e) => {
    if (!showEdgeLabels || !run) return e;
    const stream = streamBySource.get(`${e.source}.${e.sourceHandle ?? ''}`);
    if (!stream) return e;
    return {
      ...e,
      label: edgeLabel(stream, sizeUnit),
      labelStyle: { fill: '#e6e8ea', fontSize: 10, fontWeight: 500 },
      labelBgStyle: { fill: '#282b2e', fillOpacity: 0.92, stroke: '#55595e' },
      labelBgPadding: [4, 2] as [number, number],
      labelBgBorderRadius: 3,
    };
  });

  return (
    <div className="app">
      <header>
        <h1>CoreMiner Sim</h1>
        <div role="tablist" aria-label="Modo de trabalho" className="tabs">
          {TABS.map(([id, name], i) => (
            <button
              key={id}
              type="button"
              role="tab"
              id={`aba-${id}`}
              aria-selected={tab === id}
              aria-controls={`painel-${id}`}
              tabIndex={tab === id ? 0 : -1}
              onClick={() => {
                setTab(id);
              }}
              onKeyDown={(event) => {
                const moves: Record<string, number> = {
                  ArrowRight: i + 1,
                  ArrowLeft: i - 1 + TABS.length,
                  Home: 0,
                  End: TABS.length - 1,
                };
                const to = moves[event.key];
                if (to === undefined) return;
                event.preventDefault();
                const [next] = TABS[to % TABS.length] ?? TABS[0];
                setTab(next);
                document.getElementById(`aba-${next}`)?.focus();
              }}
            >
              {name}
            </button>
          ))}
        </div>
        <div className="toolbar" hidden={tab !== 'sim'}>
          <span>{settings.name}</span>
          <button type="button" className="primary" disabled={busy} onClick={() => void simulate()}>
            <Play aria-hidden size={16} /> {busy ? 'Calculando…' : 'Simular'}
          </button>
          <button
            type="button"
            onClick={() => {
              step(history.undo);
            }}
          >
            Desfazer
          </button>
          <button
            type="button"
            onClick={() => {
              step(history.redo);
            }}
          >
            Refazer
          </button>
          <button type="button" onClick={() => fileInput.current?.click()}>
            <FolderOpen aria-hidden size={16} /> Abrir
          </button>
          <button type="button" onClick={save}>
            <Save aria-hidden size={16} /> Salvar
          </button>
          <button type="button" onClick={() => void downloadTemplate()}>
            Planilha-modelo
          </button>
          <button type="button" onClick={() => sheetInput.current?.click()}>
            Importar dados
          </button>
          <button type="button" onClick={() => mapInput.current?.click()}>
            Minha planilha
          </button>
          <button type="button" onClick={() => void exportAs('xlsx')}>
            Excel
          </button>
          <button type="button" onClick={() => void exportAs('csv')}>
            CSV
          </button>
          <button
            type="button"
            aria-pressed={showEdgeLabels}
            onClick={() => {
              setShowEdgeLabels((v) => !v);
            }}
          >
            {showEdgeLabels ? 'Ocultar etiquetas' : 'Mostrar etiquetas'}
          </button>
          <select
            aria-label="Abrir exemplo"
            value=""
            onChange={(event) => {
              void loadExample(event.target.value as ExampleKind);
            }}
          >
            <option value="" disabled>
              Abrir exemplo…
            </option>
            <option value="grinding">Moagem</option>
            <option value="iron_ore">Minério de ferro</option>
            <option value="pelletizing">Pelotamento</option>
          </select>
          <input
            ref={fileInput}
            type="file"
            accept=".json,application/json"
            hidden
            aria-label="Arquivo de projeto"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void open(file);
              event.target.value = '';
            }}
          />
          <input
            ref={sheetInput}
            type="file"
            accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            hidden
            aria-label="Planilha preenchida"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void previewImport(file);
              event.target.value = '';
            }}
          />
          <input
            ref={mapInput}
            type="file"
            accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            hidden
            aria-label="Planilha do laboratório"
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void fileToBase64(file).then((b) => inspectSheet(b));
              event.target.value = '';
            }}
          />
        </div>
      </header>
      <section
        role="tabpanel"
        id="painel-design"
        aria-labelledby="aba-design"
        className="design-panel"
        hidden={tab !== 'design'}
      >
        <DesignStudio
          onOpen={(designed) => {
            show(designed);
            setTab('sim');
          }}
        />
      </section>
      <section
        role="tabpanel"
        id="painel-plant"
        aria-labelledby="aba-plant"
        className="design-panel"
        hidden={tab !== 'plant'}
      >
        <PlantStudio project={project} />
      </section>
      <section
        role="tabpanel"
        id="painel-vplant"
        aria-labelledby="aba-vplant"
        className="design-panel"
        hidden={tab !== 'vplant'}
      >
        <VirtualPlant project={project} />
      </section>
      <div
        role="tabpanel"
        id="painel-sim"
        aria-labelledby="aba-sim"
        className="sim-panel"
        hidden={tab !== 'sim'}
      >
        <nav aria-label="Equipamentos">
          <h2>Equipamentos</h2>
          {templates.length > 0 && (
            <section>
              <h3>Meus equipamentos</h3>
              {templates.map((template) => (
                <div key={template.name} className="template">
                  <button
                    type="button"
                    onClick={() => {
                      addTemplate(template);
                    }}
                  >
                    <EquipmentIcon
                      type={template.type}
                      icon={template.appearance?.icon}
                      color={template.appearance?.color}
                    />
                    <span>{template.name}</span>
                  </button>
                  <button
                    type="button"
                    aria-label={`Remover ${template.name}`}
                    onClick={() => {
                      keepTemplates(templates.filter((t) => t.name !== template.name));
                    }}
                  >
                    ×
                  </button>
                </div>
              ))}
            </section>
          )}
          {grouped(types).map(([title, list]) => (
            <section key={title}>
              <h3>{title}</h3>
              {list.map((type) => (
                <button key={type.type} type="button" onClick={() => void add(type)}>
                  <EquipmentIcon type={type.type} />
                  <span>{type.name}</span>
                </button>
              ))}
            </section>
          ))}
          {userModels?.folder && (
            <details>
              <summary>
                Como criar meus modelos
                {userModels.errors.length > 0 && ` (${String(userModels.errors.length)} com erro)`}
              </summary>
              <p>
                Copie ou edite arquivos .py em {userModels.folder} e clique em recarregar. O arquivo
                é código com acesso ao computador: use só os de origem confiável.
              </p>
              <button type="button" onClick={() => void reloadUserModels()}>
                Recarregar modelos
              </button>
              {userModels.errors.map((e) => (
                <p key={e.file} className="warning">
                  {e.message}
                </p>
              ))}
            </details>
          )}
          <p>Ligue as portas arrastando. Delete ou Backspace remove a seleção.</p>
        </nav>
        <main aria-label="Fluxograma">
          <ReactFlow
            key={canvas}
            className="dark"
            nodes={displayNodes}
            edges={displayEdges}
            nodeTypes={nodeTypes}
            defaultEdgeOptions={edgeOptions}
            onNodesChange={(changes) => {
              onNodesChange(changes);
            }}
            onEdgesChange={(changes) => {
              onEdgesChange(changes);
            }}
            isValidConnection={isFree}
            onConnect={(c) => {
              if (isFree(c) && c.sourceHandle && c.targetHandle) {
                const edge = edgeBetween(c.source, c.sourceHandle, c.target, c.targetHandle);
                setEdges((list) => [...list, edge]);
              }
            }}
            deleteKeyCode={['Delete', 'Backspace']}
            fitView
          >
            <Background />
            <Controls />
          </ReactFlow>
        </main>
        <aside aria-label="Propriedades" key={`${String(revision)}:${selected?.id ?? ''}`}>
          {selected ? (
            <UnitInspector
              node={selected}
              connectedPorts={
                new Set(
                  edges.filter((e) => e.target === selected.id).map((e) => e.targetHandle ?? ''),
                )
              }
              apertures={settings.apertures_um}
              unit={sizeUnit}
              species={settings.species.map((s) => s.id)}
              onChange={(data) => {
                update(selected.id, data);
              }}
              onImport={(port, file) => void importFeed(selected.id, port, file)}
              onCalibrate={(water, pressure) => void calibrate(selected.id, water, pressure)}
              onRename={(id) => rename(selected.id, id)}
              onDuplicate={() => {
                duplicate(selected);
              }}
              onDelete={() => {
                remove(selected.id);
              }}
              onReset={() => void reset(selected)}
              onSaveTemplate={(name) => {
                const { type, params, appearance } = selected.data;
                keepTemplates([
                  ...templates.filter((t) => t.name !== name),
                  { name, type, params, appearance },
                ]);
                setNotice(`"${name}" guardado em Meus equipamentos (neste navegador).`);
              }}
            />
          ) : (
            <ProjectSettings settings={settings} unit={sizeUnit} onChange={changeSettings} />
          )}
        </aside>
        <section className="results" aria-label="Resultados">
          {error && (
            <p role="alert" className="error">
              <CircleAlert aria-hidden size={16} /> {error}
            </p>
          )}
          {notice && <p role="status">{notice}</p>}
          {mapSource && (
            <MappingDialog
              key={mapSource.view.sheet}
              project={project}
              view={mapSource.view}
              error={error}
              onSheet={(sheet) => void inspectSheet(mapSource.base64, sheet)}
              onPreview={(m) => void previewMapped(m)}
              onCancel={() => {
                setMapSource(null);
                setError('');
              }}
            />
          )}
          {pendingImport && (
            <ImportDialog
              preview={pendingImport}
              nodes={nodes}
              onConfirm={confirmImport}
              onCancel={() => {
                setPendingImport(null);
              }}
            />
          )}
          {run ? (
            <Results
              result={run.result}
              apertures={settings.apertures_um}
              unit={sizeUnit}
              species={settings.species.map((s) => s.id)}
              stale={run.key !== physics(project)}
              measured={Object.fromEntries(
                project.measurements.map((m) => [
                  `${m.source.unit} · ${m.source.port}`,
                  m.passing_percent,
                ]),
              )}
              scenarios={scenarios}
              onKeep={() => {
                setScenarios((list) => [
                  ...list,
                  { name: `cenário ${String(list.length + 1)}`, streams: run.result.streams },
                ]);
              }}
              onClear={() => {
                setScenarios([]);
              }}
            />
          ) : (
            !error && <p>Clique em “Simular” para ver as correntes.</p>
          )}
        </section>
      </div>
    </div>
  );
}
