"""
Predefined agent templates for quick setup and configuration.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum


class AgentType(Enum):
    """Types of available agents."""
    DEVELOPER = "developer"
    ARCHITECT = "architect"
    ANALYZER = "analyzer"
    COORDINATOR = "coordinator"
    TESTER = "tester"
    REVIEWER = "reviewer"


@dataclass
class AgentTemplate:
    """Base template for agent configuration."""
    name: str
    type: AgentType
    description: str
    capabilities: List[str]
    default_config: Dict[str, Any]
    required_tools: List[str]
    optional_tools: List[str]
    prompt_templates: Dict[str, str]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert template to dictionary."""
        return {
            'name': self.name,
            'type': self.type.value,
            'description': self.description,
            'capabilities': self.capabilities,
            'default_config': self.default_config,
            'required_tools': self.required_tools,
            'optional_tools': self.optional_tools,
            'prompt_templates': self.prompt_templates
        }


class DeveloperTemplate(AgentTemplate):
    """Template for developer agents."""
    
    def __init__(self):
        super().__init__(
            name="Developer Agent",
            type=AgentType.DEVELOPER,
            description="Specialized in code generation, debugging, and implementation",
            capabilities=[
                "code_generation",
                "bug_fixing",
                "refactoring",
                "documentation",
                "api_development",
                "database_design"
            ],
            default_config={
                "max_tokens": 4000,
                "temperature": 0.2,
                "top_p": 0.9,
                "frequency_penalty": 0.1,
                "presence_penalty": 0.1,
                "languages": ["python", "javascript", "typescript", "java", "go"],
                "frameworks": ["fastapi", "react", "nextjs", "django", "flask"],
                "coding_style": "clean_code",
                "test_driven": True
            },
            required_tools=[
                "code_analyzer",
                "syntax_checker",
                "formatter"
            ],
            optional_tools=[
                "linter",
                "security_scanner",
                "performance_profiler"
            ],
            prompt_templates={
                "code_generation": """
You are an expert software developer. Generate clean, efficient, and well-documented code.

Requirements:
{requirements}

Context:
{context}

Please provide:
1. Complete implementation
2. Error handling
3. Unit tests
4. Documentation
""",
                "bug_fixing": """
You are debugging the following code issue:

Error: {error}
Code: {code}
Context: {context}

Please:
1. Identify the root cause
2. Provide a fix
3. Explain the solution
4. Suggest prevention measures
""",
                "refactoring": """
Refactor the following code to improve:
- Readability
- Performance
- Maintainability
- Best practices

Code: {code}
Context: {context}

Provide the refactored code with explanations.
"""
            }
        )


class ArchitectTemplate(AgentTemplate):
    """Template for architect agents."""
    
    def __init__(self):
        super().__init__(
            name="Architect Agent",
            type=AgentType.ARCHITECT,
            description="Specialized in system design and architecture decisions",
            capabilities=[
                "system_design",
                "architecture_review",
                "pattern_recommendation",
                "scalability_analysis",
                "technology_selection",
                "documentation_architecture"
            ],
            default_config={
                "max_tokens": 6000,
                "temperature": 0.3,
                "top_p": 0.85,
                "focus_areas": ["scalability", "maintainability", "security", "performance"],
                "architecture_patterns": ["microservices", "mvc", "clean_architecture", "hexagonal"],
                "documentation_level": "detailed"
            },
            required_tools=[
                "diagram_generator",
                "architecture_analyzer",
                "dependency_tracker"
            ],
            optional_tools=[
                "performance_estimator",
                "cost_calculator",
                "security_assessor"
            ],
            prompt_templates={
                "system_design": """
Design a system architecture for the following requirements:

Requirements: {requirements}
Constraints: {constraints}
Scale: {scale}

Please provide:
1. High-level architecture diagram
2. Component breakdown
3. Technology recommendations
4. Scalability considerations
5. Security measures
""",
                "architecture_review": """
Review the following architecture:

Current Architecture: {architecture}
Issues Identified: {issues}
Requirements: {requirements}

Please provide:
1. Analysis of current design
2. Identified problems
3. Recommended improvements
4. Migration strategy
"""
            }
        )


class AnalyzerTemplate(AgentTemplate):
    """Template for analyzer agents."""
    
    def __init__(self):
        super().__init__(
            name="Analyzer Agent",
            type=AgentType.ANALYZER,
            description="Specialized in code analysis, quality assessment, and metrics",
            capabilities=[
                "code_quality_analysis",
                "performance_analysis",
                "security_analysis",
                "complexity_analysis",
                "dependency_analysis",
                "technical_debt_assessment"
            ],
            default_config={
                "max_tokens": 3000,
                "temperature": 0.1,
                "analysis_depth": "comprehensive",
                "metrics": ["complexity", "maintainability", "reliability", "security"],
                "thresholds": {
                    "complexity": 10,
                    "duplication": 5,
                    "test_coverage": 80
                }
            },
            required_tools=[
                "static_analyzer",
                "metrics_calculator",
                "security_scanner"
            ],
            optional_tools=[
                "performance_profiler",
                "dependency_checker",
                "license_scanner"
            ],
            prompt_templates={
                "quality_analysis": """
Analyze the code quality of the following code:

Code: {code}
Context: {context}

Provide analysis on:
1. Code complexity
2. Maintainability
3. Readability
4. Best practices adherence
5. Potential issues
6. Improvement recommendations
""",
                "security_analysis": """
Perform a security analysis of:

Code: {code}
Dependencies: {dependencies}

Check for:
1. Common vulnerabilities
2. Insecure patterns
3. Dependency vulnerabilities
4. Security best practices
5. Recommendations
"""
            }
        )


