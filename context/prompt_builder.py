"""
Dynamic Prompt Builder with Context Injection
Constructs intelligent prompts with relevant context for different agents and tasks.
"""

import json
import re
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
import logging
from enum import Enum

from .project_context import ProjectContextManager
from .file_context import FileContextManager
from .dependency_tracker import DependencyTracker

logger = logging.getLogger(__name__)

class PromptType(Enum):
    """Types of prompts that can be generated."""
    ANALYSIS = "analysis"
    DEVELOPMENT = "development"
    REVIEW = "review"
    TESTING = "testing"
    ARCHITECTURE = "architecture"
    DEBUGGING = "debugging"
    DOCUMENTATION = "documentation"
    REFACTORING = "refactoring"

class ContextPriority(Enum):
    """Priority levels for context inclusion."""
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4

@dataclass
class ContextItem:
    """Represents a piece of context with metadata."""
    content: str
    type: str
    priority: ContextPriority
    relevance_score: float
    source: str
    timestamp: datetime
    tokens_estimate: int

@dataclass
class PromptTemplate:
    """Template for generating prompts."""
    name: str
    type: PromptType
    base_template: str
    context_sections: List[str]
    max_tokens: int
    required_context: List[str]
    optional_context: List[str]

class PromptBuilder:
    """
    Builds dynamic prompts with intelligent context injection.
    """
    
    def __init__(self, project_context: ProjectContextManager, dependency_tracker: DependencyTracker,file_context: FileContextManager):
        self.project_context = project_context
        self.file_context = file_context
        self.dependency_tracker = dependency_tracker
        self.templates = {}
        self.context_cache = {}
        self.load_default_templates()
    
    def load_default_templates(self):
        """Load default prompt templates."""
        self.templates = {
            PromptType.ANALYSIS: PromptTemplate(
                name="Code Analysis",
                type=PromptType.ANALYSIS,
                base_template="""
You are an expert code analyst. Analyze the following code and provide insights.

## Project Context
{project_overview}

## Current Task
{task_description}

## Code to Analyze
{target_code}

## Related Context
{related_context}

## Dependencies
{dependencies}

Please provide:
1. Code quality assessment
2. Potential issues or improvements
3. Architecture recommendations
4. Performance considerations
""",
                context_sections=["project_overview", "task_description", "target_code", "related_context", "dependencies"],
                max_tokens=4000,
                required_context=["target_code"],
                optional_context=["related_context", "dependencies"]
            ),
            
            PromptType.DEVELOPMENT: PromptTemplate(
                name="Code Development",
                type=PromptType.DEVELOPMENT,
                base_template="""
You are an expert software developer. Implement the requested functionality.

## Project Context
{project_overview}

## Architecture Guidelines
{architecture_decisions}

## Requirements
{requirements}

## Existing Code Context
{existing_code}

## Dependencies and Imports
{dependencies}

## Technical Constraints
{constraints}

Please implement:
1. Clean, maintainable code
2. Follow project patterns and conventions
3. Include appropriate error handling
4. Add necessary documentation
5. Consider performance and security
""",
                context_sections=["project_overview", "architecture_decisions", "requirements", "existing_code", "dependencies", "constraints"],
                max_tokens=6000,
                required_context=["requirements"],
                optional_context=["existing_code", "dependencies", "constraints"]
            ),
            
            PromptType.REVIEW: PromptTemplate(
                name="Code Review",
                type=PromptType.REVIEW,
                base_template="""
You are an expert code reviewer. Review the following code changes.

## Project Context
{project_overview}

## Code Changes
{code_changes}

## Related Files
{related_files}

## Quality Standards
{quality_standards}

## Previous Issues
{previous_issues}

Please review for:
1. Code quality and maintainability
2. Security vulnerabilities
3. Performance implications
4. Adherence to project standards
5. Test coverage adequacy
""",
                context_sections=["project_overview", "code_changes", "related_files", "quality_standards", "previous_issues"],
                max_tokens=5000,
                required_context=["code_changes"],
                optional_context=["related_files", "quality_standards", "previous_issues"]
            ),
            
            PromptType.TESTING: PromptTemplate(
                name="Test Generation",
                type=PromptType.TESTING,
                base_template="""
You are an expert test engineer. Generate comprehensive tests for the given code.

## Project Context
{project_overview}

## Code to Test
{target_code}

## Existing Tests
{existing_tests}

## Test Framework
{test_framework}

## Edge Cases
{edge_cases}

Generate tests that cover:
1. Happy path scenarios
2. Edge cases and error conditions
3. Integration points
4. Performance considerations
5. Security aspects
""",
                context_sections=["project_overview", "target_code", "existing_tests", "test_framework", "edge_cases"],
                max_tokens=4500,
                required_context=["target_code"],
                optional_context=["existing_tests", "test_framework", "edge_cases"]
            ),
            
            PromptType.ARCHITECTURE: PromptTemplate(
                name="Architecture Design",
                type=PromptType.ARCHITECTURE,
                base_template="""
You are a software architect. Design the architecture for the given requirements.

## Project Context
{project_overview}

## Requirements
{requirements}

## Current Architecture
{current_architecture}

## Constraints
{constraints}

## Scalability Requirements
{scalability}

## Integration Points
{integrations}

Design architecture considering:
1. Scalability and performance
2. Maintainability and modularity
3. Security and reliability
4. Technology stack alignment
5. Future extensibility
""",
                context_sections=["project_overview", "requirements", "current_architecture", "constraints", "scalability", "integrations"],
                max_tokens=5500,
                required_context=["requirements"],
                optional_context=["current_architecture", "constraints", "scalability", "integrations"]
            )
        }
    
    # Fichier: context/prompt_builder.py

    def build_prompt(self,
                     project_id: str, # <-- AJOUTÉ
                     prompt_type: PromptType,
                     task_description: str,
                     target_files: Optional[List[str]] = None,
                     context_filter: Optional[Dict[str, Any]] = None,
                     max_tokens: Optional[int] = None) -> str:
        """
        Build a dynamic prompt with relevant context.
        
        Args:
            project_id: The ID of the current project. # <-- AJOUTÉ
            prompt_type: Type of prompt to generate
            task_description: Description of the task
            target_files: Files to focus on
            context_filter: Additional context filtering criteria
            max_tokens: Maximum tokens for the prompt
            
        Returns:
            Generated prompt string
        """
        try:
            template = self.templates.get(prompt_type)
            if not template:
                raise ValueError(f"No template found for prompt type: {prompt_type}")
            
            # CORRECTION: Passer le project_id
            context_items = self._collect_context(
                project_id, prompt_type, task_description, target_files, context_filter
            )
            
            # Le reste de la fonction est inchangé...
            max_prompt_tokens = max_tokens or template.max_tokens
            filtered_context = self._filter_context_by_tokens(context_items, max_prompt_tokens)
            
            context_sections = self._build_context_sections(filtered_context, template)
            
            prompt = template.base_template.format(**context_sections)
            
            prompt = self._post_process_prompt(prompt)
            
            logger.info(f"Built {prompt_type.value} prompt with {len(filtered_context)} context items")
            return prompt
            
        except Exception as e:
            logger.error(f"Error building prompt: {e}")
            return self._build_fallback_prompt(prompt_type, task_description)
        

    # Fichier: context/prompt_builder.py

    def _collect_context(self, 
                        project_id: str,
                        prompt_type: PromptType,
                        task_description: str,
                        target_files: Optional[List[str]],
                        context_filter: Optional[Dict[str, Any]]) -> List[ContextItem]:
        """Collect relevant context items."""
        context_items = []
        
        # Add project overview
        project_overview = self._get_project_overview(project_id)
        
        context_items.append(ContextItem(
            content=project_overview,
            type="project_overview",
            priority=ContextPriority.HIGH,
            relevance_score=0.9,
            source="project_context",
            timestamp=datetime.now(),
            tokens_estimate=self._estimate_tokens(project_overview)
        ))
        
        # Add task description
        context_items.append(ContextItem(
            content=task_description,
            type="task_description",
            priority=ContextPriority.CRITICAL,
            relevance_score=1.0,
            source="user_input",
            timestamp=datetime.now(),
            tokens_estimate=self._estimate_tokens(task_description)
        ))
        
        # Add target file context
        if target_files:
            for file_path in target_files:
                file_context = self._get_file_context(file_path)
                if file_context:
                    context_items.append(ContextItem(
                        content=file_context,
                        type="target_code",
                        priority=ContextPriority.CRITICAL,
                        relevance_score=0.95,
                        source=file_path,
                        timestamp=datetime.now(),
                        tokens_estimate=self._estimate_tokens(file_context)
                    ))
        
        # Add related context based on prompt type
        # CORRECTION: Ajout du project_id à l'appel
        related_context = self._get_related_context(
            project_id=project_id,
            prompt_type=prompt_type,
            target_files=target_files,
            context_filter=context_filter
        )
        context_items.extend(related_context)
        
        # Add dependency information
        if target_files:
            dependency_context = self._get_dependency_context(target_files)
            context_items.extend(dependency_context)
        
        return context_items
    
    
    def _get_project_overview(self, project_id: str) -> str:
        """Get project overview context for a specific project."""
        
        # 1. Récupérer le contexte spécifique au projet
        context = self.project_context.get_project_context(project_id)
        if not context:
            return "Project overview not available (context not found)."

        overview_parts = []
        
        # 2. Accéder aux données via le dictionnaire de contexte
        metadata = context.get('metadata', {})
        overview_parts.append(f"Project: {metadata.get('name', 'N/A')}")
        overview_parts.append(f"Phase: {context.get('phase', 'N/A')}")
        
        # 3. Récupérer les décisions et la dette pour le bon project_id
        decisions = self.project_context.decisions.get(project_id, [])
        if decisions:
            # 4. Correction de la clé de tri (created_at) et des attributs
            recent_decisions = sorted(
                decisions,
                key=lambda d: d.created_at,
                reverse=True
            )[:3]
            
            decisions_text = "\n".join([
                f"- {decision.title} (Status: {decision.status.value})"
                for decision in recent_decisions
            ])
            overview_parts.append(f"Recent Architecture Decisions:\n{decisions_text}")

        debt_items = self.project_context.technical_debt.get(project_id, [])
        if debt_items:
            # 5. La boucle itère maintenant sur des objets TechnicalDebt, pas des strings
            high_priority_debt = [
                debt for debt in debt_items
                if debt.severity in ["high", "critical"]
            ]
            
            if high_priority_debt:
                debt_text = "\n".join([
                    f"- {debt.description} (Priority: {debt.severity})"
                    for debt in high_priority_debt[:3]
                ])
                overview_parts.append(f"High Priority Technical Debt:\n{debt_text}")
        
        return "\n\n".join(overview_parts)
    
    # Fichier: context/prompt_builder.py

    def _get_file_context(self, file_path: str) -> Optional[str]:
        """Get context for a specific file."""
        try:
            # CORRECTION: Utiliser l'instance du manager injectée
            file_context_data = self.file_context.get_file_context(file_path)
            
            if not file_context_data:
                return f"File: {file_path}\nContext: [Not analyzed yet]"

            context_parts = []
            metadata = file_context_data.get('metadata', {})
            analysis = file_context_data.get('code_analysis', {})

            context_parts.append(f"File: {file_path}")
            context_parts.append(f"Language: {analysis.get('language', 'unknown')}")
            
            if metadata.get('size', 0) < 50000:  # 50KB limit
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        context_parts.append(f"Content:\n```{analysis.get('language', 'text')}\n{content}\n```")
                except Exception:
                    context_parts.append("Content: [Unable to read file]")
            else:
                context_parts.append("Content: [File too large to include]")
            
            if analysis:
                if analysis.get('functions'):
                    functions = ", ".join([f['name'] for f in analysis.get('functions', [])[:5]])
                    context_parts.append(f"Functions: {functions}")
                
                if analysis.get('classes'):
                    classes = ", ".join([c['name'] for c in analysis.get('classes', [])[:5]])
                    context_parts.append(f"Classes: {classes}")
                
                if analysis.get('imports'):
                    imports = ", ".join(analysis.get('imports', [])[:10])
                    context_parts.append(f"Imports: {imports}")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"Error getting file context for {file_path}: {e}")
            return None
    
    # Fichier: context/prompt_builder.py

    def _get_related_context(self,
                           project_id: str,  # <-- AJOUTÉ
                           prompt_type: PromptType,
                           target_files: Optional[List[str]],
                           context_filter: Optional[Dict[str, Any]]) -> List[ContextItem]:
        """Get related context based on prompt type and filters."""
        context_items = []
        
        # Architecture decisions for architecture prompts
        if prompt_type == PromptType.ARCHITECTURE:
            # CORRECTION: Passer le project_id
            decisions_context = self._get_architecture_decisions_context(project_id)
            if decisions_context:
                context_items.append(ContextItem(
                    content=decisions_context,
                    type="architecture_decisions",
                    priority=ContextPriority.HIGH,
                    relevance_score=0.8,
                    source="project_context",
                    timestamp=datetime.now(),
                    tokens_estimate=self._estimate_tokens(decisions_context)
                ))
        
        # Quality standards for review prompts
        if prompt_type == PromptType.REVIEW:
            quality_context = self._get_quality_standards_context()
            if quality_context:
                context_items.append(ContextItem(
                    content=quality_context,
                    type="quality_standards",
                    priority=ContextPriority.MEDIUM,
                    relevance_score=0.7,
                    source="project_context",
                    timestamp=datetime.now(),
                    tokens_estimate=self._estimate_tokens(quality_context)
                ))
        
        # Test framework info for testing prompts
        if prompt_type == PromptType.TESTING:
            test_context = self._get_test_framework_context()
            if test_context:
                context_items.append(ContextItem(
                    content=test_context,
                    type="test_framework",
                    priority=ContextPriority.MEDIUM,
                    relevance_score=0.6,
                    source="project_analysis",
                    timestamp=datetime.now(),
                    tokens_estimate=self._estimate_tokens(test_context)
                ))
        
        return context_items
    
    # Fichier: context/prompt_builder.py

    def _get_dependency_context(self, target_files: List[str]) -> List[ContextItem]:
        """Get dependency context for target files."""
        context_items = []
        try:
            for file_path in target_files:
                # CORRECTION: Appeler la méthode correcte une seule fois
                file_deps_info = self.dependency_tracker.get_file_dependencies(file_path)
                
                # Get direct dependencies (outgoing)
                dependencies_out = file_deps_info.get('dependencies_out', [])
                if dependencies_out:
                    # CORRECTION: Slicer la liste et accéder à la bonne clé dans les dictionnaires
                    deps_text = f"Dependencies for {file_path}:\n"
                    deps_text += "\n".join([f"- {dep.get('target_file', 'unknown')}" for dep in dependencies_out[:10]])
                    
                    context_items.append(ContextItem(
                        content=deps_text,
                        type="dependencies",
                        priority=ContextPriority.MEDIUM,
                        relevance_score=0.6,
                        source="dependency_tracker",
                        timestamp=datetime.now(),
                        tokens_estimate=self._estimate_tokens(deps_text)
                    ))
                
                # Get dependents (incoming)
                dependents = file_deps_info.get('dependencies_in', [])
                if dependents:
                    deps_text = f"Files depending on {file_path}:\n"
                    deps_text += "\n".join([f"- {dep.get('source_file', 'unknown')}" for dep in dependents[:10]])
                    
                    context_items.append(ContextItem(
                        content=deps_text,
                        type="dependents",
                        priority=ContextPriority.LOW,
                        relevance_score=0.4,
                        source="dependency_tracker",
                        timestamp=datetime.now(),
                        tokens_estimate=self._estimate_tokens(deps_text)
                    ))
        
        except Exception as e:
            logger.error(f"Error getting dependency context: {e}")
        
        return context_items
    
    # Fichier: context/prompt_builder.py

    def _filter_context_by_tokens(self, 
                                 context_items: List[ContextItem],
                                 max_tokens: int) -> List[ContextItem]:
        """Filter context items to fit within token limit."""
        sorted_items = sorted(
            context_items,
            key=lambda x: (x.priority.value, -x.relevance_score)
        )
        
        filtered_items = []
        total_tokens = 0
        
        reserved_tokens = max_tokens * 0.2
        available_tokens = max_tokens - reserved_tokens
        
        for item in sorted_items:
            if total_tokens + item.tokens_estimate <= available_tokens:
                filtered_items.append(item)
                total_tokens += item.tokens_estimate
            elif item.priority == ContextPriority.CRITICAL:
                remaining_tokens = available_tokens - total_tokens
                if remaining_tokens > 100:
                    # CORRECTION: Cast float to int before passing to the function
                    truncated_item = self._truncate_context_item(item, int(remaining_tokens))
                    filtered_items.append(truncated_item)
                    break
        
        return filtered_items
    
    def _truncate_context_item(self, item: ContextItem, max_tokens: int) -> ContextItem:
        """Truncate a context item to fit within token limit."""
        # Rough estimation: 1 token ≈ 4 characters
        max_chars = max_tokens * 4
        
        if len(item.content) <= max_chars:
            return item
        
        # Truncate with ellipsis
        truncated_content = item.content[:max_chars-10] + "...[truncated]"
        
        return ContextItem(
            content=truncated_content,
            type=item.type,
            priority=item.priority,
            relevance_score=item.relevance_score * 0.8,  # Reduce relevance for truncated content
            source=item.source,
            timestamp=item.timestamp,
            tokens_estimate=max_tokens
        )
    
    def _build_context_sections(self, 
                               context_items: List[ContextItem],
                               template: PromptTemplate) -> Dict[str, str]:
        """Build context sections for template filling."""
        sections = {}
        
        # Group context items by type
        context_by_type = {}
        for item in context_items:
            if item.type not in context_by_type:
                context_by_type[item.type] = []
            context_by_type[item.type].append(item)
        
        # Fill template sections
        for section in template.context_sections:
            if section in context_by_type:
                # Combine items of the same type
                section_content = "\n\n".join([
                    item.content for item in context_by_type[section]
                ])
                sections[section] = section_content
            else:
                sections[section] = "[No relevant context available]"
        
        return sections
    
    def _post_process_prompt(self, prompt: str) -> str:
        """Post-process the generated prompt."""
        # Remove excessive whitespace
        prompt = re.sub(r'\n\s*\n\s*\n', '\n\n', prompt)
        
        # Remove empty sections
        prompt = re.sub(r'## [^\n]+\n\[No relevant context available\]\n\n', '', prompt)
        
        # Ensure proper formatting
        prompt = prompt.strip()
        
        return prompt
    
    def _build_fallback_prompt(self, prompt_type: PromptType, task_description: str) -> str:
        """Build a basic fallback prompt when context collection fails."""
        return f"""
You are an expert {prompt_type.value} assistant.

Task: {task_description}

Please provide a comprehensive response based on best practices and your expertise.
"""
    
    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count for text (rough approximation)."""
        # Rough estimation: 1 token ≈ 4 characters for English text
        return len(text) // 4
    
    def _get_architecture_decisions_context(self, project_id: str) -> Optional[str]:
        """Get architecture decisions context for a specific project."""
        
        decisions = self.project_context.decisions.get(project_id, [])
        if not decisions:
            return None
        
        # Trier par date de création pour obtenir les plus récentes
        recent_decisions = sorted(
            decisions,
            key=lambda d: d.created_at,
            reverse=True
        )[:5]
        
        context_parts = ["Recent Architecture Decisions:"]
        for decision in recent_decisions:
            # Formatage propre pour chaque décision
            context_parts.append(
                f"- {decision.title} (Status: {decision.status.value})"
            )
        
        return "\n".join(context_parts)

    def _get_quality_standards_context(self) -> Optional[str]:
        """Get quality standards context."""
        # This would typically come from project configuration
        return """
