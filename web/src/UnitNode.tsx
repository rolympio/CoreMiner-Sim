import { Handle, type NodeProps, Position, useUpdateNodeInternals } from '@xyflow/react';
import { useEffect } from 'react';
import { EquipmentIcon } from './icons';
import { portsOf, type UnitNode } from './model';

export function UnitNodeView({ id, data, selected }: NodeProps<UnitNode>) {
  const { inputs, outputs } = portsOf(data);
  const flipped = data.appearance?.flipped ?? false;
  const color = data.appearance?.color;
  const update = useUpdateNodeInternals();
  const layout = `${inputs.join()}|${outputs.join()}|${String(flipped)}`;
  useEffect(() => {
    update(id); // o React Flow precisa remedir quando as portas mudam
  }, [id, layout, update]);

  const ports = (names: string[], type: 'source' | 'target') => {
    const left = (type === 'target') !== flipped;
    return names.map((port) => (
      <div key={`${type} ${port}`} className={left ? 'port port-left' : 'port port-right'}>
        <Handle type={type} id={port} position={left ? Position.Left : Position.Right} />
        <span>
          {port}
          {type === 'target' && data.feeds[port] ? ' ⇐ alim.' : ''}
        </span>
      </div>
    ));
  };
  const warnings = data.warnings ?? [];
  const hasWarning = warnings.length > 0;
  return (
    <div
      className="unit"
      data-selected={selected}
      data-failed={data.failed ?? false}
      data-warning={hasWarning}
      title={hasWarning ? warnings.join('\n') : undefined}
      style={color ? { borderTop: `3px solid ${color}` } : undefined}
    >
      <EquipmentIcon type={data.type} size={40} icon={data.appearance?.icon} color={color} />
      <strong>{id}</strong>
      <small>{data.spec?.name ?? `não instalado: ${data.type}`}</small>
      {hasWarning && (
        <span
          className="unit-warning"
          role="status"
          aria-label={`${String(warnings.length)} aviso(s)`}
        >
          ⚠ {warnings.length}
        </span>
      )}
      {ports(inputs, 'target')}
      {ports(outputs, 'source')}
    </div>
  );
}
