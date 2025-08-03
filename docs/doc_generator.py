# docs/doc_generator.py
"""
Générateur de documentation pour le système multi-agents.
"""

import logging
from pathlib import Path

# Récupérer les chemins depuis le __init__ du module
from . import API_DOCS_DIR, USER_DOCS_DIR, DEV_DOCS_DIR

logger = logging.getLogger(__name__)

class DocumentationGenerator:
    """
    Génère la documentation pour les différentes parties du système.
    """
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.api_docs_path = API_DOCS_DIR
        self.user_docs_path = USER_DOCS_DIR
        self.dev_docs_path = DEV_DOCS_DIR
        
    def generate_all_docs(self):
        """
        Génère toutes les documentations (API, utilisateur, développeur).
        """
        logger.info("Starting documentation generation...")
        
        self._generate_api_docs()
        self._generate_user_guide()
        self._generate_developer_docs()
        
        logger.info("Documentation generation completed.")
        
    def _generate_api_docs(self):
        """
        Génère la documentation de l'API (placeholder).
        """
        api_doc_file = self.api_docs_path / "overview.md"
        
        with open(api_doc_file, 'w', encoding='utf-8') as f:
            f.write("# API Documentation\n\n")
            f.write("Cette documentation couvre tous les endpoints de l'API du système.\n\n")
            f.write("## Endpoints\n\n")
            f.write("- `/api/projects`\n")
            f.write("- `/api/agents`\n")
            f.write("- `/api/tasks`\n")
            
        logger.info(f"API documentation generated at {api_doc_file}")
    
    def _generate_user_guide(self):
        """
        Génère le guide utilisateur (placeholder).
        """
        user_guide_file = self.user_docs_path / "getting_started.md"
        
        with open(user_guide_file, 'w', encoding='utf-8') as f:
            f.write("# Guide de Démarrage Rapide\n\n")
            f.write("Bienvenue dans le système multi-agents.\n\n")
            f.write("## Installation\n\n")
            f.write("```bash\n")
            f.write("pip install -r requirements.txt\n")
            f.write("```\n\n")
            f.write("## Lancement\n\n")
            f.write("```bash\n")
            f.write("python main.py cli\n")
            f.write("```\n")
            
        logger.info(f"User guide generated at {user_guide_file}")
        
    def _generate_developer_docs(self):
        """
        Génère la documentation pour les développeurs (placeholder).
        """
        dev_doc_file = self.dev_docs_path / "architecture.md"
        
        with open(dev_doc_file, 'w', encoding='utf-8') as f:
            f.write("# Architecture du Système\n\n")
            f.write("Ce document décrit l'architecture globale du système multi-agents.\n\n")
            f.write("## Modules Principaux\n\n")
            f.write("- **Core**: Cœur du système.\n")
            f.write("- **Agents**: Gestion des agents.\n")
            f.write("- **Interface**: Interfaces utilisateur (CLI, Web).\n")
            
        logger.info(f"Developer documentation generated at {dev_doc_file}")