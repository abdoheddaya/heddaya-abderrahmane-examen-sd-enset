# Banque agentique — examen SD ENSET

**Réalisé par Abderrahmane Heddaya**

POC de gestion des bénéficiaires et des virements avec CQRS, Event Sourcing, Axon Server, Spring Cloud, Angular et chatbot Ollama connecté par MCP en lecture seule.

## Aperçu

![Interface de gestion des bénéficiaires](docs/screenshots/01-beneficiaires.png)

Capture réelle de l'application pendant les tests automatisés.

## Modules

- `common-api` : contrats des messages et vues.
- `beneficiary-service` : bénéficiaires, agrégat, événements, projection H2, requêtes et outils MCP.
- `transfer-service` : virements, contrôles du montant et du solde simulé, transitions d'état et outils MCP.
- `chat-bot-service` : Spring AI, Ollama et appels MCP authentifiés.
- `discovery-service` : Eureka.
- `config-service` : configuration centralisée native.
- `gateway-service` : routage réactif.
- `bank-frontend` : interface Angular.

## Démarrage Docker

Prérequis : Docker Desktop, accès Internet pour les images et le modèle, environ 6 à 8 Go de mémoire disponibles pour Docker.

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose logs -f ollama-init
```

Modifier les mots de passe de `.env` avant le premier démarrage. Les utilisateurs de démonstration `demo` et `other` utilisent `BANK_DEMO_PASSWORD`. Le compte administrateur Keycloak est `admin`.

| Composant | Adresse |
|---|---|
| Interface Angular | http://localhost:4200 |
| Gateway | http://localhost:8888 |
| Keycloak | http://localhost:18080 |
| Eureka | http://localhost:8761 |
| Config Server | http://localhost:9999 |
| Axon Server | http://localhost:18024 |
| Swagger bénéficiaires | http://localhost:8081/swagger-ui/index.html |
| Swagger virements | http://localhost:8082/swagger-ui/index.html |
| Ollama | http://localhost:11434 |

Attendre le démarrage des services et la fin du téléchargement Ollama avant de tester le chatbot. Les ports sont liés à `127.0.0.1`. Pour un autre nom d'hôte, adapter le realm Keycloak, les URI OIDC et `bank-frontend/public/runtime-config.json`.

```powershell
docker compose ps
docker compose logs --tail 100 beneficiary-service transfer-service chat-bot-service
docker compose stop
```

Les volumes persistent après l'arrêt. Ne pas supprimer les volumes sans sauvegarde des données.

Si 8761 ou 9999 est déjà utilisé, définir par exemple `DISCOVERY_PORT=18761` et `CONFIG_PORT=19999` dans `.env`. Les ports internes Docker restent inchangés.

## Ouvrir dans IntelliJ

Ouvrir le `pom.xml` racine, importer les modules Maven et sélectionner un JDK 21. Le dossier frontend s'ouvre dans le même projet.

```powershell
.\mvnw.cmd verify
cd bank-frontend
npm ci
npm run build
```

Pour exécuter les applications depuis IntelliJ, démarrer Axon Server et Keycloak via Compose, puis `ConfigApplication`, `DiscoveryApplication`, les deux services métier, `ChatApplication` et `GatewayApplication`. Ne pas lancer simultanément les mêmes services dans IntelliJ et Docker sur les mêmes ports.

Pour le chatbot lancé hors Docker, définir `BENEFICIARY_MCP_URL=http://localhost:8081` et `TRANSFER_MCP_URL=http://localhost:8082`. Lancer `npm start` dans `bank-frontend` pour le serveur Angular avec proxy vers la Gateway.

## Tests et rapport

```powershell
.\mvnw.cmd -B -ntp verify
$env:BANK_DEMO_PASSWORD="votre-mot-de-passe-local"
python scripts/smoke.py
cd bank-frontend
npx playwright install chromium
npm run test:e2e
cd ..
python -m pip install -r scripts/requirements.txt
python scripts/check_mcp.py
python scripts/check_chat.py
python scripts/report.py
```

