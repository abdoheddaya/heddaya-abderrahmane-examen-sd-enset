# Examen final — Systèmes distribués agentiques

**Projet :** Application bancaire CQRS, Event Sourcing et assistant MCP

**Réalisé par :** Abderrahmane HEDDAYA

**Filière et classe :** II-BDCC — 3e année

**Année universitaire :** 2026–2027

**Encadrant :** Pr. Mohamed YOUSSFI

**Établissement :** ENSET Mohammedia — Université Hassan II de Casablanca

## 1. Préparation et périmètre — question 1

Le POC permet à un utilisateur authentifié de gérer ses bénéficiaires et ses virements depuis une interface Angular. Le parent Maven comprend sept modules : common-api et six applications Spring Boot. Le code, les fichiers Docker et le rapport sont présents dans le dépôt heddaya-abderrahmane-examen-sd-enset, conservé privé à la demande du titulaire.

L'historique Git a été reconstruit avec des dates réattribuées : il ne constitue pas une preuve d'une cadence réelle de commits toutes les quinze minutes. La publication finale, le Google Sheet et Classroom restent à effectuer par le titulaire ; aucune preuve de ces remises n'est disponible.

Cet audit compare les sources à l'énoncé et rejoue les cas métier sur la pile Docker locale. Les preuves datées, réponses JSON et résultats du pipeline sont conservés dans docs/evidence/audit. Les captures de restitution sont distinguées des captures natives et des anciens tests navigateur.

## 2. Conception conforme au code — question 2

Le frontend est Angular 21, et non React : les dépendances @angular et le bootstrapApplication figurent dans bank-frontend. Nginx transmet /api à la Gateway réactive. Celle-ci utilise Eureka et route vers les deux services métier et chat-bot-service.

Chaque service métier contient une partie Command, une partie Query et un endpoint MCP /mcp en lecture seule. Il ne s'agit pas d'applications Command/Query déployées séparément. Dans Docker, la projection et les jetons de traitement utilisent une base H2 fichier propre au service. Axon Server conserve le journal des événements et transporte les messages gRPC. Le chatbot ne lit ni ces bases directement, ni les agrégats : McpReadClient appelle les endpoints MCP des parties Query.

![Architecture corrigée](figures/architecture_corrected.svg)

![Classes corrigées](figures/classes_corrected.svg)

Le diagramme de classes utilise les noms Java réels : BeneficiaryEntity, TransferEntity, leurs agrégats et les trois enums. Les identifiants sont des String contenant des UUID ; le montant est un BigDecimal et la date un Instant. ownerId vient du sujet JWT. beneficiaryId est une référence logique vérifiée à la création, sans relation JPA entre services.

La démonstration utilise HTTP local et gRPC sans TLS. HTTPS, mTLS et l'authentification d'Axon sont proposés pour la production, et non représentés comme déjà actifs.

## 3. CQRS et bénéficiaires — question 3

CQRS sépare l'écriture de la lecture. L'API /commands reçoit une intention métier ; l'API /query consulte une projection destinée à l'affichage. La projection H2 n'est pas la source de vérité de l'agrégat : celle-ci est son flux d'événements conservé dans Axon Server.

1. La requête HTTP authentifiée est validée par Bean Validation. Le contrôleur génère un UUID et envoie CreateBeneficiaryCommand par CommandGateway.
2. BeneficiaryAggregate contrôle le nom, le prénom, le propriétaire, le type et le RIB. La méthode privée validRib exige 24 chiffres ; elle simule une validation bancaire, sans service REST bancaire réel.
3. L'agrégat applique BeneficiaryCreatedEvent ; son EventSourcingHandler actualise son état en mémoire. Lors de la validation de l'unité de travail, Axon ajoute l'événement au journal persistant d'Axon Server. Un chargement ultérieur reconstruit cet état par relecture du flux.
4. Le processeur d'événements appelle BeneficiaryProjection, qui enregistre la vue avec BeneficiaryRepository dans H2.
5. L'API Query, ou un outil MCP de lecture, consulte cette projection en filtrant ownerId. Le test attend son apparition avant de vérifier les attributs : la cohérence écriture/lecture est éventuelle.

