import { chromium } from 'file:///D:/Repos/lemo-opuscar/node_modules/playwright-core/index.mjs';
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
await p.goto('http://127.0.0.1:5173/');
await p.waitForTimeout(1500);
await p.screenshot({ path: process.argv[2] });
await b.close();
