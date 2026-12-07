import { test, expect } from '@playwright/test';
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

test('Capture des résultats Surefire réellement exécutés', async ({ page }) => {
  mkdirSync('../docs/screenshots', { recursive: true });
  await page.goto(pathToFileURL(resolve('../docs/evidence/tests.html')).href);
  await expect(page.getByRole('heading', { name: 'Tests Maven — résultats Surefire' })).toBeVisible();
  await page.screenshot({ path: '../docs/screenshots/00-tests-maven.png', fullPage: true });
});

test('Connexion, bénéficiaire, virement et historique Axon', async ({ page }) => {
  const description = 'Démonstration Angular ' + Date.now();
  const password = process.env['BANK_DEMO_PASSWORD'];
  if (!password) throw new Error('BANK_DEMO_PASSWORD requis');
  mkdirSync('../docs/screenshots', { recursive: true });
  page.on('dialog', dialog => void dialog.accept());
  await page.goto('/');
  await page.locator('#username').fill('demo');
  await page.locator('#password').fill(password);
  await page.locator('#kc-login').click();
  await expect(page.getByRole('heading', { name: 'Espace bancaire', exact: true })).toBeVisible();
  await page.getByRole('button', { name: '+ Ajouter un bénéficiaire' }).click();
  await page.getByLabel('Nom', { exact: true }).fill('Bennani');
  await page.getByLabel('Prénom', { exact: true }).fill('Salma');
  await page.getByLabel('RIB', { exact: true }).fill('987654321098765432109876');
  await page.getByRole('button', { name: 'Enregistrer', exact: true }).click();
  await expect(page.getByRole('dialog')).not.toBeVisible({ timeout: 30000 });
  await expect(page.getByRole('cell', { name: /Salma Bennani/ }).first()).toBeVisible({ timeout: 30000 });
  await page.screenshot({ path: '../docs/screenshots/01-beneficiaires.png', fullPage: true });
  await page.getByRole('navigation').getByRole('button', { name: /Virements/ }).click();
  await page.getByRole('button', { name: '+ Nouveau virement' }).click();
  await page.getByRole('combobox', { name: 'Bénéficiaire', exact: true }).selectOption({ label: 'Salma Bennani' });
  await page.getByLabel('RIB débité').fill('123456789012345678901234');
  await page.getByLabel('Montant (DH)').fill('1500');
  await page.getByLabel('Description', { exact: true }).fill(description);
  await page.getByRole('button', { name: 'Créer le virement' }).click();
  await expect(page.getByRole('dialog')).not.toBeVisible({ timeout: 30000 });
  const row = page.getByRole('row').filter({ hasText: description });
  await expect(row).toContainText('PENDING', { timeout: 30000 });
  await page.screenshot({ path: '../docs/screenshots/02-virement-pending.png', fullPage: true });
  await row.getByRole('button', { name: 'Exécuter', exact: true }).click();
  await expect(row).toContainText('EXECUTED', { timeout: 30000 });
  await row.getByRole('button', { name: 'Événements', exact: true }).click();
  await expect(page.getByRole('dialog')).toContainText('TransferStatusChangedEvent');
  await page.screenshot({ path: '../docs/screenshots/03-evenements-axon.png', fullPage: true });
  await page.getByRole('button', { name: 'Fermer', exact: true }).click();
  await page.getByRole('navigation').getByRole('button', { name: /Assistant IA/ }).click();
  await expect(page.getByRole('heading', { name: 'Votre assistant bancaire' })).toBeVisible();
  if (process.env['TEST_CHAT'] === '1') {
    await page.getByLabel('Votre question').fill('Utilise obligatoirement list_transfers pour lire mes virements, puis donne leurs montants et états. Ne devine rien.');
    await page.getByRole('button', { name: 'Envoyer' }).click();
    await expect(page.locator('.conversation article').last()).toContainText('Outils MCP utilisés : list_transfers', { timeout: 150000 });
  }
  await page.screenshot({ path: '../docs/screenshots/04-assistant-mcp.png', fullPage: true });
});