Les mises à jour et suppressions produisent aussi des événements. La suppression marque l'agrégat supprimé et masque la vue de lecture. Les tests d'agrégats contrôlent les règles indépendamment du transport ; les requêtes HTTP vérifient le parcours distribué.

## 4. Virements et résultats observés — question 4

TransferCommandController interroge d'abord la lecture des bénéficiaires via QueryGateway/Axon pour vérifier qu'il est visible par l'utilisateur. TransferAggregate exige un montant strictement supérieur à 100 DH et au plus deux décimales. La méthode privée sufficientBalance compare le montant à un solde simulé de 10 000 DH par demande.

La création produit TransferCreatedEvent et l'état initial PENDING. ChangeTransferStatusCommand produit TransferStatusChangedEvent. TransferProjection met ensuite à jour la vue H2. Les seules transitions autorisées partent de PENDING vers EXECUTED, REJECTED ou CANCELED. Tous les états finaux sont immuables.

| Cas | Attendu | Observé pendant l'audit |
|---|---|---|
| RIB de 24 chiffres | 201, vue disponible | 201 puis GET 200 |
| RIB de 3 chiffres | 400 | 400 |
| Montant = 100 DH | 400 | 400 |
| Montant = 100,01 DH | 201, PENDING | 201 puis GET 200, PENDING |
| Montant = 10 000,01 DH | 400, solde insuffisant | 400, solde insuffisant |
| PENDING vers EXECUTED | 200, EXECUTED | 200 puis GET 200, EXECUTED |
| EXECUTED vers CANCELED | 409, état inchangé | 409 puis GET 200, EXECUTED |

Les résultats sont issus de nouvelles requêtes via localhost:8888 ; les corps et statuts sont joints aux annexes. Un contrôle de l'Event Store a retrouvé les deux événements attendus pour le virement testé. Les refus RIB/montant peuvent être interceptés dès Bean Validation ; les tests d'agrégats vérifient aussi les règles côté domaine.

Le solde simulé n'est ni débité ni réservé, et la propriété bancaire du compte source n'est pas vérifiée. Le type INSTANTANE est enregistré mais ne déclenche aucun traitement bancaire réel.

## 5. Assistant et MCP — question 5

chat-bot-service utilise Spring AI et Ollama avec qwen2.5:1.5b. Le client réalise initialize, notifications/initialized, tools/list puis tools/call avec JSON-RPC 2.0 et le protocole MCP 2025-03-26 sur HTTP. Les deux serveurs stateless exposent list_beneficiaries, get_beneficiary, list_transfers et get_transfer. Ils ne publient aucun outil d'écriture.

Le jeton utilisateur est relayé vers les serveurs MCP ; les outils filtrent les données par son sujet. Le SDK MCP officiel a été utilisé contre chacun des deux serveurs. L'audit a aussi vérifié le refus d'un outil execute_transfer non exposé.

Le nouvel appel au chatbot a renvoyé HTTP 200 et le champ tools contenant list_transfers. Ce champ est renseigné par le backend après l'appel MCP effectif, pas par le texte libre du modèle. Cela prouve l'utilisation de l'outil, sans garantir l'exactitude de toute réponse future. Chaque question est indépendante et le nombre d'appels est limité à huit.

## 6. Services techniques — question 6

Eureka contient les quatre clients attendus : BENEFICIARY-SERVICE, TRANSFER-SERVICE, CHAT-BOT-SERVICE et GATEWAY-SERVICE, tous observés UP. Config Server et Eureka Server ne sont pas eux-mêmes enregistrés comme clients dans cette configuration.

