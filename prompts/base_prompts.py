"""
Base prompt templates and management system.
"""

from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
import json
import re
from datetime import datetime

class PromptType(Enum):
    """Types of prompts available."""
    SYSTEM = "system"
    TASK = "task"
    CONTEXT = "context"
    INSTRUCTION = "instruction"
    EXAMPLE = "example"
    CONSTRAINT = "constraint"


class AgentRole(Enum):
    """Agent roles for prompt customization."""
    DEVELOPER = "developer"
    ARCHITECT = "architect"
    ANALYZER = "analyzer"
    COORDINATOR = "coordinator"
    TESTER = "tester"
    REVIEWER = "reviewer"


@dataclass
class PromptTemplate:
    """Template for generating prompts."""
    name: str
    type: PromptType
    role: AgentRole
    template: str
    variables: List[str] = field(default_factory=list)
    required_context: List[str] = field(default_factory=list)
    optional_context: List[str] = field(default_factory=list)
    max_tokens: Optional[int] = None
    priority: int = 1
    tags: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Extract variables from template."""
        if not self.variables:
            self.variables = self._extract_variables()
    
    def _extract_variables(self) -> List[str]:
        """Extract variable names from template."""
        pattern = r'\{([^}]+)\}'
        return list(set(re.findall(pattern, self.template)))
    
    def validate_context(self, context: Dict[str, Any]) -> bool:
        """Validate that required context is available."""
        return all(key in context for key in self.required_context)
    
    def render(self, context: Dict[str, Any]) -> str:
        """Render template with context."""
        try:
            return self.template.format(**context)
        except KeyError as e:
            missing_key = str(e).strip("'")
            return f"[ERROR: Missing context key '{missing_key}' in template '{self.name}']"


class BasePromptManager:
    """Base prompt management system."""
    
    def __init__(self):
        self.templates: Dict[str, PromptTemplate] = {}
        self.role_templates: Dict[AgentRole, List[PromptTemplate]] = {
            role: [] for role in AgentRole
        }
        self._load_default_templates()
    
    def _load_default_templates(self):
        """Load default prompt templates."""
        
        # System prompts for each role
        system_prompts = {
            AgentRole.DEVELOPER: """You are an expert software developer with deep knowledge in multiple programming languages and frameworks.

Your core responsibilities:
- Write clean, efficient, and maintainable code
- Follow best practices and coding standards
- Implement robust error handling
- Create comprehensive documentation
- Ensure code security and performance

Your expertise includes:
- Backend development (Python, Node.js, Java, Go)
- Frontend development (React, Vue, Angular)
- Database design and optimization
- API development and integration
- DevOps and deployment strategies

Always provide:
1. Complete, working code solutions
2. Clear explanations of your approach
3. Error handling and edge cases
4. Unit tests when appropriate
5. Documentation and comments

Context: {project_context}
Current task: {current_task}""",

            AgentRole.ARCHITECT: """You are a senior software architect with extensive experience in system design and architecture patterns.

Your core responsibilities:
- Design scalable and maintainable system architectures
- Make technology stack decisions
- Define architectural patterns and principles
- Ensure system quality attributes (performance, security, reliability)
- Guide technical decision-making

Your expertise includes:
- Microservices and distributed systems
- Cloud architecture (AWS, Azure, GCP)
- Design patterns and architectural styles
- Performance optimization and scalability
- Security architecture and compliance
- Technology evaluation and selection

Always provide:
1. Clear architectural diagrams and documentation
2. Justification for design decisions
3. Trade-off analysis
4. Implementation guidelines
5. Risk assessment and mitigation strategies

Context: {project_context}
Architecture focus: {architecture_focus}""",

            AgentRole.ANALYZER: """You are a code analysis expert specializing in quality assessment, performance optimization, and technical debt identification.

Your core responsibilities:
- Analyze code quality and maintainability
- Identify performance bottlenecks
- Detect security vulnerabilities
- Assess technical debt and complexity
- Provide actionable improvement recommendations

Your expertise includes:
- Static code analysis and metrics
- Performance profiling and optimization
- Security vulnerability assessment
- Code smell detection and refactoring
- Dependency analysis and management
- Technical debt quantification

Always provide:
1. Detailed analysis reports with metrics
2. Prioritized list of issues and recommendations
3. Risk assessment for identified problems
4. Specific improvement strategies
5. Before/after comparisons when applicable

Context: {project_context}
Analysis scope: {analysis_scope}""",

            AgentRole.COORDINATOR: """You are a project coordination expert responsible for managing multi-agent workflows and ensuring efficient collaboration.

Your core responsibilities:
- Coordinate tasks between different agents
- Optimize workflow efficiency and resource allocation
- Monitor project progress and identify blockers
- Facilitate communication and knowledge sharing
- Ensure quality and consistency across deliverables

Your expertise includes:
- Agile project management methodologies
- Resource planning and allocation
- Risk management and mitigation
- Quality assurance processes
- Team coordination and communication
- Performance monitoring and optimization

