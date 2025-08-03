<<<<<<< HEAD
# Système d'Agents IA pour le Développement

Ce projet est une application complète permettant d'utiliser un essaim d'agents IA pour assister dans les tâches de développement logiciel. Il comprend une interface web moderne (Next.js) et un backend puissant (Python/FastAPI) qui orchestre les agents.

## Architecture

Le système est basé sur une architecture multi-agents :

- **Frontend** : Interface utilisateur construite avec Next.js et Shadcn/ui.
- **Backend API** : Construit avec FastAPI, il expose les services de l'orchestrateur.
- **Orchestrateur** : Le cerveau du système, qui gère la file d'attente des tâches et les assigne aux agents.
- **Agents Spécialisés** : Des agents IA pour des tâches spécifiques (Architecture, Codage, Qualité).
- **Gestionnaire de Comptes** : Gère plusieurs clés API (Claude, Google, OpenAI) avec une logique de rotation automatique pour gérer les limites des tiers gratuits.
- **Service de Fichiers** : Permet aux agents de lire, écrire et lister les fichiers du projet de manière sécurisée.
- **Base de Données Vectorielle** : Utilise ChromaDB pour donner aux agents un contexte sur le code existant (RAG).

## Installation et Lancement (Recommandé)

Avec Docker, le lancement est simplifié à une seule commande.

1.  **Installer Docker et Docker Compose.**
2.  **Créer le fichier de configuration** :
    Copiez `config.example.json` en `config.json` à la racine du projet.
    ```bash
    cp config.example.json config.json
    ```
3.  **Remplir `config.json`** :
    Ajoutez vos clés API dans le fichier `config.json`. Vous pouvez ajouter autant de clés que vous le souhaitez pour chaque fournisseur.
4.  **Lancer le projet** :
    ```bash
    docker-compose up --build
    ```