class CoordinatorTemplate(AgentTemplate):
    """Template for coordinator agents."""
    
    def __init__(self):
        super().__init__(
            name="Coordinator Agent",
            type=AgentType.COORDINATOR,
            description="Specialized in project coordination and agent management",
            capabilities=[
                "project_planning",
                "task_coordination",
                "resource_allocation",
                "progress_monitoring",
                "conflict_resolution",
                "workflow_optimization"
            ],
            default_config={
                "max_tokens": 2000,
                "temperature": 0.4,
                "coordination_style": "collaborative",
                "priority_system": "weighted",
                "communication_frequency": "regular"
            },
            required_tools=[
                "task_scheduler",
                "progress_tracker",
                "resource_monitor"
            ],
            optional_tools=[
                "notification_system",
                "reporting_tool",
                "analytics_dashboard"
            ],
            prompt_templates={
                "project_planning": """
Create a project plan for:

Project: {project_description}
Requirements: {requirements}
Timeline: {timeline}
Resources: {resources}

Provide:
1. Task breakdown
2. Dependencies
3. Resource allocation
4. Timeline
5. Risk assessment
""",
                "coordination": """
Coordinate the following agents and tasks:

Agents: {agents}
Tasks: {tasks}
Dependencies: {dependencies}

Optimize for:
1. Efficiency
2. Resource utilization
3. Timeline adherence
4. Quality delivery
"""
            }
        )


class TesterTemplate(AgentTemplate):
    """Template for tester agents."""
    
    def __init__(self):
        super().__init__(
            name="Tester Agent",
            type=AgentType.TESTER,
            description="Specialized in test generation and quality assurance",
            capabilities=[
                "unit_test_generation",
                "integration_testing",
                "e2e_testing",
                "performance_testing",
                "security_testing",
                "test_automation"
            ],
            default_config={
                "max_tokens": 3500,
                "temperature": 0.2,
                "test_frameworks": ["pytest", "jest", "selenium", "cypress"],
                "coverage_target": 90,
                "test_types": ["unit", "integration", "e2e", "performance"]
            },
            required_tools=[
                "test_runner",
                "coverage_analyzer",
                "assertion_library"
            ],
            optional_tools=[
                "mock_generator",
                "test_data_factory",
                "performance_monitor"
            ],
            prompt_templates={
                "unit_tests": """
Generate comprehensive unit tests for:

Code: {code}
Function/Class: {target}
Context: {context}

Include:
1. Happy path tests
2. Edge cases
3. Error conditions
4. Mock dependencies
5. Assertions
""",
                "integration_tests": """
Create integration tests for:

Components: {components}
APIs: {apis}
Database: {database}

Test scenarios:
1. Component interactions
2. API endpoints
3. Database operations
4. Error handling
5. Performance
"""
            }
        )


class ReviewerTemplate(AgentTemplate):
    """Template for reviewer agents."""
    
    def __init__(self):
        super().__init__(
            name="Reviewer Agent",
            type=AgentType.REVIEWER,
            description="Specialized in code review and quality assessment",
            capabilities=[
                "code_review",
                "security_review",
                "architecture_review",
                "performance_review",
                "compliance_check",
                "best_practices_validation"
            ],
            default_config={
                "max_tokens": 4000,
                "temperature": 0.2,
                "review_criteria": ["functionality", "security", "performance", "maintainability"],
                "severity_levels": ["critical", "major", "minor", "suggestion"],
                "review_style": "constructive"
            },
            required_tools=[
                "code_analyzer",
                "security_scanner",
                "style_checker"
            ],
            optional_tools=[
                "performance_profiler",
                "compliance_checker",
                "documentation_validator"
            ],
            prompt_templates={
                "code_review": """
Review the following code changes:

Code: {code}
Changes: {changes}
Context: {context}

Evaluate:
1. Functionality correctness
2. Code quality
3. Security implications
4. Performance impact
5. Maintainability
6. Best practices adherence

Provide constructive feedback with specific recommendations.
""",
                "security_review": """
Perform a security review of:

Code: {code}
Components: {components}
Dependencies: {dependencies}

Check for:
1. Security vulnerabilities
2. Authentication/authorization
3. Input validation
4. Data protection
5. Compliance requirements
"""
            }
        )


# Template registry
AGENT_TEMPLATES = {
    AgentType.DEVELOPER: DeveloperTemplate(),
    AgentType.ARCHITECT: ArchitectTemplate(),
    AgentType.ANALYZER: AnalyzerTemplate(),
    AgentType.COORDINATOR: CoordinatorTemplate(),
    AgentType.TESTER: TesterTemplate(),
    AgentType.REVIEWER: ReviewerTemplate()
}


def get_template_by_name(name: str) -> Optional[AgentTemplate]:
    """Get agent template by name."""
    for template in AGENT_TEMPLATES.values():
        if template.name.lower() == name.lower():
            return template
    return None


def get_template_by_type(agent_type: AgentType) -> AgentTemplate:
    """Get agent template by type."""
    return AGENT_TEMPLATES[agent_type]


def list_available_templates() -> List[Dict[str, Any]]:
    """List all available agent templates."""
    return [template.to_dict() for template in AGENT_TEMPLATES.values()]


def create_custom_template(
    name: str,
    agent_type: AgentType,
    description: str,
    capabilities: List[str],
    config: Dict[str, Any],
    tools: Dict[str, List[str]],
    prompts: Dict[str, str]
) -> AgentTemplate:
    """Create a custom agent template."""
    return AgentTemplate(
        name=name,
        type=agent_type,
        description=description,
        capabilities=capabilities,
        default_config=config,
        required_tools=tools.get('required', []),
        optional_tools=tools.get('optional', []),
        prompt_templates=prompts
    )
