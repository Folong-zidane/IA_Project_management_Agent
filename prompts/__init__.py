"""
Prompts module for the multi-agent system.
Handles prompt templates, context injection, and optimization.
"""

from prompts.base_prompts import BasePromptManager, PromptTemplate
from prompts.modular_prompts import ModularPromptSystem
from prompts.context_injection import ContextInjector
from prompts.prompt_optimizer import PromptOptimizer

__all__ = [
    'BasePromptManager',
    'PromptTemplate', 
    'ModularPromptSystem',
    'ContextInjector',
    'PromptOptimizer'
]
