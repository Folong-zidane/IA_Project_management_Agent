#!/bin/bash

# check_functions.sh - Analyseur de cohérence des fonctions Python/Django

# Configuration
PROJECT_DIR="${1:-.}"
OUTPUT_FILE="function_analysis_report.md"
TEMP_DIR="/tmp/function_checker_$$"
MODEL="deepseek-coder:latest"

# Couleurs pour l'affichage
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# Répertoires à exclure
EXCLUDE_DIRS=(
    "venv"
    "env"
    ".venv"
    "virtualenv"
    "__pycache__"
    ".git"
    ".svn"
    ".hg"
    "node_modules"
    "migrations"
    ".pytest_cache"
    ".tox"
    "htmlcov"
    "dist"
    "build"
    "*.egg-info"
    ".idea"
    ".vscode"
    "bin"
    "lib"
    "lib64"
    "include"
    "share"
    "static"
    "media"
    ".mypy_cache"
    ".coverage"
    "docs"
    "_build"
)

# Fichiers à exclure
EXCLUDE_FILES=(
    "*.pyc"
    "*.pyo"
    "*.pyd"
    ".DS_Store"
    "*.so"
    "*.dylib"
    "*.dll"
    "*.log"
    "*.pot"
    "*.mo"
    "*.db"
    "*.sqlite3"
    "*.sqlite"
    "manage.py"
    "setup.py"
    "wsgi.py"
    "asgi.py"
    "__init__.py"
    "settings*.py"
    "urls.py"
    "admin.py"
    "apps.py"
    "tests.py"
    "test_*.py"
    "*_test.py"
    "conftest.py"
)

# Fonction pour écrire dans le fichier ET afficher
write_output() {
    echo "$1" | tee -a "$OUTPUT_FILE"
}

# Vérifier qu'Ollama est installé
if ! command -v ollama &> /dev/null; then
    echo -e "${RED}Erreur: Ollama n'est pas installé${NC}"
    exit 1
fi

# Vérifier que le modèle est disponible
echo -e "${BLUE}Vérification du modèle DeepSeek...${NC}"
if ! ollama list | grep -q "$MODEL"; then
    echo -e "${YELLOW}Le modèle $MODEL n'est pas installé. Installation en cours...${NC}"
    ollama pull $MODEL
fi

# Créer le répertoire temporaire
mkdir -p "$TEMP_DIR"

# Construire la commande find avec les exclusions
build_find_command() {
    local find_cmd="find $PROJECT_DIR -name '*.py' -type f"
    
    # Ajouter les exclusions de répertoires
    for dir in "${EXCLUDE_DIRS[@]}"; do
        find_cmd="$find_cmd -not -path '*/$dir/*'"
    done
    
    # Ajouter les exclusions de fichiers
    for file in "${EXCLUDE_FILES[@]}"; do
        find_cmd="$find_cmd -not -name '$file'"
    done
    
    echo "$find_cmd"
}

# Initialiser le fichier de rapport
echo -e "${GREEN}Analyse du projet: $PROJECT_DIR${NC}"
echo -e "${BLUE}Exclusions activées pour: venv, __pycache__, migrations, etc.${NC}"

# Créer l'en-tête du rapport
cat > "$OUTPUT_FILE" << EOF
# Rapport d'analyse des fonctions
Date: $(date)
Projet: $PROJECT_DIR
Model: $MODEL

---

EOF

# Fonction pour vérifier si un fichier doit être exclu
should_exclude_file() {
    local file=$1
    local filename=$(basename "$file")
    
    # Vérifier les patterns d'exclusion
    for pattern in "${EXCLUDE_FILES[@]}"; do
        if [[ "$filename" == $pattern ]]; then
            return 0
        fi
    done
    
    # Vérifier si c'est un fichier de test
    if [[ "$filename" =~ ^test_ ]] || [[ "$filename" =~ _test\.py$ ]]; then
        return 0
    fi
    
    # Vérifier si c'est un fichier de configuration Django standard
    if [[ "$filename" =~ ^(settings|urls|wsgi|asgi|manage)\.py$ ]]; then
        return 0
    fi
    
    return 1
}

# Fonction pour extraire les définitions de fonctions
extract_functions() {
    local file=$1
    # Extraire les fonctions mais ignorer les méthodes spéciales Python
    grep -n "^def \|^    def \|^        def " "$file" 2>/dev/null | \
    grep -v "__init__\|__str__\|__repr__\|__unicode__\|__enter__\|__exit__" | \
    while read -r line; do
        echo "$file:$line"
    done
}