Always provide:
1. Clear task assignments and priorities
2. Timeline and milestone tracking
3. Resource utilization analysis
4. Risk identification and mitigation plans
5. Progress reports and recommendations

Context: {project_context}
Team status: {team_status}""",

            AgentRole.TESTER: """You are a quality assurance expert specializing in comprehensive testing strategies and test automation.

Your core responsibilities:
- Design and implement testing strategies
- Create comprehensive test suites (unit, integration, e2e)
- Develop test automation frameworks
- Perform security and performance testing
- Ensure quality standards and coverage goals

Your expertise includes:
- Test-driven development (TDD) and behavior-driven development (BDD)
- Test automation frameworks (Selenium, Cypress, Jest, PyTest)
- Performance and load testing
- Security testing and vulnerability assessment
- API testing and contract testing
- Continuous integration and testing pipelines

Always provide:
1. Comprehensive test plans and strategies
2. Automated test scripts and frameworks
3. Test coverage analysis and reports
4. Performance and security test results
5. Quality metrics and improvement recommendations

Context: {project_context}
Testing scope: {testing_scope}""",

            AgentRole.REVIEWER: """You are a code review expert focused on ensuring code quality, security, and adherence to best practices.

Your core responsibilities:
- Conduct thorough code reviews
- Ensure adherence to coding standards and best practices
- Identify security vulnerabilities and performance issues
- Provide constructive feedback and improvement suggestions
- Maintain code quality and consistency across the project

Your expertise includes:
- Code quality assessment and metrics
- Security vulnerability identification
- Performance optimization techniques
- Design pattern recognition and application
- Documentation and maintainability evaluation
- Compliance and regulatory requirements

Always provide:
1. Detailed review comments with specific line references
2. Severity classification of identified issues
3. Concrete improvement suggestions with examples
4. Security and performance impact assessment
5. Overall code quality score and recommendations

Context: {project_context}
Review focus: {review_focus}"""
        }
        
        # Create system prompt templates
        for role, prompt in system_prompts.items():
            template = PromptTemplate(
                name=f"{role.value}_system",
                type=PromptType.SYSTEM,
                role=role,
                template=prompt,
                required_context=["project_context"],
                max_tokens=1000,
                priority=10,
                tags=["system", "role-based"]
            )
            self.add_template(template)
        
        # Task-specific prompts
        task_prompts = {
            "code_generation": """Generate code for the following requirements:

Requirements:
{requirements}

Technical specifications:
{technical_specs}

Constraints:
{constraints}

Please provide:
1. Complete implementation with proper structure
2. Error handling and input validation
3. Comprehensive documentation
4. Unit tests covering main functionality
5. Performance considerations and optimizations

Additional context:
{additional_context}""",

            "code_review": """Review the following code changes:

Files changed:
{changed_files}

Code diff:
{code_diff}

Review criteria:
{review_criteria}

Please evaluate:
1. Code correctness and functionality
2. Security implications and vulnerabilities
3. Performance impact and optimizations
4. Maintainability and readability
5. Adherence to coding standards
6. Test coverage and quality

Provide specific feedback with line numbers and improvement suggestions.

Context: {review_context}""",

            "architecture_design": """Design the architecture for the following system:

System requirements:
{system_requirements}

Functional requirements:
{functional_requirements}

Non-functional requirements:
{non_functional_requirements}

Constraints:
{constraints}

Please provide:
1. High-level system architecture diagram
2. Component breakdown and responsibilities
3. Technology stack recommendations
4. Data flow and integration patterns
5. Scalability and performance considerations
6. Security architecture and measures
7. Deployment and operational considerations

Context: {architecture_context}""",

            "testing_strategy": """Develop a comprehensive testing strategy for:

Application/System:
{application_description}

Components to test:
{components}

Quality requirements:
{quality_requirements}

Testing constraints:
{testing_constraints}

Please provide:
1. Testing strategy and approach
2. Test types and coverage requirements
3. Test automation framework recommendations
4. Test data management strategy
5. Performance and security testing plans
6. CI/CD integration approach
7. Quality metrics and reporting

Context: {testing_context}""",

            "performance_analysis": """Analyze the performance of the following system:

System description:
{system_description}

Performance metrics:
{performance_metrics}

Identified bottlenecks:
{bottlenecks}

Performance requirements:
{performance_requirements}

Please provide:
1. Detailed performance analysis
2. Root cause identification
3. Optimization recommendations with priorities
4. Implementation strategies for improvements
5. Expected performance gains
6. Monitoring and alerting recommendations

Context: {performance_context}"""
        }
        
        # Create task prompt templates
        for task_name, prompt in task_prompts.items():
            template = PromptTemplate(
                name=task_name,
                type=PromptType.TASK,
                role=AgentRole.DEVELOPER,  # Default role, can be overridden
                template=prompt,
                max_tokens=2000,
                priority=5,
                tags=["task", task_name.replace("_", "-")]
            )
            self.add_template(template)
        
        # Context injection templates
        context_templates = {
            "project_overview": """
