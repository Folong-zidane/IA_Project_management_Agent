#!/bin/bash

# Script pour rassembler le code corrigé des fichiers clés
# liés à l'initialisation des agents et à la sauvegarde en base de données.

# --- Configuration ---
OUTPUT_FILE="agent_creation_fix.txt"
PROJECT_ROOT="."

# --- Liste des fichiers à corriger ---
FILES_TO_INCLUDE=(
    "agents/specialized/developer_agent.py"
    "agents/specialized/architect_agent.py"
    "agents/specialized/analyzer_agent.py"
    "agents/specialized/coordinator_agent.py"
    "agents/specialized/tester_agent.py"
    "agents/specialized/reviewer_agent.py"
    "core/project_manager.py"
    "persistence/models.py"
)

# --- Exécution ---
echo "# CONTEXTE DE CODE CORRIGÉ POUR LA CRÉATION D'AGENTS ET LA BDD - $(date)" > "$OUTPUT_FILE"
echo "" >> "$OUTPUT_FILE"

echo "🚀 Collecte des fichiers corrigés..."
echo " Fichier de sortie : $OUTPUT_FILE"
echo ""

for file_path in "${FILES_TO_INCLUDE[@]}"; do
    full_path="$PROJECT_ROOT/$file_path"
    if [ -f "$full_path" ]; then
        echo "  ✓ Ajout de : $file_path"
        echo "---" >> "$OUTPUT_FILE"
        echo "## 📄 Fichier : $file_path" >> "$OUTPUT_FILE"
        echo "" >> "$OUTPUT_FILE"
        echo "\`\`\`python" >> "$OUTPUT_FILE"
        cat "$full_path" >> "$OUTPUT_FILE"
        echo "" >> "$OUTPUT_FILE"
        echo "\`\`\`" >> "$OUTPUT_FILE"
        echo "" >> "$OUTPUT_FILE"
    else
        echo "  ⚠️  Attention : Fichier non trouvé, ignoré : $file_path"
    fi
done

echo ""
echo "✅  Collecte terminée."
echo " Le fichier '$OUTPUT_FILE' est prêt. Veuillez remplacer le contenu des fichiers listés."
echo " N'oubliez pas de vérifier les imports et les constructeurs."```

### Comment Utiliser

1.  **Créez et exécutez le script** `fix_agent_creation_and_db.sh` comme précédemment.
2.  **Ouvrez le fichier généré `agent_creation_fix.txt`**.
3.  **Remplacez l'intégralité du contenu** des fichiers suivants par les versions fournies dans le fichier texte :
    *   `agents/specialized/developer_agent.py`
    *   `agents/specialized/architect_agent.py`
    *   `agents/specialized/analyzer_agent.py`
    *   `agents/specialized/coordinator_agent.py`
    *   `agents/specialized/tester_agent.py`
    *   `agents/specialized/reviewer_agent.py`
    *   `core/project_manager.py`
    *   `persistence/models.py`
4.  Relancez votre application avec `./start.sh cli`.

Cette série de corrections est plus profonde et devrait enfin aligner la manière dont vos agents sont créés avec la manière dont la base de données sauvegarde les informations, résolvant ainsi la cascade d'erreurs.