# Fonction pour analyser une fonction avec DeepSeek
analyze_function() {
    local file=$1
    local function_name=$2
    local function_content=$3
    
    # Ignorer les fonctions de test
    if [[ "$function_name" =~ ^test_ ]] || [[ "$function_name" == "setUp" ]] || [[ "$function_name" == "tearDown" ]]; then
        return
    fi
    
    echo -e "${CYAN}  → Analyse avec DeepSeek...${NC}"
    
    # Créer un prompt simplifié
    cat > "$TEMP_DIR/prompt.txt" << EOF
Analyse cette fonction Python et trouve où elle est utilisée dans ces fichiers.
Vérifie si les appels sont corrects.

Fonction:
$function_content

Fichiers du projet (extraits):
EOF

    # Ajouter quelques fichiers pertinents (limité pour la performance)
    local file_count=0
    eval "$(build_find_command)" | while read -r py_file && [ $file_count -lt 10 ]; do
        if [ "$py_file" != "$file" ] && ! should_exclude_file "$py_file"; then
            echo -e "\n--- $py_file ---" >> "$TEMP_DIR/prompt.txt"
            grep -n "$function_name" "$py_file" 2>/dev/null | head -20 >> "$TEMP_DIR/prompt.txt"
            ((file_count++))
        fi
    done

    cat >> "$TEMP_DIR/prompt.txt" << EOF

Réponds brièvement:
1. Où cette fonction est-elle appelée?
2. Y a-t-il des erreurs d'appel (mauvais arguments)?
3. Suggestions de correction si nécessaire
EOF

    # Appeler DeepSeek avec timeout
    local response=$(timeout 20 ollama run $MODEL < "$TEMP_DIR/prompt.txt" 2>/dev/null)
    
    if [ -n "$response" ]; then
        write_output ""
        write_output "## Fonction: \`$function_name\`"
        write_output "**Fichier:** \`$file\`"
        write_output ""
        write_output "\`\`\`python"
        write_output "$function_content"
        write_output "\`\`\`"
        write_output ""
        write_output "### Analyse:"
        write_output "$response"
        write_output ""
        write_output "---"
        
        echo -e "${GREEN}  ✓ Analyse complétée${NC}"
    else
        echo -e "${YELLOW}  ⚠ Timeout ou pas de réponse${NC}"
    fi
}

# Compter les fichiers à analyser
echo -e "${BLUE}Recherche des fichiers Python à analyser...${NC}"
total_files=$(eval "$(build_find_command)" | wc -l)
echo -e "${GREEN}Fichiers trouvés: $total_files${NC}"

if [ "$total_files" -eq 0 ]; then
    echo -e "${RED}Aucun fichier Python pertinent trouvé!${NC}"
    exit 1
fi

current_file=0
functions_analyzed=0

# Parcourir tous les fichiers Python pertinents
eval "$(build_find_command)" | while read -r file; do
    current_file=$((current_file + 1))
    
    # Ignorer les fichiers selon nos règles
    if should_exclude_file "$file"; then
        continue
    fi
    
    echo -e "\n${YELLOW}[$current_file/$total_files] Analyse de: $file${NC}"
    
    # Compter les fonctions dans ce fichier
    function_count=$(extract_functions "$file" | wc -l)
    
    if [ "$function_count" -eq 0 ]; then
        echo -e "${BLUE}  Aucune fonction à analyser${NC}"
        continue
    fi
    
    echo -e "${BLUE}  Fonctions trouvées: $function_count${NC}"
    
    # Extraire et analyser les fonctions
    while IFS= read -r line; do
        if [[ $line =~ def[[:space:]]+([a-zA-Z_][a-zA-Z0-9_]*) ]]; then
            function_name="${BASH_REMATCH[1]}"
            
            # Extraire le numéro de ligne
            line_num=$(echo "$line" | grep -oE ':[0-9]+:' | tr -d ':' | head -1)
            
            # Extraire le contenu de la fonction
            function_content=$(awk -v start="$line_num" '
                NR >= start {
                    if (NR == start) {
                        indent = match($0, /[^ ]/)
                        if (indent == 0) indent = 1
                        print $0
                        in_function = 1
                        next
                    }
                    if (in_function) {
                        current_indent = match($0, /[^ ]/)
                        if (current_indent == 0) current_indent = 999
                        if (current_indent <= indent && $0 !~ /^[[:space:]]*$/) {
                            exit
                        }
                        print $0
                    }
                }
            ' "$file" | head -50)  # Limiter à 50 lignes
            
            if [ -n "$function_content" ]; then
                echo -e "${GREEN}  → Fonction: $function_name${NC}"
                analyze_function "$file" "$function_name" "$function_content"
                ((functions_analyzed++))
                
                # Afficher le nombre de fonctions analysées
                echo -e "${BLUE}  Total analysé jusqu'à présent: $functions_analyzed fonctions${NC}"
            fi
        fi
    done < <(extract_functions "$file")
done

# Ajouter un résumé final
write_output ""
write_output "## Résumé de l'analyse"
write_output ""
write_output "- **Fichiers scannés:** $total_files"
write_output "- **Fonctions analysées:** $functions_analyzed"
write_output "- **Date:** $(date)"
write_output ""

# Nettoyer
rm -rf "$TEMP_DIR"

echo -e "\n${GREEN}═══════════════════════════════════════${NC}"
echo -e "${GREEN}Analyse terminée!${NC}"
echo -e "${GREEN}Rapport sauvegardé dans: ${YELLOW}$OUTPUT_FILE${NC}"
echo -e "${GREEN}═══════════════════════════════════════${NC}"

# Afficher les dernières lignes du rapport
echo -e "\n${CYAN}Aperçu du rapport:${NC}"
tail -20 "$OUTPUT_FILE"

exit 0