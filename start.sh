#!/bin/bash

<<<<<<< HEAD
# Script de démarrage corrigé pour le Framework de Développement IA

# Fonction pour nettoyer les processus en arrière-plan à la sortie
cleanup() {
    echo ""
    echo "🛑 Arrêt des services..."
    # Tuer tous les processus enfants de ce script
    pkill -P $$
    # Attendre un instant pour s'assurer que les ports sont libérés
    sleep 1
    echo "✅ Services arrêtés."
    exit 0
}

# Intercepter CTRL+C et appeler la fonction cleanup
trap cleanup SIGINT

# Activer l'environnement virtuel Python
echo "🐍 Activation de l'environnement virtuel Python..."
source venv/bin/activate

# Démarrer le backend Python (FastAPI) avec Uvicorn
echo "🔥 Démarrage du backend Python sur le port 5000..."
uvicorn backend.main:app --host 0.0.0.0 --port 5000 --reload &
BACKEND_PID=$!

# Démarrer l'interface Next.js
echo "🎨 Démarrage de l'interface Next.js sur le port 3000..."
# Spécifier le port pour éviter les conflits
npm run dev -- -p 3000 &
FRONTEND_PID=$!


echo ""
echo "=========================================="
echo "🚀 Démarrage du Framework de Développement IA"
echo "=========================================="
echo "✅ Tous les services sont lancés."
echo "   Backend API: http://localhost:5000"
echo "   Frontend UI: http://localhost:3000"
echo "------------------------------------------"
echo "Appuyez sur CTRL+C pour arrêter tous les services."
echo ""

# Attendre que les processus en arrière-plan se terminent
wait $BACKEND_PID
wait $FRONTEND_PID
=======
# Script pour initialiser et lancer le système multi-agents
# Assure que l'environnement virtuel est créé et que les dépendances sont installées.

# Arrête le script si une commande échoue
set -e

VENV_DIR="venv"
PYTHON_CMD="python3"

# Vérifie si python3 est disponible
if ! command -v $PYTHON_CMD &> /dev/null
then
    echo "❌ Erreur: python3 n'est pas installé ou non trouvé dans le PATH."
    exit 1
fi

echo "🐍 Vérification de l'environnement virtuel..."

# Crée l'environnement virtuel s'il n'existe pas
if [ ! -d "$VENV_DIR" ]; then
    echo "🔧 Création de l'environnement virtuel dans './$VENV_DIR'..."
    $PYTHON_CMD -m venv $VENV_DIR
    echo "✅ Environnement virtuel créé."
fi

# Active l'environnement virtuel
source "$VENV_DIR/bin/activate"
echo "✅ Environnement virtuel activé."

echo "📦 Installation des dépendances depuis requirements.txt..."
pip install -r requirements.txt
echo "✅ Dépendances installées."

# Optionnel: Installer les dépendances de développement et de monitoring
# echo "📦 Installation des dépendances optionnelles (dev, monitoring)..."
# pip install .[dev,monitoring]
# echo "✅ Dépendances optionnelles installées."


# La création de la base de données et des tables est gérée automatiquement
# par SQLAlchemy via core/database_manager.py et persistence/models.py
# lors du premier lancement.
echo "🗃️ La base de données sera initialisée si elle n'existe pas."

# Vérifie si un mode de lancement a été fourni
if [ -z "$1" ]; then
    echo "🚀 Lancement en mode Interface en Ligne de Commande (CLI) par défaut."
    MODE="cli"
else
    MODE=$1
fi

# Lance l'application dans le mode choisi
if [ "$MODE" == "web" ]; then
    echo "🌐 Lancement de l'interface WEB sur http://0.0.0.0:8000..."
    echo "   (Utilisez Ctrl+C pour arrêter)"
    $PYTHON_CMD main.py web
elif [ "$MODE" == "cli" ]; then
    echo "⌨️  Lancement de l'interface en Ligne de Commande (CLI)..."
    $PYTHON_CMD main.py cli
elif [ "$MODE" == "test" ]; then
    echo "🧪 Lancement des tests..."
    # La logique de test est commentée dans main.py, mais si elle était activée :
    # $PYTHON_CMD main.py test
    echo "   (La logique de test doit être implémentée dans main.py)"
    pytest
else
    echo "❌ Mode de lancement non valide: '$MODE'"
    echo "   Modes disponibles: 'web', 'cli', 'test'"
    exit 1
fi

# Désactive l'environnement virtuel à la sortie
deactivate
>>>>>>> db3ff469 (first commit)
