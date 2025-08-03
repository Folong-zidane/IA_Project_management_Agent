#!/bin/bash

# Script pour rassembler le code de l'interface CLI et de ses dépendances directes
# afin de faciliter sa mise à jour et son analyse.

# --- Amélioration : S'assurer que le script s'exécute toujours depuis son propre répertoire ---
# Cela le rend plus robuste, peu importe d'où vous l'appelez.
cd "$(dirname "$0")" || exit

# --- Configuration ---
OUTPUT_FILE="cli_update_context.txt"
PROJECT_ROOT="." # Maintenant, nous sommes certains d'être à la racine du projet

# --- Liste des fichiers à inclure ---
# Cette liste est basée sur l'analyse de 'interface/cli.py' et des fichiers
# nécessaires pour comprendre son fonctionnement.
FILES_TO_INCLUDE=(
    # Le point d'entrée qui utilise le CLI
    "main.py"

    # Le fichier principal du CLI
    "interface/cli.py"

    # Les principaux managers utilisés par le CLI
    "core/project_manager.py"
    "agents/registry.py"
    "agents/factory.py"
    "core/context_manager.py"
    "context/project_context.py"
    "context/snapshot_manager.py"
    "monitoring/performance_monitor.py"

    # Les modèles de données sont essentiels pour comprendre les objets manipulés
    "persistence/database.py"
    "persistence/models.py"
    "core/models.py"
)

# --- Exécution du Script ---

# Initialise le fichier de sortie
echo "# CONTEXTE DE CODE POUR LA MISE À JOUR DE L'INTERFACE CLI - $(date)" > "$OUTPUT_FILE"
echo "# Ce fichier contient le code de cli.py et de ses dépendances pertinentes." >> "$OUTPUT_FILE"
echo "" >> "$OUTPUT_FILE"

echo "🚀 Lancement de la collecte des fichiers pour le contexte du CLI..."
echo " Fichier de sortie : $OUTPUT_FILE"
echo ""

# Parcourt la liste et ajoute le contenu de chaque fichier
for file_path in "${FILES_TO_INCLUDE[@]}"; do
    full_path="$PROJECT_ROOT/$file_path"
    if [ -f "$full_path" ]; then
        echo "  ✓ Ajout de : $file_path"
        
        # Ajoute un en-tête pour chaque fichier dans le fichier de sortie
        echo "---" >> "$OUTPUT_FILE"
        echo "## 📄 Fichier : $file_path" >> "$OUTPUT_FILE"
        echo "" >> "$OUTPUT_FILE"
        echo "\`\`\`python" >> "$OUTPUT_FILE"
        
        # Ajoute le contenu du fichier
        cat "$full_path" >> "$OUTPUT_FILE"
        
        echo "" >> "$OUTPUT_FILE"
        echo "\`\`\`" >> "$OUTPUT_FILE"
        echo "" >> "$OUTPUT_FILE"
    else
        echo "  ⚠️  Attention : Fichier non trouvé, ignoré : $file_path"
    fi
done

# --- Amélioration : Ajout d'un résumé pour l'IA à la fin du fichier ---
echo "---" >> "$OUTPUT_FILE"
echo "## 🤖 RÉSUMÉ POUR L'IA" >> "$OUTPUT_FILE"
echo "" >> "$OUTPUT_FILE"
echo "Ce fichier a été généré pour fournir un contexte complet pour la mise à jour de \`interface/cli.py\`." >> "$OUTPUT_FILE"
echo "Il inclut :" >> "$OUTPUT_FILE"
echo "- Le code du CLI lui-même (\`interface/cli.py\`)." >> "$OUTPUT_FILE"
echo "- Les principaux managers qu'il utilise pour interagir avec le système (ProjectManager, AgentRegistry, etc.)." >> "$OUTPUT_FILE"
echo "- Les modèles de données (Project, Agent, etc.) pour comprendre les structures de données manipulées." >> "$OUTPUT_FILE"

echo ""
echo "✅  Collecte terminée avec succès !"
echo " Le fichier '$OUTPUT_FILE' a été généré et est prêt pour analyse."