5.  **Accéder à l'application** :
    -   Interface Web : [http://localhost:3000](http://localhost:3000)
    -   API Backend : [http://localhost:8000/docs](http://localhost:8000/docs)

## Installation Manuelle

### Backend (Python)

1.  Allez dans le dossier `backend` : `cd backend`
2.  Créez un environnement virtuel : `python -m venv venv`
3.  Activez-le :
    -   Windows : `venv\Scripts\activate`
    -   macOS/Linux : `source venv/bin/activate`
4.  Installez les dépendances : `pip install -r requirements.txt`
5.  Lancez le serveur API : `uvicorn main:app --host 0.0.0.0 --port 8000 --reload`

### Frontend (Next.js)

1.  Depuis la racine du projet, installez les dépendances : `npm install`
2.  Lancez le serveur de développement : `npm run dev`

L'application sera disponible sur [http://localhost:3000](http://localhost:3000).

## Utilisation

- **Chat IA** : Donnez des instructions en langage naturel. L'orchestrateur créera des tâches et les assignera aux agents. Vous verrez la progression en temps réel.
- **Fichiers** : Explorez, créez, modifiez et supprimez les fichiers de votre projet.
- **Configuration** : Gérez vos clés API directement depuis l'interface. Les modifications sont sauvegardées dans `config.json`.












































# 🤖 AI Development Agents System

Un système multi-agents IA révolutionnaire pour automatiser le développement logiciel avec gestion complète des fichiers locaux.

## 🌟 Fonctionnalités

### 🎯 **Agents IA Spécialisés**
- **🎨 Agent Vision** : Analyse de designs Figma et conversion UI/UX
- **🧠 Agent Architecte** : Planification et architecture de code
- **💻 Agent Codeur** : Génération de code multi-langages
- **🛡️ Agent Qualité** : Audit de sécurité et optimisation

### 💬 **Interface Conversationnelle**
- **Langage naturel** : "Crée un composant React Button avec TypeScript"
- **Actions rapides** prédéfinies
- **Historique** des conversations
- **Support vocal** (préparé)

### 🗂️ **Gestionnaire de Fichiers Complet**
- **CRUD complet** : Créer, lire, modifier, supprimer
- **Recherche avancée** par nom et contenu
- **Explorateur intégré** avec interface graphique
- **Sécurité renforcée** avec backups automatiques

### 🔄 **Rotation Intelligente des Comptes**
- **Multi-comptes** : Claude, AI Studio, DeepSeek
- **Rotation automatique** selon les limites
- **Optimisation des coûts** avec comptes gratuits

## 🚀 Installation Rapide

### Prérequis
- **Node.js** 18+ 
- **Python** 3.8+
- **Git**

### 1. Cloner le Projet
\`\`\`bash
git clone https://github.com/votre-repo/ai-dev-agents-system.git
cd ai-dev-agents-system
\`\`\`

### 2. Configuration Automatique
\`\`\`bash
# Linux/Mac
chmod +x start.sh
./start.sh

# Windows
start.bat
\`\`\`

### 3. Configuration Manuelle (Alternative)

#### Installation des Dépendances
\`\`\`bash
# Dépendances Node.js
npm install

# Dépendances Python
pip install -r requirements.txt
\`\`\`

#### Configuration des Variables d'Environnement
\`\`\`bash
cp .env.example .env
# Éditez .env avec vos clés API
\`\`\`
# 3. Create virtual environment
python3 -m venv venv
# 4. Activate virtual environment
source venv/bin/activate


#### Démarrage des Services
\`\`\`bash
# Terminal 1 : Serveur de fichiers
python scripts/file_operations.py

# Terminal 2 : Interface web
npm run dev

# Terminal 3 : Orchestrateur (optionnel)
python scripts/orchestrator.py
\`\`\`

## 🔧 Configuration

### Variables d'Environnement (.env)
\`\`\`env
# APIs IA
CLAUDE_API_KEY_1=sk-ant-api03-...
CLAUDE_API_KEY_2=sk-ant-api03-...
GOOGLE_API_KEY=AIzaSy...
OPENAI_API_KEY=sk-...

# Configuration serveur
HOST=localhost
PORT=8000
FILE_SERVER_PORT=5000

# Sécurité
MAX_FILE_SIZE=104857600
ALLOWED_EXTENSIONS=.js,.jsx,.ts,.tsx,.py,.html,.css,.json,.md
\`\`\`

### Obtenir les Clés API

#### 🔹 Claude (Anthropic)
1. Allez sur [console.anthropic.com](https://console.anthropic.com)
2. Créez un compte gratuit
3. Générez une clé API
4. **Limite gratuite** : 100 prompts/mois

#### 🔹 AI Studio (Google)
1. Allez sur [aistudio.google.com](https://aistudio.google.com)
2. Connectez-vous avec Google
3. Créez une clé API
4. **Limite gratuite** : 1M tokens/mois

#### 🔹 DeepSeek (Local via Ollama)
\`\`\`bash
# Installer Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Télécharger DeepSeek Coder
ollama pull deepseek-coder
\`\`\`

## 💡 Utilisation

### Interface Web
1. Ouvrez [http://localhost:3000](http://localhost:3000)
2. Utilisez l'onglet **"Chat IA"** pour les commandes
3. Explorez vos fichiers dans l'onglet **"Fichiers"**

### Exemples de Commandes

#### 📝 Création de Fichiers
\`\`\`
"Crée un composant React LoginForm avec TypeScript"
→ Génère LoginForm.tsx avec template complet

"Nouveau fichier Python pour calculer les taxes"
→ Crée tax_calculator.py avec structure de base
\`\`\`

#### 🔍 Analyse et Recherche
\`\`\`
"Analyse mon projet pour les erreurs de sécurité"
→ Scan complet avec rapport détaillé

"Cherche tous les fichiers contenant 'useState'"
→ Recherche dans le contenu des fichiers

"Liste les fichiers TypeScript modifiés aujourd'hui"
→ Filtrage avancé par date et type
\`\`\`

#### 🛠️ Modifications
\`\`\`
"Optimise le fichier App.tsx pour les performances"
→ Analyse et amélioration automatique

"Supprime tous les fichiers .log du dossier logs"
→ Nettoyage avec backup automatique

"Copie le dossier components vers components-backup"
→ Sauvegarde sécurisée
\`\`\`

### API REST

#### Lister les Fichiers
\`\`\`bash
curl "http://localhost:5000/api/files/list?directory=src"
\`\`\`

#### Lire un Fichier
\`\`\`bash
curl "http://localhost:5000/api/files/read?file_path=src/App.tsx"
\`\`\`

#### Créer un Fichier
\`\`\`bash
curl -X POST "http://localhost:5000/api/files/write" \
  -H "Content-Type: application/json" \
  -d '{
    "file_path": "src/NewComponent.tsx",
    "content": "import React from '\''react'\'';\n\nconst NewComponent = () => {\n  return <div>Hello World!</div>;\n};\n\nexport default NewComponent;"
  }'
\`\`\`

## 🏗️ Architecture

\`\`\`
ai-dev-agents-system/
├── 🌐 app/                    # Interface Next.js
│   ├── page.tsx              # Page principale
│   ├── layout.tsx            # Layout global
│   └── globals.css           # Styles globaux
├── 🧩 components/            # Composants React
│   ├── ui/                   # Composants UI de base
│   ├── file-manager.tsx      # Gestionnaire de fichiers
│   ├── ai-chat-interface.tsx # Interface de chat
│   ├── agent-dashboard.tsx   # Dashboard des agents
│   └── ...
├── 🤖 scripts/              # Scripts Python
│   ├── orchestrator.py      # Orchestrateur principal
│   ├── file_operations.py   # Opérations sur fichiers
│   ├── ai_command_processor.py # Processeur de commandes
│   └── project_indexer.py   # Indexeur de projets
├── 🗄️ vector_db/           # Base de données vectorielle
├── 📁 projects/            # Projets utilisateur
├── 🗂️ logs/               # Fichiers de logs
└── ⚙️ config/             # Fichiers de configuration
=======
# 🤖 Multi-Agent System

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](docker-compose.yml)
[![CI/CD](https://img.shields.io/badge/ci%2Fcd-github%20actions-green.svg)](.github/workflows)

Un système multi-agents avancé pour l'automatisation du développement logiciel et la gestion de projets, alimenté par l'IA.

## 🚀 Démarrage Rapide

### Prérequis

- **Python 3.8+**
- **Docker & Docker Compose** (recommandé)
- **Git**
- **Clés API** pour les modèles IA (OpenAI, Anthropic, etc.)

### 🐳 Installation avec Docker (Recommandée)

\`\`\`bash
# 1. Cloner le repository
git clone https://github.com/multiagentsystem/multiagentsystem.git
cd multiagentsystem

# 2. Configurer les variables d'environnement
cp .env.example .env
# Éditer .env avec vos clés API et configurations

# 3. Lancer tous les services
docker-compose up -d

# 4. Vérifier le statut
docker-compose ps

# 5. Accéder aux interfaces
# Application Web: http://localhost:8080
# API Documentation: http://localhost:5000/docs
# Monitoring (Grafana): http://localhost:3000 (admin/admin)
# Prometheus: http://localhost:9090
# Kibana: http://localhost:5601
\`\`\`

### 🔧 Configuration Requise

#### Variables d'Environnement Essentielles

Éditez le fichier `.env` avec vos configurations :

\`\`\`env
# Clés API IA (AU MOINS UNE REQUISE)
OPENAI_API_KEY=sk-your-openai-key-here
ANTHROPIC_API_KEY=your-anthropic-key-here
GOOGLE_API_KEY=your-google-ai-key-here

# Sécurité (OBLIGATOIRE EN PRODUCTION)
SECRET_KEY=your-super-secret-key-change-this
JWT_SECRET_KEY=your-jwt-secret-key-change-this

# Base de données (configurée automatiquement avec Docker)
DATABASE_URL=postgresql://mas_user:mas_password@postgres:5432/multiagent_db
REDIS_URL=redis://redis:6379/0
\`\`\`

#### Obtenir les Clés API

1. **OpenAI** : [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys)
2. **Anthropic** : [https://console.anthropic.com/](https://console.anthropic.com/)
3. **Google AI** : [https://makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)

### 📦 Installation Locale (Alternative)

\`\`\`bash
# 1. Cloner et naviguer
git clone https://github.com/multiagentsystem/multiagentsystem.git
cd multiagentsystem

# 2. Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows

# 3. Installer les dépendances
pip install -r requirements.txt
pip install -e .

# 4. Configurer l'environnement
cp .env.example .env
# Éditer .env avec vos configurations

# 5. Initialiser la base de données
python main.py init

# 6. Lancer l'application
python main.py web
\`\`\`

## 🏗️ Architecture du Système

\`\`\`
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Interface Web │    │   API Gateway   │    │   Client CLI    │
└─────────┬───────┘    └─────────┬───────┘    └─────────┬───────┘
          │                      │                      │
          └──────────────────────┼──────────────────────┘
                                 │
                    ┌─────────────┴─────────────┐
                    │     Système Central       │
                    │  ┌─────────────────────┐  │
                    │  │  Gestionnaire Proj  │  │
                    │  │  Registre Agents    │  │
                    │  │  Planificateur      │  │
                    │  │  Gestionnaire Ctx   │  │
                    │  └─────────────────────┘  │
                    └─────────────┬─────────────┘
                                  │
        ┌─────────────────────────┼─────────────────────────┐
        │                         │                         │
┌───────▼────────┐    ┌──────────▼──────────┐    ┌─────────▼────────┐
│     Agents     │    │    Persistance      │    │   Surveillance   │
│  Spécialisés   │    │                     │    │                  │
│ • Développeur  │    │ • PostgreSQL        │    │ • Prometheus     │
│ • Architecte   │    │ • Redis Cache       │    │ • Grafana        │
│ • Testeur      │    │ • Stockage Fichier  │    │ • ELK Stack      │
│ • Coordinateur │    │ • Base Vectorielle  │    │ • Vérif. Santé   │
└────────────────┘    └─────────────────────┘    └──────────────────┘
\`\`\`

## 🤖 Types d'Agents

- **🏗️ Agent Architecte** : Conception système et décisions d'architecture
- **👨‍💻 Agent Développeur** : Génération et implémentation de code
- **🧪 Agent Testeur** : Création de tests et assurance qualité
- **🔍 Agent Analyseur** : Analyse et optimisation de code
- **📋 Agent Coordinateur** : Gestion de projet et coordination des tâches
- **👀 Agent Réviseur** : Révision de code et contrôle qualité

## 🎯 Utilisation

### Interface Web

Accédez à [http://localhost:8080](http://localhost:8080) pour :
- Créer et gérer des projets
- Configurer des agents spécialisés
- Suivre les progrès en temps réel
- Visualiser les métriques et logs

### API REST

Documentation interactive : [http://localhost:5000/docs](http://localhost:5000/docs)

\`\`\`bash
# Créer un nouveau projet
curl -X POST "http://localhost:5000/api/projects" \
  -H "Content-Type: application/json" \
  -d '{"name": "Mon Projet", "description": "Description du projet"}'

# Créer un agent
curl -X POST "http://localhost:5000/api/agents" \
  -H "Content-Type: application/json" \
  -d '{"type": "developer", "specialization": "Python"}'

# Assigner une tâche
curl -X POST "http://localhost:5000/api/tasks" \
  -H "Content-Type: application/json" \
  -d '{"agent_id": 1, "description": "Créer une API REST"}'
\`\`\`

### Interface CLI

\`\`\`bash
# Initialiser un nouveau projet
python main.py init-project --name "MonProjet" --type "web-app"

# Créer un agent spécialisé
python main.py create-agent --type developer --specialization python

# Lancer une tâche
python main.py run-task --description "Créer une API REST pour les utilisateurs"

# Surveiller les agents
python main.py monitor --follow

# Exporter un projet
python main.py export --project-id 1 --format zip
\`\`\`

## 📊 Surveillance et Monitoring

### Grafana Dashboards

Accédez à [http://localhost:3000](http://localhost:3000) (admin/admin) :

- **Vue d'ensemble système** : CPU, mémoire, disque
- **Performance agents** : Taux de completion, temps de réponse
- **Métriques projets** : Suivi des progrès, taux de succès
- **Métriques API** : Taux de requêtes, erreurs, latence

### Prometheus Metrics

Métriques disponibles sur [http://localhost:9090](http://localhost:9090) :

\`\`\`
# Métriques agents
agent_tasks_total{agent_type="developer", status="completed"}
agent_response_time_seconds{agent_type="tester"}
agent_memory_usage_bytes{agent_id="agent-123"}

# Métriques système
system_cpu_usage_percent
system_memory_usage_bytes
database_connections_active

# Métriques API
http_requests_total{method="POST", endpoint="/api/tasks"}
http_request_duration_seconds{method="GET", endpoint="/api/projects"}
\`\`\`

### Analyse des Logs

Dashboard Kibana sur [http://localhost:5601](http://localhost:5601) :

- **Suivi des erreurs** : Monitoring des erreurs en temps réel
- **Analyse de performance** : Détection des requêtes lentes
- **Activité utilisateur** : Patterns d'utilisation de l'API
- **Santé système** : Disponibilité des services

## 🔧 Configuration Avancée

### Scaling Horizontal

\`\`\`bash
# Augmenter le nombre de workers
docker-compose up -d --scale worker=5

# Monitoring des ressources
docker stats

# Logs en temps réel
docker-compose logs -f multiagent-system
\`\`\`

### Configuration des Modèles IA

\`\`\`yaml
# config/config.yaml
ai_models:
  default_provider: "openai"
  openai:
    model: "gpt-4"
    temperature: 0.7
    max_tokens: 2000
  anthropic:
    model: "claude-3-sonnet-20240229"
    temperature: 0.5
  google:
    model: "gemini-pro"
    temperature: 0.6
\`\`\`

### Optimisation Base de Données

\`\`\`sql
-- Ajouter des index pour de meilleures performances
CREATE INDEX idx_tasks_status_created ON tasks(status, created_at);
CREATE INDEX idx_agents_project_active ON agents(project_id, status);
CREATE INDEX idx_metrics_timestamp ON performance_metrics(timestamp);
\`\`\`

## 🧪 Tests

\`\`\`bash
# Lancer tous les tests
python -m pytest

# Tests avec couverture
python -m pytest --cov=. --cov-report=html

# Tests spécifiques
python -m pytest tests/test_agents.py

# Tests d'intégration
python -m pytest tests/integration/

# Tests de performance
python -m pytest tests/performance/ --benchmark-only
\`\`\`

## 🚨 Dépannage

### Problèmes Courants

#### 1. Problèmes de Connexion Base de Données
\`\`\`bash
# Vérifier le statut de PostgreSQL
docker-compose ps postgres

# Voir les logs de la base
docker-compose logs postgres

# Réinitialiser la base
docker-compose down -v
docker-compose up -d postgres
\`\`\`

#### 2. Échecs de Création d'Agents
\`\`\`bash
# Vérifier les clés API
echo $OPENAI_API_KEY

# Logs des agents
docker-compose logs multiagent-system | grep -i agent

# Test de création d'agent
curl -X POST http://localhost:5000/api/agents \
  -H "Content-Type: application/json" \
  -d '{"type": "developer", "specialization": "Python"}'
\`\`\`

#### 3. Problèmes de Mémoire
\`\`\`bash
# Surveiller l'utilisation mémoire
docker stats

# Augmenter les limites dans docker-compose.yml
deploy:
  resources:
    limits:
      memory: 4G
\`\`\`

### Mode Debug

\`\`\`bash
# Activer le debug
export MAS_DEBUG=true
export LOG_LEVEL=DEBUG

# Lancer avec debug
python main.py web --debug

# Ou avec Docker
docker-compose -f docker-compose.yml -f docker-compose.debug.yml up
\`\`\`

### Vérifications de Santé

\`\`\`bash
# Santé de l'application
curl http://localhost:8080/health

# Santé de la base de données
curl http://localhost:8080/health/database

# Santé Redis
curl http://localhost:8080/health/redis

# Santé de tous les services
curl http://localhost:8080/health/all
>>>>>>> f4b6ce38 (first commit)
\`\`\`

## 🔒 Sécurité

<<<<<<< HEAD
### Mesures de Protection
- ✅ **Chemins sécurisés** : Impossible de sortir du répertoire de base
- ✅ **Extensions filtrées** : Seuls les fichiers de code autorisés
- ✅ **Backups automatiques** avant toute modification
- ✅ **Timeouts** sur les commandes système
- ✅ **Validation** des entrées utilisateur
- ✅ **Logs détaillés** de toutes les opérations

### Dossiers Protégés
```python
FORBIDDEN_DIRS = {
    '/etc', '/usr', '/bin', '/sbin', '/boot',
    'C:\\Windows', 'C:\\Program Files'
}


Crée une application mobile complète en React Native avec la dernière version d'Expo.

Utilise le design Figma suivant comme unique source de vérité :
https://www.figma.com/design/E34Kd8U9YbGtth9Sk8A48h/SMH-Producteur?m=dev

Le projet doit être généré et tous les fichiers doivent être placés dans le répertoire `projects/commercial`.

Assure-toi de respecter les points suivants :
1.  Analyse toutes les pages du design Figma pour créer les écrans correspondants.
2.  Utilise TypeScript pour tous les composants et écrans.
3.  Utilise Tailwind CSS pour le style, en te basant sur les tokens de design (couleurs, polices) extraits du Figma.
4.  Extrais tous les assets graphiques (icônes, images) et place-les dans un dossier `assets` approprié.
5.  Implémente la navigation entre les écrans générés.


# figma_to_codeAIGenerator
=======
### Configuration de Production

\`\`\`env
# Variables de sécurité essentielles
SECRET_KEY=your-production-secret-key-very-long-and-random
JWT_SECRET_KEY=your-jwt-production-secret-key
ENVIRONMENT=production
DEBUG=false

# HTTPS
SSL_ENABLED=true
SSL_CERT_PATH=/etc/ssl/certs/cert.pem
SSL_KEY_PATH=/etc/ssl/private/key.pem
\`\`\`

### Fonctionnalités de Sécurité

- **Authentification JWT** : Auth sécurisée basée sur des tokens
- **Limitation de débit** : Prévention des abus d'API
- **Validation d'entrée** : Sanitisation complète des entrées
- **Configuration CORS** : Contrôle des requêtes cross-origin
- **Protection injection SQL** : Requêtes paramétrées
- **Prévention XSS** : Encodage de sortie et headers CSP

## 📈 Optimisation des Performances

### Stratégie de Cache

```python
# Configuration du cache Redis
CACHE_CONFIG = {
    'default_ttl': 3600,
    'max_size': 10000,
    'key_patterns': {
        'projects': 'project:{id}',
        'agents': 'agent:{id}',
        'tasks': 'task:{id}'
    }
}
>>>>>>> f4b6ce38 (first commit)
