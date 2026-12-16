// Monta MP4 (H.264/AAC), WebVTT, capa e WebP a partir da gravação. Uso: node tools/montar.mjs 02
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, SFX, audioDuration } from './lib.mjs';

const lesson = process.argv[2];
const dir = path.join(ROOT, 'originais', lesson + SFX);
const out = path.join(ROOT, 'midia' + SFX, lesson);
fs.mkdirSync(out, { recursive: true });
const tl = JSON.parse(fs.readFileSync(path.join(dir, 'timeline.json'), 'utf8'));
const raw = path.join(dir, 'video', tl.raw);
const says = tl.timeline.filter((e) => e.kind === 'say');
const ff = (args) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...args], { stdio: 'inherit' });

// 1) vídeo + áudio posicionado pelos instantes reais de cada trecho
const inputs = ['-i', raw];
const filters = [];
says.forEach((s, i) => {
  inputs.push('-i', path.join(dir, 'audio', `${s.id}.mp3`));
  const ms = Math.round(s.t0 * 1000);
  filters.push(`[${i + 1}:a]adelay=${ms}|${ms},aresample=48000[a${i}]`);
});
filters.push(`${says.map((_, i) => `[a${i}]`).join('')}amix=inputs=${says.length}:normalize=0:dropout_transition=0[a]`);
ff([...inputs, '-filter_complex', filters.join(';'), '-map', '0:v', '-map', '[a]',
  '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-profile:v', 'high',
  '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', path.join(out, 'video.mp4')]);

// 2) WebVTT: frases do roteiro, tempo proporcional ao número de caracteres dentro de cada trecho narrado
const stamp = (t) => { const h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), s = (t % 60).toFixed(3).padStart(6, '0'); return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${s}`; };
let vtt = 'WEBVTT\n\n';
const chapters = [];
for (const s of says) {
  const dur = audioDuration(path.join(dir, 'audio', `${s.id}.mp3`));
  const sentences = s.text.match(/[^.:!?]+[.:!?]+|[^.:!?]+$/g).map((x) => x.trim());
  const total = sentences.reduce((n, x) => n + x.length, 0);
  let t = s.t0;
  for (const x of sentences) {
    const d = (dur * x.length) / total;
    vtt += `${stamp(t)} --> ${stamp(t + d)}\n${x}\n\n`;
    t += d;
  }
  chapters.push({ id: s.id, t0: s.t0, t1: s.t0 + dur, text: s.text });
}
fs.writeFileSync(path.join(out, 'legendas.vtt'), vtt);

// 3) capa (quadro do resultado) e capturas em WebP
const shots = tl.timeline.filter((e) => e.kind === 'shot');
const coverShot = shots.find((s) => /resultado/.test(s.name)) ?? shots.at(-1);
ff(['-ss', String(coverShot.t), '-i', path.join(out, 'video.mp4'), '-frames:v', '1', '-q:v', '82', path.join(out, 'capa.webp')]);
const manifest = [];
for (const s of shots) {
  const png = path.join(dir, 'capturas', `${s.name}.png`);
  ff(['-i', png, '-c:v', 'libwebp', '-quality', '86', path.join(out, `${s.name}.webp`)]);
  manifest.push({ arquivo: `${s.name}.webp`, original: `originais/${lesson}/capturas/${s.name}.png`, aula: lesson, passo: s.label, instante_s: +s.t.toFixed(2), resolucao: '1920x1080', origem: 'captura de tela do app em execução (Playwright, Chromium headless, perfil limpo)', direitos: 'material próprio do projeto CoreMiner-Sim' });
}
fs.writeFileSync(path.join(out, 'capitulos.json'), JSON.stringify({ lesson, duration: tl.duration, chapters, shots: shots.map(({ name, label, t }) => ({ name, label, t })) }, null, 2));
fs.writeFileSync(path.join(out, 'manifesto.json'), JSON.stringify(manifest, null, 2));
console.log('ok', says.length, 'trechos,', shots.length, 'capturas');
