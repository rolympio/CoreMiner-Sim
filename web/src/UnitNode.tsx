import { Handle, type NodeProps, Position } from '@xyflow/react';
import { EquipmentIcon } from './icons';
import type { UnitNode } from './model';

export function UnitNodeView({ id, data, selected }: NodeProps<UnitNode>) {
  const ports = (names: string[], type: 'source' | 'target') =>
    names.map((port) => (
      <div key={port} className={`port port-${type}`}>
        <Handle
          type={type}
          id={port}
          position={type === 'target' ? Position.Left : Position.Right}
        />
        <span>
          {port}
          {type === 'target' && data.feeds[port] ? ' ⇐ alim.' : ''}
        </span>
      </div>
    ));
  return (
    <div className="unit" data-selected={selected} data-failed={data.failed ?? false}>
      <EquipmentIcon type={data.type} size={40} />
      <strong>{id}</strong>
      <small>{data.spec?.name ?? `não instalado: ${data.type}`}</small>
      {ports(data.spec?.inputs ?? [], 'target')}
      {ports(data.spec?.outputs ?? [], 'source')}
    </div>
  );
}
