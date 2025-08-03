#!/usr/bin/env python3
"""
Point d'entrée principal du système multi-agents
"""
import sys
import os
import asyncio
from pathlib import Path

# Ajouter le répertoire racine au path
sys.path.insert(0, str(Path(__file__).parent))

from interface.cli import CLI
from interface.web_interface import WebInterface
from config.settings import Settings
from dotenv import load_dotenv

script_dir = Path(__file__).parent.absolute()
os.chdir(script_dir)
load_dotenv()

if not os.getenv("OPENAI_API_KEY"):
    print("⚠️  Warning: OPENAI_API_KEY not found in environment variables")
    print("Please ensure your .env file contains: OPENAI_API_KEY=your-api-key-here")

project_root = Path(__file__).parent.resolve()
def main():
    """Point d'entrée principal"""
    if len(sys.argv) < 2:
        print("Usage: python main.py [cli|web|test]")
        sys.exit(1)
    
    mode = sys.argv[1].lower()
    
    if mode == "cli":
        # Lancer l'interface CLI
        cli = CLI()
        cli.run()
    elif mode == "web":
        # --- DÉBUT DE LA CORRECTION ---
        # Lancer l'interface web en utilisant sa propre méthode run()
        # Cela garantit que le serveur SocketIO est démarré correctement.
        web_app = WebInterface(host="0.0.0.0", port=8001, debug=True)
        web_app.run()
        # --- FIN DE LA CORRECTION ---
    elif mode == "test":
        # Mode test
        #from tests.test_runner import run_all_tests
        #run_all_tests()
        print("Mode test non implémenté dans ce script.")

    else:
        print(f"Mode inconnu: {mode}")
        sys.exit(1)

if __name__ == "__main__":
    main()