Quality Standards:
- Code coverage: minimum 80%
- Cyclomatic complexity: maximum 10 per function
- No security vulnerabilities
- Follow PEP 8 for Python code
- Include comprehensive documentation
- Use type hints where applicable
"""
    
    def _get_test_framework_context(self) -> Optional[str]:
        """Get test framework context."""
        # This would be detected from the project
        return """
Test Framework: pytest
- Use fixtures for setup/teardown
- Follow AAA pattern (Arrange, Act, Assert)
- Include both unit and integration tests
- Mock external dependencies
- Use parametrized tests for multiple scenarios
"""
    
    def add_custom_template(self, template: PromptTemplate):
        """Add a custom prompt template."""
        self.templates[template.type] = template
        logger.info(f"Added custom template: {template.name}")
    
    # Fichier: context/prompt_builder.py

    def get_context_summary(self, project_id: str, prompt_type: PromptType, target_files: Optional[List[str]] = None) -> Dict[str, Any]:
        """Get a summary of available context for a prompt type."""
        
        # CORRECTION: Ajout du paramètre project_id à l'appel de _collect_context
        context_items = self._collect_context(
            project_id=project_id,
            prompt_type=prompt_type, 
            task_description="Summary request", 
            target_files=target_files, 
            context_filter=None
        )
        
        summary = {
            "total_items": len(context_items),
            "total_tokens": sum(item.tokens_estimate for item in context_items),
            "by_type": {},
            "by_priority": {}
        }
        
        for item in context_items:
            # By type
            if item.type not in summary["by_type"]:
                summary["by_type"][item.type] = {"count": 0, "tokens": 0}
            summary["by_type"][item.type]["count"] += 1
            summary["by_type"][item.type]["tokens"] += item.tokens_estimate
            
            # By priority
            priority_name = item.priority.name
            if priority_name not in summary["by_priority"]:
                summary["by_priority"][priority_name] = {"count": 0, "tokens": 0}
            summary["by_priority"][priority_name]["count"] += 1
            summary["by_priority"][priority_name]["tokens"] += item.tokens_estimate
        
        return summary