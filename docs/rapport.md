# Application bancaire distribuée

**Réalisé par :** Abderrahmane Heddaya

**Encadrant :** Pr. Mohamed YOUSSFI

**Établissement :** ENSET Mohammedia

**Module :** Systèmes distribués agentiques

## 1. Introduction

Ce projet est une preuve de concept permettant de gérer des bénéficiaires et des virements bancaires. Il repose sur une architecture microservices avec CQRS et Event Sourcing. Un assistant conversationnel consulte les données métier en lecture seule.

## 2. Conception

La Gateway route les requêtes vers les services métier. Axon Server assure la messagerie et la conservation des événements. Eureka gère la découverte et Config Server centralise la configuration.

![Architecture technique](figures/architecture_style_plantuml.png)

![Diagramme de classes](figures/classes_style_plantuml.png)

Ces diagrammes présentent le modèle conceptuel. Dans la réalisation, le frontend utilise Angular, les projections utilisent H2 et la date du virement est de type Instant. Les UUID sont transportés sous forme de chaînes. Le propriétaire est issu du JWT. Les serveurs MCP font partie des services métier ; HTTPS constitue un objectif de production, la démonstration étant exécutée en HTTP local.

## 3. Réalisation

**Bénéficiaires.** Création, modification et suppression avec validation simulée du RIB : 24 chiffres. Les commandes produisent des événements qui alimentent une projection de lecture H2.

**Virements.** Le montant doit dépasser 100 DH et respecter le solde simulé de 10 000 DH par demande. Le bénéficiaire doit appartenir à l'utilisateur connecté. Les transitions autorisées sont PENDING vers EXECUTED, REJECTED ou CANCELED ; les états finaux sont immuables.

**Assistant.** Spring AI et Ollama utilisent qwen2.5:1.5b. Le chatbot appelle uniquement les outils MCP de lecture des bénéficiaires et des virements. Aucun outil d'écriture n'est exposé.

**Interface.** Angular propose une présentation minimaliste : listes, formulaires, changements d'état, historique des événements et conversation avec l'assistant.

## 4. Déploiement et sécurité

Le projet Maven est organisé en modules. Docker Compose démarre les services, Axon Server, Keycloak, Ollama et le frontend. GitHub Actions compile, teste et construit les images. Le déploiement distant nécessite un runner auto-hébergé configuré.

Keycloak assure l'authentification OIDC avec PKCE. La Gateway et les services vérifient les JWT ; les données sont filtrées par propriétaire. Pour la production : HTTPS, mTLS, authentification Axon, gestion des secrets et rôle opérateur distinct pour les opérations sensibles.

## 5. Validation

Les exécutions ont validé 63 tests backend, 14 contrôles REST/Axon/MCP, les deux serveurs MCP avec le SDK officiel et deux tests navigateur. Un appel réel à list_transfers par Ollama a également été vérifié.

Les captures de l'interface proviennent du navigateur automatisé. La capture des tests Maven représente une page de synthèse générée à partir des fichiers XML Surefire ; ce n'est pas une capture du terminal.

## 6. Conclusion

Le POC permet de gérer les bénéficiaires et les virements avec un historique événementiel et un assistant en lecture seule. Le RIB et le solde restent simulés : aucun mouvement bancaire réel n'est effectué. Le dépôt demeure privé jusqu'à la vérification de son titulaire.
