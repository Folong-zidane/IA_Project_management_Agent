"""
Modular prompt system for dynamic prompt composition.
"""

from typing import Dict, List, Any, Optional, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
import re
from datetime import datetime
import json
from collections import defaultdict

from .base_prompts import BasePromptManager, PromptTemplate, PromptType, AgentRole


class PromptSection(Enum):
    """Sections of a modular prompt."""
    HEADER = "header"
    CONTEXT = "context"
    TASK = "task"
    CONSTRAINTS = "constraints"
    EXAMPLES = "examples"
    OUTPUT_FORMAT = "output_format"
    FOOTER = "footer"


@dataclass
class PromptModule:
    """A modular component of a prompt."""
    name: str
    section: PromptSection
    content: str
    priority: int = 1
    conditions: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    variables: List[str] = field(default_factory=list)
    max_tokens: Optional[int] = None
    
    def __post_init__(self):
        """Extract variables from content."""
        if not self.variables:
            self.variables = self._extract_variables()
    
    def _extract_variables(self) -> List[str]:
        """Extract variable names from content."""
        pattern = r'\{([^}]+)\}'
        return list(set(re.findall(pattern, self.content)))
    
    def should_include(self, context: Dict[str, Any]) -> bool:
        """Check if module should be included based on conditions."""
        if not self.conditions:
            return True
        
        for condition in self.conditions:
            if not self._evaluate_condition(condition, context):
                return False
        return True
    
    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        """Evaluate a condition string."""
        try:
            if "==" in condition:
                key, value = condition.split("==", 1)
                return str(context.get(key.strip())) == value.strip()
            elif "!=" in condition:
                key, value = condition.split("!=", 1)
                return str(context.get(key.strip())) != value.strip()
            elif " in " in condition:
                key, values = condition.split(" in ", 1)
                return str(context.get(key.strip())) in [v.strip() for v in values.strip("[]").split(",")]
            elif "exists" in condition:
                key = condition.replace("exists", "").strip()
                return key in context and context[key] is not None
            return True
        except Exception:
            return False
    
    def render(self, context: Dict[str, Any]) -> str:
        """Render module content with context."""
        try:
            return self.content.format(**context)
        except KeyError as e:
            missing_key = str(e).strip("'")
            return f"[Missing context: {missing_key}]"


