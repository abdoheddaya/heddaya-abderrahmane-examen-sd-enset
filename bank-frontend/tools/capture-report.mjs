import { chromium } from '@playwright/test';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { execFileSync } from 'node:child_process';

const root = resolve('..');
const evidence = resolve(root, 'docs/evidence/audit');
const screenshots = resolve(root, 'docs/screenshots/audit');
mkdirSync(screenshots, { recursive: true });
const audit = JSON.parse(readFileSync(resolve(evidence, 'execution.json'), 'utf8'));
const manifest = [];
const escape = value => String(value).replace(/[&<>"']/g, char => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
const json = value => escape(JSON.stringify(value, null, 2));
const css = `
  *{box-sizing:border-box}body{margin:0;padding:30px;background:white;color:#151515;font:22px/1.4 Arial,sans-serif}
  h1{font-size:30px;margin:0 0 10px}h2{font-size:25px;margin:0}small{font-size:18px;color:#555}
  .card{border:1px solid #999;margin-top:22px;padding:20px}.line{display:flex;justify-content:space-between;gap:20px}
  .url{font:18px/1.5 Consolas,monospace;overflow-wrap:anywhere;margin:10px 0}
  .grid{display:grid;grid-template-columns:1fr 1fr;gap:24px}pre{font:22px/1.4 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;margin:10px 0}
  .status{font-weight:bold;font-size:24px}.label{font-size:18px;border-bottom:1px solid #ddd;padding-bottom:7px}
  table{width:100%;border-collapse:collapse;margin-top:20px}th,td{border:1px solid #aaa;text-align:left;padding:12px;vertical-align:top;overflow-wrap:anywhere;font-size:21px}
  th{background:#f4f4f4}.answer{font:22px/1.5 Arial,sans-serif}a{color:#151515}.muted{color:#555}
`;
function pageHtml(title, body, source) {
  return `<!doctype html><html lang="fr"><meta charset="utf-8"><title>${escape(title)}</title><style>${css}</style>
    <h1>${escape(title)}</h1><small>Restitution générée le ${escape(new Date().toISOString())}</small>
    <p><small>${escape(source)}</small></p>${body}</html>`;
}
function record(id) {
  const item = audit.records.find(value => value.id === id);
  if (!item) throw new Error('Preuve manquante : ' + id);
  return item;
}
function card(item) {
  return `<section class="card"><div class="line"><h2>${escape(item.id)}</h2><span class="status">HTTP ${item.status}</span></div>
    <div class="url">${escape(item.method)} ${escape(item.url)}</div>
    <small>${item.authenticated ? 'Authorization : Bearer [masqué]' : 'Sans authentification'} · ${item.elapsedMs} ms · ${escape(item.date)}</small>
    <div class="grid"><div><p class="label">Corps de la requête</p><pre>${item.request === null ? 'Aucun corps (GET)' : json(item.request)}</pre></div>
    <div><p class="label">Réponse effectivement reçue</p><pre>${json(item.response)}</pre></div></div></section>`;
}

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1250, height: 900 }, deviceScaleFactor: 1.5 });
async function capture(name, title, body, source) {
  const html = resolve(evidence, name + '.html');
  writeFileSync(html, pageHtml(title, body, source));
  await page.goto(pathToFileURL(html).href);
  if (name === 'config-server') {
    await page.locator('body').screenshot({ path: resolve(screenshots, name + '.png') });
  } else {
    await page.screenshot({ path: resolve(screenshots, name + '.png'), fullPage: true });
  }
  manifest.push({ file: name + '.png', type: 'rendered-evidence', title, source, note: 'Capture d’une page de preuve générée à partir des résultats réellement collectés, pas du terminal ni de GitHub Web.' });
  console.log('CAPTURE', name);
}

for (const [name, title, ids] of [
  ['api-rib', 'Tests métier — validation du RIB', ['rib-valid', 'rib-invalid']],
  ['api-amount', 'Tests métier — seuil du montant', ['amount-100', 'amount-over-100']],
  ['api-balance-execution', 'Tests métier — solde et exécution', ['balance-insufficient', 'pending-executed']],
  ['api-final-state', 'Test métier — état final immuable', ['executed-canceled', audit.records.find(item => item.id.startsWith('transfer-unchanged-')).id]],
  ['gateway', 'Vérification du routage par la Gateway', [audit.records.find(item => item.id.startsWith('beneficiary-projection-')).id, 'backend-direct']],
  ['security', 'Contrôles de sécurité réellement exécutés', ['anonymous', 'foreign-owner', 'invalid-signature']]
]) {
  await capture(name, title, ids.map(id => card(record(id))).join(''),
    'Requêtes HTTP réellement exécutées. Détail intégral : docs/evidence/audit/execution.json. Aucun jeton n’est enregistré.');
}

