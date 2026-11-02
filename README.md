# 🔍 MCP Code Review & CI/CD Security Auditor

Serveur **MCP** (Model Context Protocol) qui expose GitHub et des outils d'analyse de sécurité à un **agent LangGraph**. L'agent relit les pull requests de façon autonome, détecte les changements risqués (code, dépendances, workflows CI/CD), calcule un score de risque et exige une **validation humaine** avant toute décision sensible.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![MCP](https://img.shields.io/badge/MCP-1.x-purple)
![LangGraph](https://img.shields.io/badge/LangGraph-agent-green)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)
![Kubernetes](https://img.shields.io/badge/Kubernetes-ready-326CE5)

<!-- Ajoute ici un GIF de la démo : docs/demo.gif -->

---

## Sommaire

1. [Fonctionnalités](#fonctionnalités)
2. [Architecture](#architecture)
3. [Outils MCP exposés](#outils-mcp-exposés)
4. [Modèle de sécurité](#modèle-de-sécurité)
5. [Installation](#installation)
6. [Utilisation](#utilisation)
7. [Intégration GitHub Actions](#intégration-github-actions)
8. [Docker et Kubernetes](#docker-et-kubernetes)
9. [Exemple de sortie](#exemple-de-sortie)
10. [Tests](#tests)
11. [Limites connues](#limites-connues)
12. [Pistes d'évolution](#pistes-dévolution)

---

## Fonctionnalités

- **Serveur MCP** exposant dépôts, pull requests, issues et runs CI/CD GitHub sous forme d'outils standardisés.
- **Analyse statique** du code Python avec Bandit (et Semgrep pour des règles plus larges).
- **Scan des dépendances** avec pip-audit (CVE connues dans `requirements.txt`).
- **Détection de changements à risque** : modification de workflows CI/CD, secrets exposés, dépendances non épinglées.
- **Agent LangGraph** qui orchestre l'analyse, produit un **score de risque (0-100)** et une décision.
- **Human-in-the-loop** : au-dessus d'un seuil, le pipeline se met en pause et attend une approbation explicite.
- **Rapport de sécurité** (JSON) et **logs structurés** pour l'auditabilité.
- **Déployable** : microservices Dockerisés, manifestes Kubernetes, workflow GitHub Actions.

## Architecture

```
PR GitHub ──► GitHub Actions ──► Agent LangGraph ──► Serveur MCP ──► API GitHub
                                       │                  │
                                       │                  └─► Bandit / Semgrep / pip-audit
                                       ▼
                           Score de risque ──► Approbation humaine ──► Rapport + commentaire PR
```

```
mcp-code-review/
├── src/
│   ├── mcp_server/
│   │   ├── server.py          # outils MCP
│   │   ├── github_client.py   # seul module qui connaît le jeton GitHub
│   │   └── analyzers.py       # Bandit, pip-audit, Semgrep
│   ├── agent/                 # graphe LangGraph, scoring, validation humaine
│   └── common/                # configuration, logging structuré
├── tests/
├── docker/
├── k8s/
├── .github/workflows/
├── .env.example
└── requirements.txt
```

**Pourquoi MCP ?** L'agent découvre les outils via un protocole standard au lieu d'intégrations codées en dur. C'est aussi une frontière de sécurité : l'agent ne possède jamais le jeton GitHub, seul le serveur MCP le détient.

## Outils MCP exposés

| Outil | Type | Rôle |
|-------|------|------|
| `ping` | lecture | Vérifie que le serveur répond |
| `list_pull_requests` | lecture | Liste les PR du dépôt |
| `get_pr_files` | lecture | Fichiers modifiés par une PR |
| `get_pr_diff` | lecture | Diff complet (tronqué à 50 000 caractères) |
| `list_issues` | lecture | Issues du dépôt (hors PR) |
| `get_workflow_runs` | lecture | Derniers runs GitHub Actions |
| `run_bandit` | analyse | Analyse statique Bandit des fichiers Python d'une PR |
| `run_pip_audit` | analyse | CVE dans les dépendances d'une PR |
| `run_semgrep` | analyse | Règles Semgrep sur le code d'une PR <!-- À VÉRIFIER --> |
| `post_pr_comment` | **écriture** | Poste un commentaire sur une PR (derrière validation humaine) |

## Modèle de sécurité

Un outil d'audit de sécurité doit lui-même être sûr. Principes appliqués :

- **Moindre privilège** : jeton GitHub *fine-grained*, limité à un seul dépôt, avec uniquement Contents (lecture), Issues (lecture), Actions (lecture) et Pull requests (lecture/écriture).
- **Isolation du secret** : le jeton n'est lu que dans `github_client.py`. L'agent LLM n'y a jamais accès.
- **Le code analysé n'est jamais exécuté** : les fichiers d'une PR sont récupérés via l'API, écrits dans un dossier temporaire, analysés statiquement, puis supprimés.
- **Pas de `shell=True`** : les sous-processus reçoivent des listes d'arguments, avec `timeout`.
- **Limites de taille** : nombre de fichiers, taille des fichiers, taille des diffs et des commentaires bornés côté serveur.
- **Un seul outil d'écriture** (`post_pr_comment`), validé en entrée et soumis à l'approbation humaine.
- **Pas de faux négatifs silencieux** : si un analyseur échoue ou ne peut pas parser un fichier, une erreur est levée au lieu de renvoyer « aucune faille ».
- **Protection contre l'injection de prompt** : le contenu des diffs et commentaires est traité comme des **données non fiables**, séparées des instructions de l'agent, et l'agent ne peut déclencher aucune action d'écriture sans approbation. <!-- À VÉRIFIER selon ton implémentation -->
- **Traçabilité** : chaque appel d'outil et chaque décision sont journalisés.

## Installation

### Prérequis

- Python 3.12
- Node.js (pour MCP Inspector, optionnel)
- Un dépôt GitHub de test avec au moins une PR
- Une clé API Anthropic (pour l'agent)
- Docker et kubectl (pour la partie déploiement)

### Mise en place

```bash
git clone https://github.com/Ranim638515/mcp-code-review.git
cd mcp-code-review

python -m venv .venv
# Windows : .venv\Scripts\activate      Linux/macOS : source .venv/bin/activate

pip install -r requirements.txt
```

> ⚠️ Le projet utilise l'API **MCP 1.x** (`mcp<2`). La version 2.x renomme `FastMCP` en `MCPServer`.

### Configuration

```bash
cp .env.example .env      # Windows : copy .env.example .env
```

```dotenv
GITHUB_TOKEN=github_pat_...            # fine-grained, limité au dépôt cible
GITHUB_REPO=proprietaire/nom-du-depot
ANTHROPIC_API_KEY=sk-ant-...
```

Ne commite jamais `.env` (il est dans `.gitignore`).

## Utilisation

### Tester le serveur MCP avec l'inspecteur

```bash
npx @modelcontextprotocol/inspector python -m src.mcp_server.server
```

Ouvre le lien affiché (avec le token de session), clique sur **Connect**, puis **Tools → List Tools**.

### Lancer l'analyse d'une PR

```bash
python -m src.agent.main --pr 1
```

<!-- À VÉRIFIER : adapte la commande à ton point d'entrée réel -->

Déroulement :

1. L'agent récupère les fichiers et le diff de la PR.
2. Il appelle Bandit, pip-audit et Semgrep via le serveur MCP.
3. Il détecte les changements à risque (workflows, secrets, dépendances).
4. Il calcule le score de risque.
5. Score faible : décision automatique. Score élevé : pause et demande d'approbation.
6. Un rapport est généré et un commentaire est posté sur la PR.

### Score de risque

| Score | Niveau | Décision |
|-------|--------|----------|
| 0-39 | Faible | Commentaire automatique |
| 40-69 | Moyen | Commentaire + signalement |
| 70-100 | Élevé | **Approbation humaine requise** |

<!-- À VÉRIFIER : seuils réels -->

## Intégration GitHub Actions

Le workflow `.github/workflows/ai-security-review.yml` se déclenche sur chaque PR :

1. Checkout du code
2. Installation des dépendances
3. Démarrage du serveur MCP
4. Analyse statique et scan des dépendances
5. Exécution de l'agent
6. Pause via un **GitHub Environment** avec reviewers requis si le score dépasse le seuil
7. Publication du rapport comme artefact

Secrets à définir dans *Settings → Secrets and variables → Actions* : `ANTHROPIC_API_KEY` et un jeton GitHub à portée limitée.

## Docker et Kubernetes

```bash
docker compose up --build
```

```bash
kubectl apply -f k8s/
kubectl get pods
```

Le serveur MCP et l'agent tournent comme deux déploiements distincts. Les secrets sont fournis par des `Secret` Kubernetes, jamais dans les images. <!-- À VÉRIFIER -->

## Exemple de sortie

```
🔍 Revue automatique : PR #1 "Add upload endpoint"

Score de risque : 78/100 (ÉLEVÉ) ⚠️

Findings
• [HIGH] app.py:7 : subprocess avec shell=True (injection de commande, Bandit B602, CWE-78)
• [HIGH] requirements.txt : requests==2.19.0 (CVE-2018-18074)
• [LOW]  app.py:1 : import de subprocess (Bandit B404)

Changements à risque détectés
• Ajout d'une fonction exécutant des commandes shell

Décision : ⏸ En attente d'approbation humaine
```

Les logs structurés permettent de retracer chaque étape :

```json
{"event":"tool_called","tool":"run_bandit","pr":1,"duration_ms":830}
{"event":"risk_scored","score":78,"decision":"needs_human_approval"}
```

## Tests

```bash
pytest tests/
```

Le dépôt de test `test-review-repo` contient une PR volontairement vulnérable (`shell=True`, dépendance avec CVE) qui sert de cas de référence.

## Limites connues

- Analyse limitée aux fichiers **Python** et à `requirements.txt`.
- Les analyseurs statiques produisent des faux positifs ; le score est une aide à la décision, pas un verdict.
- Un LLM peut se tromper : c'est pourquoi toute action d'écriture à fort impact passe par un humain.
- Semgrep s'installe difficilement sur Windows natif ; il est prévu pour tourner dans Docker et GitHub Actions.
- pip-audit nécessite un accès réseau (base de vulnérabilités PyPI) et des versions épinglées.

## Pistes d'évolution

- Support d'autres langages (JavaScript, Go) et d'autres fichiers de dépendances.
- Détection de secrets (gitleaks, trufflehog) et analyse des images Docker.
- Migration vers MCP 2.x et authentification OAuth du serveur.
- Tableau de bord des rapports, métriques et alertes.
- Évaluation de l'agent sur un jeu de PR annotées (précision, rappel).

## Licence

MIT <!-- À VÉRIFIER : ajoute un fichier LICENSE -->

## Auteur

**Ranim** · [github.com/Ranim638515](https://github.com/Ranim638515)
