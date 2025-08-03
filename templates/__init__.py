"""
Templates module for predefined agent templates and project scaffolding.
"""

from .agent_templates import (
    AgentTemplate,
    DeveloperTemplate,
    ArchitectTemplate,
    AnalyzerTemplate,
    CoordinatorTemplate,
    TesterTemplate,
    ReviewerTemplate,
    get_template_by_name,
    list_available_templates
)

__all__ = [
    'AgentTemplate',
    'DeveloperTemplate',
    'ArchitectTemplate',
    'AnalyzerTemplate',
    'CoordinatorTemplate',
    'TesterTemplate',
    'ReviewerTemplate',
    'get_template_by_name',
    'list_available_templates'
]