class ModularPromptSystem:
    """System for building prompts from modular components."""
    
    def __init__(self, base_manager: BasePromptManager):
        self.base_manager = base_manager
        self.modules: Dict[str, PromptModule] = {}
        self.section_order = [
            PromptSection.HEADER, PromptSection.CONTEXT, PromptSection.TASK,
            PromptSection.CONSTRAINTS, PromptSection.EXAMPLES,
            PromptSection.OUTPUT_FORMAT, PromptSection.FOOTER
        ]
        self._load_default_modules()
    
    def _load_default_modules(self):
        """Load default prompt modules."""
        # Header modules
        self.add_module(PromptModule(
            name="role_header", section=PromptSection.HEADER,
            content="You are a {agent_role} working on the {project_name} project.",
            priority=10
        ))
        self.add_module(PromptModule(
            name="expertise_header", section=PromptSection.HEADER,
            content="Your expertise includes: {expertise_areas}",
            priority=8, conditions=["expertise_areas exists"]
        ))
        
        # Context modules
        self.add_module(PromptModule(
            name="project_context", section=PromptSection.CONTEXT,
            content="PROJECT CONTEXT:\n- Name: {project_name}\n- Type: {project_type}\n- Phase: {current_phase}\n- Progress: {completion_percentage}%\n- Tech Stack: {tech_stack}",
            priority=10
        ))
        self.add_module(PromptModule(
            name="file_context", section=PromptSection.CONTEXT,
            content="CURRENT FILES:\n{file_list}\n\nRECENT CHANGES:\n{recent_changes}",
            priority=8, conditions=["file_list exists"]
        ))
        
        # Task modules
        self.add_module(PromptModule(
            name="primary_task", section=PromptSection.TASK,
            content="PRIMARY TASK:\n{task_description}\n\nREQUIREMENTS:\n{requirements}",
            priority=10
        ))
        
        # Output format modules
        self.add_module(PromptModule(
            name="code_output_format", section=PromptSection.OUTPUT_FORMAT,
            content="OUTPUT FORMAT:\nPlease provide your response in the following format:\n1. Analysis and approach\n2. Complete code implementation\n3. Testing strategy\n4. Documentation",
            priority=8, conditions=["task_type==code_generation"]
        ))
    
    def add_module(self, module: PromptModule):
        """Add a module to the system."""
        self.modules[module.name] = module
    
    def get_module(self, name: str) -> Optional[PromptModule]:
        """Get module by name."""
        return self.modules.get(name)
    
    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count for text."""
        if not text:
            return 0
        return len(text) // 4
        
    def build_prompt(self, context: Dict[str, Any], 
                    included_modules: Optional[List[str]] = None,
                    excluded_modules: Optional[List[str]] = None,
                    max_tokens: Optional[int] = None) -> str:
        """Build a complete prompt from modules."""
        modules_to_use = []
        for module in self.modules.values():
            if excluded_modules and module.name in excluded_modules:
                continue
            if (included_modules and module.name in included_modules) or \
               (not included_modules and module.should_include(context)):
                modules_to_use.append(module)
        
        modules_to_use.sort(key=lambda m: (self.section_order.index(m.section), -m.priority))
        
        prompt_sections = defaultdict(list)
        current_tokens = 0
        
        for module in modules_to_use:
            module_content = module.render(context)
            module_tokens = self._estimate_tokens(module_content)
            
            if max_tokens and (current_tokens + module_tokens > max_tokens):
                if module.priority < 5:
                    available_tokens = max_tokens - current_tokens
                    if available_tokens > 50:
                        module_content = self._truncate_content(module_content, available_tokens)
                        prompt_sections[module.section].append(module_content)
                break
            
            current_tokens += module_tokens
            prompt_sections[module.section].append(module_content)

        final_prompt_parts = []
        for section in self.section_order:
            if prompt_sections[section]:
                final_prompt_parts.append("\n".join(prompt_sections[section]))
        
        return "\n\n".join(final_prompt_parts)

    def build_role_specific_prompt(self, project_id: str, role: AgentRole, context: Dict[str, Any],
                                 task_type: Optional[str] = None, **kwargs) -> str:
        """Build a prompt specific to an agent role."""
        enhanced_context = context.copy()
        enhanced_context.update({
            'project_id': project_id,
            'agent_role': role.value,
            'task_type': task_type,
            **kwargs
        })
        
        role_modules = [
            module.name for module in self.modules.values()
            if f"role=={role.value}" in module.conditions or not any("role==" in cond for cond in module.conditions)
        ]
        
        return self.build_prompt(
            context=enhanced_context, 
            included_modules=role_modules
        )
    
    def optimize_prompt_for_tokens(self, context: Dict[str, Any],
                                 max_tokens: int) -> str:
        """Build an optimized prompt within token limits."""
        return self.build_prompt(context, max_tokens=max_tokens)
    
    def _truncate_content(self, content: str, max_tokens: int) -> str:
        """Truncate content to fit within token limit."""
        max_chars = max_tokens * 4
        if len(content) <= max_chars:
            return content
        
        truncated_at_sentence = " ".join(content[:max_chars].split()[:-1])
        return truncated_at_sentence + "..."
    
    def analyze_module_usage(self, contexts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze module usage patterns across multiple contexts."""
        usage_stats: Dict[str, Dict[str, Any]] = {}
        
        for context in contexts:
            for module in self.modules.values():
                if module.should_include(context):
                    usage_stats[module.name]['count'] += 1
                    content = module.render(context)
                    usage_stats[module.name]['tokens'].append(self._estimate_tokens(content))
        
        analysis = {}
        for name, data in usage_stats.items():
            analysis[name] = {
                'usage_count': data['count'],
                'average_tokens': sum(data['tokens']) / len(data['tokens']) if data['tokens'] else 0
            }
        
        return analysis
    
    def export_modules(self, file_path: str):
        """Export modules to JSON file."""
        data = {
            name: {
                'name': module.name,
                'section': module.section.value,
                'content': module.content,
                'priority': module.priority,
                'conditions': module.conditions,
                'dependencies': module.dependencies,
                'variables': module.variables,
                'max_tokens': module.max_tokens
            }
            for name, module in self.modules.items()
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)