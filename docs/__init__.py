"""
Documentation Module for Multi-Agent System
"""

from pathlib import Path
import logging

logger = logging.getLogger(__name__)

# Documentation paths
DOCS_DIR = Path(__file__).parent
API_DOCS_DIR = DOCS_DIR / "api"
USER_DOCS_DIR = DOCS_DIR / "user"
DEV_DOCS_DIR = DOCS_DIR / "developer"

# Create documentation directories
for doc_dir in [API_DOCS_DIR, USER_DOCS_DIR, DEV_DOCS_DIR]:
    doc_dir.mkdir(parents=True, exist_ok=True)

def generate_documentation():
    """Generate all documentation"""
    from .doc_generator import DocumentationGenerator
    
    generator = DocumentationGenerator()
    generator.generate_all_docs()
    logger.info("Documentation generated successfully")

def get_docs_path(doc_type: str = "user") -> Path:
    """Get documentation path by type"""
    paths = {
        "api": API_DOCS_DIR,
        "user": USER_DOCS_DIR,
        "developer": DEV_DOCS_DIR,
        "dev": DEV_DOCS_DIR
    }
    
    return paths.get(doc_type, USER_DOCS_DIR)
