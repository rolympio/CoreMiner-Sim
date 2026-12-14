import { session } from './lib.mjs';
import fs from 'node:fs';
fs.mkdirSync(new URL('../fonte/roteiros', import.meta.url), { recursive: true });
fs.writeFileSync(new URL('../fonte/roteiros/teste.json', import.meta.url), '[]');
const s = await session('teste');
await s.click(s.page.getByRole('button', { name: 'Simular' }));
await s.move(900, 400, 900);
await new Promise(r => setTimeout(r, 1500));
console.log(await s.finish());
