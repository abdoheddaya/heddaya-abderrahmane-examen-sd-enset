import { bootstrapApplication } from '@angular/platform-browser';
import { Component, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import Keycloak from 'keycloak-js';

interface Beneficiary {
  id: string;
  lastName: string;
  firstName: string;
  rib: string;
  type: string;
}

interface Transfer {
  id: string;
  beneficiaryId: string;
  sourceRib: string;
  amount: number;
  description: string;
  date: string;
  type: string;
  status: string;
}

let auth: Keycloak;

@Component({
  selector: 'bank-app',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './app.html'
})
class App {
  tab = 'beneficiaries';
  beneficiaries: Beneficiary[] = [];
  transfers: Transfer[] = [];
  message = '';
  error = '';
  busy = false;
  showForm = false;
  editing = '';
  history: unknown[] | null = null;
  question = '';
  asking = false;
  conversation: {role: string; text: string}[] = [];
  beneficiary = this.emptyBeneficiary();
  transfer = this.emptyTransfer();
  user = String(auth.tokenParsed?.['preferred_username'] ?? 'Utilisateur');

  constructor(private changes: ChangeDetectorRef) {
    void this.refresh();
  }

  emptyBeneficiary() {
    return { lastName: '', firstName: '', rib: '', type: 'PHYSIQUE' };
  }

  emptyTransfer() {
    return { beneficiaryId: '', sourceRib: '', amount: 150, description: '', date: new Date().toISOString().slice(0, 16), type: 'NORMAL' };
  }

  get pending() {
    return this.transfers.filter(t => t.status === 'PENDING').length;
  }

  get executedTotal() {
    return this.transfers.filter(t => t.status === 'EXECUTED').reduce((sum, t) => sum + t.amount, 0);
  }

  async api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
    await auth.updateToken(30);
    const response = await fetch('/api/' + path, {
      method,
      headers: { Authorization: 'Bearer ' + auth.token, 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body)
    });
    if (!response.ok) {
      const problem = await response.json().catch(() => ({}));
      throw new Error(problem.detail ?? problem.answer ?? `Service indisponible (${response.status})`);
    }
    return response.status === 204 ? undefined as T : response.json();
  }

  async refresh() {
    this.error = '';
    try {
      [this.beneficiaries, this.transfers] = await Promise.all([
        this.api<Beneficiary[]>('query/beneficiaries'),
        this.api<Transfer[]>('query/transfers')
      ]);
    } catch (error) {
      this.error = (error as Error).message;
    }
    this.changes.detectChanges();
  }

  select(tab: string) {
    this.tab = tab;
    this.showForm = false;
    this.history = null;
    this.message = '';
    this.error = '';
  }

  open(beneficiary?: Beneficiary) {
    this.editing = beneficiary?.id ?? '';
    this.beneficiary = beneficiary ? { ...beneficiary } : this.emptyBeneficiary();
    this.transfer = this.emptyTransfer();
    this.showForm = true;
  }

  async saveBeneficiary() {
    await this.perform(async () => {
      await this.api('commands/beneficiaries' + (this.editing ? '/' + this.editing : ''), this.editing ? 'PUT' : 'POST', this.beneficiary);
    });
  }

  async deleteBeneficiary(item: Beneficiary) {
    if (!confirm('Supprimer ce bénéficiaire ?')) return;
    await this.perform(() => this.api('commands/beneficiaries/' + item.id, 'DELETE'));
  }

  async saveTransfer() {
    await this.perform(() => this.api('commands/transfers', 'POST', {
      ...this.transfer,
      date: new Date(this.transfer.date).toISOString()
    }));
  }

  async changeStatus(item: Transfer, status: string) {
    if (!confirm('Passer le virement à ' + status + ' ?')) return;
    await this.perform(() => this.api('commands/transfers/' + item.id + '/status', 'PUT', { status }));
  }

  async perform(operation: () => Promise<unknown>) {
    this.busy = true;
    this.message = '';
    this.error = '';
    try {
      await operation();
      this.showForm = false;
      this.message = 'Commande acceptée. La projection de lecture peut prendre un instant.';
      await this.refresh();
      window.setTimeout(() => void this.refresh(), 1000);
    } catch (error) {
      this.error = (error as Error).message;
    } finally {
      this.busy = false;
      this.changes.detectChanges();
    }
  }

  async events(kind: string, id: string) {
    try {
      this.history = await this.api<unknown[]>('query/' + kind + '/' + id + '/events');
    } catch (error) {
      this.error = (error as Error).message;
    }
    this.changes.detectChanges();
  }

  beneficiaryName(id: string) {
    const item = this.beneficiaries.find(b => b.id === id);
    return item ? item.firstName + ' ' + item.lastName : id.slice(0, 8) + '…';
  }

  async ask() {
    if (!this.question.trim() || this.asking) return;
    const text = this.question.trim();
    this.question = '';
    this.conversation.push({ role: 'Vous', text });
    this.asking = true;
    try {
      const response = await this.api<{answer: string; tools?: string}>('chat', 'POST', { message: text });
      this.conversation.push({ role: 'Assistant', text: response.answer + (response.tools ? '\n\nOutils MCP utilisés : ' + response.tools : '') });
    } catch (error) {
      this.conversation.push({ role: 'Assistant', text: (error as Error).message });
    } finally {
      this.asking = false;
      this.changes.detectChanges();
    }
  }

  logout() {
    void auth.logout({ redirectUri: location.origin });
  }
}

async function main() {
  const config = await fetch('/runtime-config.json').then(response => response.json());
  auth = new Keycloak({ url: config.keycloakUrl, realm: config.realm, clientId: config.clientId });
  await auth.init({ onLoad: 'login-required', pkceMethod: 'S256', checkLoginIframe: false });
  await bootstrapApplication(App);
}

main().catch(() => {
  document.body.textContent = 'Connexion impossible. Vérifiez Keycloak et la configuration runtime-config.json, puis rechargez la page.';
});