const config = record('config-server');
let properties = '';
for (const source of config.response.propertySources) {
  for (const [key, value] of Object.entries(source.source)) {
    properties += `<tr><td>${escape(source.name)}</td><td>${escape(key)}</td><td>${escape(value)}</td></tr>`;
  }
}
await capture('config-server', 'Configuration retournée par Config Server',
  `<section class="card"><div class="url">GET ${escape(config.url)}</div><b>HTTP ${config.status}</b>
  <p>Application : ${escape(config.response.name)} — Profil : ${escape(config.response.profiles.join(', '))}</p>
  <table><tr><th>Source</th><th>Propriété</th><th>Valeur reçue</th></tr>${properties}</table></section>`,
  'Tableau construit à partir des propertySources de la réponse réelle. JSON intégral joint dans execution.json.');

const raw = execFileSync('docker', ['compose', 'ps', '-a', '--format', 'json'], { cwd: root, encoding: 'utf8' });
let containers;
try { containers = JSON.parse(raw); } catch { containers = raw.trim().split(/\r?\n/).map(line => JSON.parse(line)); }
if (!Array.isArray(containers)) containers = [containers];
writeFileSync(resolve(evidence, 'docker-status.json'), JSON.stringify({ date: new Date().toISOString(), command: 'docker compose ps -a --format json', containers }, null, 2));
await capture('docker', 'Services Docker — état réellement observé',
  `<table><tr><th>Service</th><th>État</th><th>Ports locaux</th></tr>${containers.map(item =>
    `<tr><td>${escape(item.Service)}</td><td>${escape(item.Status)}</td><td>${escape(item.Ports ?? '')}</td></tr>`).join('')}</table>`,
  'Source : commande docker compose ps -a --format json. Tableau de restitution ; ce n’est pas une capture d’un terminal.');

if (audit.githubActions) {
  const run = audit.githubActions;
  await capture('github-actions', 'GitHub Actions — résultat du pipeline',
    `<div class="card"><p>Exécution : ${run.id} — Événement : ${escape(run.event)}</p>
    <div class="url">${escape(run.url)}</div><div class="url">Commit : ${escape(run.headSha)}</div>
    <p><b>Statut : ${escape(run.status)} — Conclusion : ${escape(run.conclusion)}</b></p>
    <table><tr><th>Job</th><th>Statut</th><th>Conclusion observée</th></tr>${run.jobs.map(job =>
      `<tr><td>${escape(job.name)}</td><td>${escape(job.status)}</td><td>${escape(job.conclusion)}</td></tr>`).join('')}</table></div>`,
    'Restitution de l’API GitHub Actions authentifiée, collectée le ' + run.collectedAt + '. Ce n’est pas une capture de l’interface Web GitHub.');
}

const assistant = audit.records.find(item => item.id === 'assistant-mcp');
if (assistant) {
  await capture('assistant-mcp', 'Assistant Ollama — outil MCP effectivement utilisé',
    `<section class="card"><div class="url">${escape(assistant.method)} ${escape(assistant.url)}</div>
    <b>HTTP ${assistant.status}</b><p>Question : ${escape(assistant.request.message)}</p>
    <p><b>Outils renvoyés par le backend : ${escape(assistant.response.tools ?? 'aucun')}</b></p>
    <pre class="answer">${escape(assistant.response.answer ?? JSON.stringify(assistant.response))}</pre></section>`,
    'Réponse réelle du service chat-bot-service via la Gateway. Le champ tools est alimenté après les appels MCP exécutés par le backend.');
}

const eureka = record('eureka');
const eurekaUrl = new URL(eureka.url).origin;
await page.goto(eurekaUrl, { waitUntil: 'networkidle' });
const table = page.locator('table').filter({ hasText: 'BENEFICIARY-SERVICE' }).first();
await table.waitFor({ state: 'visible' });
await table.screenshot({ path: resolve(screenshots, 'eureka.png') });
manifest.push({ file: 'eureka.png', type: 'native-web-page', title: 'Instances enregistrées dans Eureka', source: eurekaUrl });
await page.screenshot({ path: resolve(screenshots, 'eureka-full.png'), fullPage: true });
writeFileSync(resolve(evidence, 'screenshots.json'), JSON.stringify({ date: new Date().toISOString(), screenshots: manifest }, null, 2));
await browser.close();
console.log('Saved', manifest.length, 'evidence captures.');
