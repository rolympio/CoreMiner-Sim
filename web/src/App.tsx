import { Background, Controls, ReactFlow } from '@xyflow/react';
import { CircleAlert, CircleCheck, LoaderCircle } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from './api/client';

type Status = { state: 'loading' } | { state: 'ok'; version: string } | { state: 'error' };

export function App() {
  const [status, setStatus] = useState<Status>({ state: 'loading' });

  useEffect(() => {
    api
      .GET('/api/health')
      .then(({ data }) => {
        setStatus(data ? { state: 'ok', version: data.version } : { state: 'error' });
      })
      .catch(() => {
        setStatus({ state: 'error' });
      });
  }, []);

  const Icon = { loading: LoaderCircle, ok: CircleCheck, error: CircleAlert }[status.state];

  return (
    <div className="app">
      <header>
        <h1>CoreMiner Sim</h1>
        <p className="status" role="status" data-state={status.state}>
          <Icon aria-hidden size={16} />
          {status.state === 'loading' && 'Conectando ao núcleo…'}
          {status.state === 'ok' && `Núcleo ${status.version} conectado`}
          {status.state === 'error' && 'Núcleo indisponível'}
        </p>
      </header>
      <main aria-label="Fluxograma">
        <ReactFlow className="dark" defaultNodes={[]} defaultEdges={[]}>
          <Background />
          <Controls />
        </ReactFlow>
      </main>
    </div>
  );
}
