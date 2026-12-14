// Consolida o inventário de mídias: node tools/inventario.mjs
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { ROOT } from './lib.mjs';
const probe = (f) => JSON.parse(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'stream=codec_name,width,height,r_frame_rate:format=duration', '-of', 'json', f]).toString());
const out = [];
for (const id of fs.readdirSync(path.join(ROOT, 'midia'))) {
  const d = path.join(ROOT, 'midia', id);
  out.push(...JSON.parse(fs.readFileSync(path.join(d, 'manifesto.json'), 'utf8')));
  const pr = probe(path.join(d, 'video.mp4')); const v = pr.streams.find((s) => s.width);
  const tl = JSON.parse(fs.readFileSync(path.join(ROOT, 'originais', id, 'timeline.json'), 'utf8'));
  out.push({ arquivo: 'video.mp4', aula: id, passo: 'vídeo completo da aula', resolucao: `${v.width}x${v.height}`, fps: v.r_frame_rate, codec: 'H.264 + AAC', duracao_s: +(+pr.format.duration).toFixed(1), origem: 'gravação de tela do app em execução (Playwright, Chromium headless, vídeo nativo a 25 fps, recodificado a 30 fps) + narração sintética', narracao: 'ElevenLabs, voz "Scheila - Serious and Direct", modelo eleven_multilingual_v2', original: `originais/${id}/video/${tl.raw}`, direitos: 'imagem: material próprio do projeto; voz sintética: licença da conta ElevenLabs do dono (confirmar termos para uso público)' });
  out.push({ arquivo: 'legendas.vtt', aula: id, passo: 'legendas WebVTT', origem: 'texto do roteiro com tempos derivados da duração real de cada trecho narrado', direitos: 'material próprio' });
  out.push({ arquivo: 'capa.webp', aula: id, passo: 'capa do vídeo', origem: 'quadro extraído do próprio vídeo', direitos: 'material próprio' });
}
for (const f of fs.readdirSync(path.join(ROOT, 'projetos'))) out.push({ arquivo: `projetos/${f}`, aula: f.slice(0, 2), passo: 'projeto de exercício', origem: 'gerado pela própria interface (Salvar) e reaberto e simulado em tools/verificar-02.mjs', direitos: 'material próprio' });
fs.writeFileSync(path.join(ROOT, 'inventario-midias.json'), JSON.stringify(out, null, 2));
console.log(out.length, 'itens');