`TEST_CHAT=1` active l'appel Ollama optionnel dans les tests d'intégration et le parcours navigateur. Les tests sont exécutés contre une pile démarrée et créent des données de démonstration.

- Rapport : [docs/rapport.pdf](docs/rapport.pdf)
- Rapport Word modifiable : [docs/rapport.docx](docs/rapport.docx)
- Version Markdown : [docs/rapport.md](docs/rapport.md)
- Preuves : `docs/evidence`
- Audit détaillé : `docs/evidence/audit` ; captures correspondantes : `docs/screenshots/audit`.
- Diagrammes corrigés et vectoriels : `docs/figures/architecture_corrected.svg` et `docs/figures/classes_corrected.svg`.
- Captures réelles : `docs/screenshots`
- Pipeline : `.github/workflows/ci.yml`

Validation effectuée : **63 tests backend**, **14 contrôles REST/Axon/MCP**, interopérabilité avec les **deux serveurs MCP via le SDK officiel**, et **deux tests navigateur**, dont le parcours complet avec Ollama et appel réel à `list_transfers`.

Le dépôt reste privé jusqu'à ta vérification ; sa publication finale est laissée à ton initiative.

Le PDF contient la révision détaillée conforme à l'énoncé. Le DOCX existant n'est pas modifié par cette révision afin de conserver tes retouches. Les pages de preuve API/Docker/GitHub Actions sont des restitutions de données réellement collectées, identifiées comme telles, et non des captures d'interfaces Postman, de terminal ou de GitHub Web.

## API et règles métier

Les écritures utilisent `/api/commands/beneficiaries` et `/api/commands/transfers`. Les lectures utilisent `/api/query/beneficiaries` et `/api/query/transfers`. L'historique d'un élément se consulte via `/{id}/events` sur sa route de lecture.

Un virement doit dépasser **100 DH**, avec au maximum deux décimales. Le solde simulé est de **10 000 DH par demande**, sans débit ni réservation cumulée. Un virement naît `PENDING` et peut devenir `EXECUTED`, `REJECTED` ou `CANCELED`. Les états finaux sont immuables.

La séparation Command/Query est logique au sein de chaque service métier ; ce ne sont pas deux applications déployées séparément. Les projections sont mises à jour de manière asynchrone.

Le chatbot utilise Spring AI et de vrais échanges MCP JSON-RPC : initialisation, découverte des outils puis lecture. Les serveurs MCP stateless exposent uniquement `list_beneficiaries`, `get_beneficiary`, `list_transfers` et `get_transfer`. Le sujet JWT borne les données accessibles. Chaque question est indépendante, sans mémoire conversationnelle serveur.

## Sécurité et déploiement

OIDC/PKCE Keycloak, JWT vérifiés par la Gateway et les services, audience `bank-api`, rôle `USER`, contrôle de propriété des objets et jetons gardés en mémoire dans le navigateur.

La pile locale utilise HTTP et Keycloak en mode développement. HTTPS, mTLS, authentification Axon, restrictions réseau et rôles d'opérateur distincts sont décrits dans le rapport comme durcissements de production.

GitHub Actions compile, teste et construit les images. Le job de déploiement manuel nécessite un runner Linux auto-hébergé avec les labels `self-hosted` et `bank-exam`, l'environnement `local-demo` et les secrets `KEYCLOAK_ADMIN_PASSWORD` et `BANK_DEMO_PASSWORD`. Aucun service cloud n'est requis pour exécuter le projet localement.

## Limites du POC

La validation du RIB et le solde sont simulés comme autorisé par le sujet. Le projet ne réalise aucun mouvement bancaire réel. L'historique Git a été reconstruit avec des dates réattribuées. Le Google Sheet et le dépôt Classroom nécessitent leurs liens et l'intervention du titulaire du compte.
