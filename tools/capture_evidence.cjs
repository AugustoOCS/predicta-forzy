/* Real local browser captures; requires run_evidence_demo.py and npm run dev. */
const { chromium } = require('../frontend/node_modules/playwright');
const fs = require('node:fs');
const path = require('node:path');
let privatePassword = '';

(async () => {
  const out = path.resolve(__dirname, process.env.EVIDENCE_OUT || '../docs/evidence/screenshots');
  const frontend = process.env.EVIDENCE_FRONTEND || 'http://127.0.0.1:3000';
  const api = process.env.EVIDENCE_API || 'http://127.0.0.1:8000';
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ channel: 'msedge', headless: true,
    args: ['--host-resolver-rules=MAP localhost 127.0.0.1'] });
  const credentials = JSON.parse(fs.readFileSync(path.resolve(__dirname, process.env.EVIDENCE_CREDENTIALS || '../tmp/evidence-credentials.json'), 'utf8'));
  privatePassword = credentials.password;
  const loginContext = await browser.newContext();
  const loginPage = await loginContext.newPage();
  await loginPage.goto(frontend + '/login');
  await loginPage.getByRole('button', { name: 'Entrar', exact: true }).click();
  await loginPage.getByText('Informe o usuário', { exact: true }).waitFor();
  await loginPage.getByText('Informe a senha', { exact: true }).waitFor();
  await loginPage.getByLabel('Usuário', { exact: true }).fill(credentials.username);
  await loginPage.getByLabel('Senha', { exact: true }).fill(credentials.password);
  await loginPage.getByRole('button', { name: 'Entrar', exact: true }).click();
  await loginPage.waitForURL('**/overview');
  await loginContext.close();
  const context = await browser.newContext({ viewport: { width: 1440, height: 1080 }, deviceScaleFactor: 1 });
  const login = await context.request.post(api + '/api/v1/auth/login', {
    data: credentials,
  });
  if (!login.ok()) throw new Error(`Fixture login: ${login.status()}`);
  const auth = await login.json();
  await context.addInitScript((auth) => localStorage.setItem('predicta-auth', JSON.stringify({
    state: { token: auth.access_token, username: auth.username, role: auth.role }, version: 0,
  })), auth);
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push({ type: 'pageerror', message: error.message }));
  page.on('response', response => {
    if (response.status() >= 400) errors.push({ type: 'http', status: response.status(), url: response.url() });
  });
  const captures = [];
  for (const [route, name] of [['/chat', 'chat'], ['/volt', 'volt'], ['/volt', 'volt-history'], ['/models', 'models'], ['/asset/MTR-F01', 'asset-MTR-F01']]) {
    if (process.env.EVIDENCE_ONLY && name !== process.env.EVIDENCE_ONLY) continue;
    await page.goto(frontend + route, { waitUntil: 'networkidle', timeout: 120000 });
    await page.waitForTimeout(3000);
    if (route === '/chat' || route === '/volt') {
      const messages = name === 'volt-history'
        ? ['Qual o histórico de manutenção do MTR-F01?']
        : route === '/chat'
        ? ['MTR-F01', 'O que causa desgaste de rolamento?']
        : ['MTR-F01 está com vibração elevada', 'Quero um técnico'];
      for (const message of messages) {
        await page.getByPlaceholder('Código do ativo, sintoma ou uma pergunta técnica...').fill(message);
        const reply = page.waitForResponse(response => response.url().includes('/volt/message') && response.request().method() === 'POST', { timeout: 60000 });
        await page.getByRole('button', { name: 'Enviar', exact: true }).click();
        await reply;
        await page.waitForTimeout(1000);
      }
      if (route === '/chat') {
        await page.getByText(/Fontes \(\d+\) — base técnica/).click();
        await page.locator('details').last().scrollIntoViewIfNeeded();
      }
    }
    if (route === '/asset/MTR-F01') {
      await page.getByText('Sem telemetria recente', { exact: true }).waitFor().catch(async error => {
        console.error(JSON.stringify({errors, text: await page.locator('body').innerText()}));
        throw error;
      });
      if (await page.getByText('Nenhuma ação necessária', { exact: true }).count()) {
        throw new Error('Stale telemetry incorrectly reported as healthy');
      }
    }
    await page.screenshot({ path: path.join(out, name + '.png'), fullPage: true });
    if (route === '/chat' || route === '/volt') {
      await page.locator('main').screenshot({ path: path.join(out, name + '-main.png') });
    }
    captures.push({ route, finalUrl: page.url(), file: name + '.png', title: await page.title(), text: (await page.locator('body').innerText()).slice(0, 12000) });
  }
  fs.writeFileSync(path.join(out, 'capture-results.json'), JSON.stringify({ capturedAt: new Date().toISOString(), loginValidation: 'Empty username/password rejected; provisioned account logged in through UI', fixture: process.env.EVIDENCE_DESCRIPTION || 'Ephemeral SQLite, official seed and original CSV timestamps. No external LLM.', captures, errors }, null, 2));
  await browser.close();
  console.log(JSON.stringify({ captures: captures.map(({route,file}) => ({route,file})), errors }, null, 2));
})().catch(error => { console.error(privatePassword ? String(error).split(privatePassword).join('[REDACTED]') : String(error)); process.exit(1); });