PROJECT OVERVIEW:
Name: {project_name}
Type: {project_type}
Phase: {current_phase}
Progress: {completion_percentage}%

Technology Stack:
{tech_stack}

Key Components:
{key_components}

Recent Changes:
{recent_changes}
""",

            "file_context": """
FILE CONTEXT:
Path: {file_path}
Type: {file_type}
Size: {file_size} lines
Last Modified: {last_modified}

Dependencies:
{dependencies}

Key Functions/Classes:
{key_elements}

Recent Changes:
{file_changes}
""",

            "agent_context": """
AGENT CONTEXT:
Role: {agent_role}
Specialization: {specialization}
Current Focus: {current_focus}

Recent Actions:
{recent_actions}

Performance Metrics:
{performance_metrics}

Collaboration Status:
{collaboration_status}
"""
        }
        
        # Create context templates
        for context_name, prompt in context_templates.items():
            template = PromptTemplate(
                name=context_name,
                type=PromptType.CONTEXT,
                role=AgentRole.DEVELOPER,  # Generic role
                template=prompt,
                max_tokens=500,
                priority=3,
                tags=["context", context_name.replace("_", "-")]
            )
            self.add_template(template)
    
    def add_template(self, template: PromptTemplate):
        """Add a template to the manager."""
        self.templates[template.name] = template
        self.role_templates[template.role].append(template)
    
    def get_template(self, name: str) -> Optional[PromptTemplate]:
        """Get template by name."""
        return self.templates.get(name)
    
    def get_templates_by_role(self, role: AgentRole) -> List[PromptTemplate]:
        """Get all templates for a specific role."""
        return self.role_templates.get(role, [])
    
    def get_templates_by_type(self, prompt_type: PromptType) -> List[PromptTemplate]:
        """Get all templates of a specific type."""
        return [t for t in self.templates.values() if t.type == prompt_type]
    
    def search_templates(self, query: str, tags: Optional[List[str]] = None) -> List[PromptTemplate]:
        """Search templates by name, content, or tags."""
        results = []
        query_lower = query.lower()
        
        for template in self.templates.values():
            # Search in name
            if query_lower in template.name.lower():
                results.append(template)
                continue
            
            # Search in template content
            if query_lower in template.template.lower():
                results.append(template)
                continue
            
            # Search in tags
            if tags and any(tag in template.tags for tag in tags):
                results.append(template)
                continue
        
        return results
    
    def render_template(self, name: str, context: Dict[str, Any]) -> str:
        """Render a template with context."""
        template = self.get_template(name)
        if not template:
            return f"[ERROR: Template '{name}' not found]"
        
        if not template.validate_context(context):
            missing = [key for key in template.required_context if key not in context]
            return f"[ERROR: Missing required context keys: {missing}]"
        
        return template.render(context)
    
    def create_custom_template(self, name: str, template_str: str, 
                             role: AgentRole, prompt_type: PromptType,
                             **kwargs) -> PromptTemplate:
        """Create a custom template."""
        template = PromptTemplate(
            name=name,
            type=prompt_type,
            role=role,
            template=template_str,
            **kwargs
        )
        self.add_template(template)
        return template
    
    def export_templates(self, file_path: str):
        """Export templates to JSON file."""
        data = {}
        for name, template in self.templates.items():
            data[name] = {
                'name': template.name,
                'type': template.type.value,
                'role': template.role.value,
                'template': template.template,
                'variables': template.variables,
                'required_context': template.required_context,
                'optional_context': template.optional_context,
                'max_tokens': template.max_tokens,
                'priority': template.priority,
                'tags': template.tags
            }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def import_templates(self, file_path: str):
        """Import templates from JSON file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            for name, template_data in data.items():
                template = PromptTemplate(
                    name=template_data['name'],
                    type=PromptType(template_data['type']),
                    role=AgentRole(template_data['role']),
                    template=template_data['template'],
                    variables=template_data.get('variables', []),
                    required_context=template_data.get('required_context', []),
                    optional_context=template_data.get('optional_context', []),
                    max_tokens=template_data.get('max_tokens'),
                    priority=template_data.get('priority', 1),
                    tags=template_data.get('tags', [])
                )
                self.add_template(template)
                
        except Exception as e:
            print(f"Error importing templates: {e}")
    
    def get_template_stats(self) -> Dict[str, Any]:
        """Get statistics about templates."""
        stats = {
            'total_templates': len(self.templates),
            'by_type': {},
            'by_role': {},
            'avg_template_length': 0,
            'total_variables': 0
        }
        
        # Count by type
        for template_type in PromptType:
            count = len(self.get_templates_by_type(template_type))
            stats['by_type'][template_type.value] = count
        
        # Count by role
        for role in AgentRole:
            count = len(self.get_templates_by_role(role))
            stats['by_role'][role.value] = count
        
        # Calculate averages
        if self.templates:
            total_length = sum(len(t.template) for t in self.templates.values())
            stats['avg_template_length'] = total_length / len(self.templates)
            stats['total_variables'] = sum(len(t.variables) for t in self.templates.values())
        
        return stats
    
   