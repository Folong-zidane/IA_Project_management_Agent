"""
Interface module for the Multi-Agent System.
Provides CLI, web interface, and project wizard functionality.
"""

from interface.cli import CLI
from interface.web_interface import WebInterface
from interface.project_wizard import ProjectWizard

__all__ = ['CLI', 'WebInterface', 'ProjectWizard']