Config Server retourne réellement les propertySources de beneficiary-service depuis config-repo. La requête GET /api/query/beneficiaries/{id} par la Gateway renvoie HTTP 200 et le même contenu que la lecture directe du service, ce qui vérifie le routage au-delà de sa simple déclaration.

Les ports hôte utilisés sont 18761 pour Eureka et 19999 pour Config Server, car 8761 et 9999 étaient occupés. À l'intérieur du réseau Docker, les services gardent respectivement 8761 et 9999.

## 7. Interface web — question 7

L'interface Angular minimaliste propose bénéficiaires, virements, changements d'état, historique Axon et assistant. Les appels passent par /api sur Nginx puis par la Gateway. Le token Keycloak est gardé en mémoire et rafraîchi avant les appels.

Les quatre captures d'interface précédemment obtenues sont conservées dans docs/screenshots/01 à 04. Le compte rendu de deux tests Playwright antérieurs est disponible ; ce nouvel audit HTTP ne constitue pas une nouvelle exécution de ces tests navigateur. La capture Eureka est en revanche prise directement dans sa page Web pendant cet audit.

## 8. DevOps : réalisé et préparé — question 8

Compilation : Maven compile les modules Java ; npm run build compile Angular. Tests : Maven verify exécute les tests backend. Une nouvelle exécution locale a terminé avec BUILD SUCCESS. Les cas HTTP métier et MCP sont exécutés séparément sur la pile démarrée.

Construction des images : le job containers de GitHub Actions valide Compose puis exécute docker compose build. L'exécution consultée est réussie pour backend, frontend et containers. Son identifiant, son SHA exact, ses jobs et son URL sont enregistrés ; cette preuve porte sur ce commit, pas sur des modifications ultérieures du rapport.

Déploiement local : docker compose ps -a montre les services applicatifs démarrés ; ollama-init est terminé avec le code 0, ce qui est normal pour un service de téléchargement ponctuel.

Déploiement distant : seulement préparé, pas exécuté dans le pipeline observé. Le job deploy est skipped et exige workflow_dispatch avec deploy=true, un runner Linux auto-hébergé bank-exam, l'environnement local-demo et les secrets associés. Il ne s'agit pas d'une preuve de déploiement cloud ni Kubernetes.

## 9. Sécurité, limites et conclusion — question 9

**Implémenté :** Keycloak/OIDC et PKCE S256, validation JWT dans la Gateway et les services, rôle USER dans les services métier et le chatbot, contrôle de propriétaire dans les agrégats et les lectures, et outils MCP sans commande d'écriture.

**Vérifié pendant cet audit :** HTTP 401 sans jeton ; HTTP 401 avec une signature JWT altérée ; HTTP 404 pour la lecture d'un bénéficiaire depuis un autre compte ; refus d'un outil MCP d'écriture. Les tests MockMvc vérifient aussi HTTP 403 sans rôle USER. Ces tests utilisent des JWT de test et ne remplacent pas un test réel Keycloak d'un compte sans ce rôle.

La vérification de l'émetteur, de l'audience bank-api et de l'expiration est présente dans SecurityConfig. Aucun nouveau test dédié à un jeton signé d'audience erronée ou expiré n'est présenté comme exécuté. Le parcours OIDC/PKCE est configuré et couvert par le parcours navigateur antérieur ; les scripts HTTP utilisent le password grant de démonstration, à désactiver en production.

**Proposé pour la production :** HTTPS en entrée, mTLS et restrictions réseau entre services, authentification Axon, coffre de secrets, chiffrement des volumes et rôle OPERATOR distinct pour l'exécution/rejet des virements. Ces mesures ne sont pas actives ni vérifiées dans la pile HTTP locale. L'audit des dépendances est limité à ce qui est effectivement enregistré ; il ne certifie pas la sécurité globale du système.

Le POC démontre le flux CQRS/Event Sourcing, les transitions contrôlées et la lecture MCP par l'assistant. Il conserve des limites explicites : solde et RIB simulés, absence de débit bancaire, déploiement distant non réalisé et formalités de remise non attestées.
