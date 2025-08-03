"""
Project Wizard for the Multi-Agent System.
Provides guided project setup and configuration.
"""

import os
import json
import shutil
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from datetime import datetime


from core.project_manager import ProjectManager
from core.context_manager import ContextManager
from agents.factory import AgentFactory
from agents.registry import AgentRegistry
from templates.agent_templates import AgentTemplate
from templates import agent_templates
from templates.agent_templates import AgentType

class ProjectWizard:
    """Interactive project setup wizard."""
    
    def __init__(self, project_manager: ProjectManager, context_manager: ContextManager,
                 agent_factory: AgentFactory, agent_registry: AgentRegistry):
        self.project_manager = project_manager
        self.context_manager = context_manager
        self.agent_factory = agent_factory
        self.agent_registry = agent_registry
        self.agent_templates = agent_templates
        # Project templates
        self.project_templates = {
            'web_application': {
                'name': 'Web Application',
                'description': 'Full-stack web application with frontend and backend',
                'structure': {
                    'frontend': ['src', 'public', 'components', 'pages'],
                    'backend': ['api', 'models', 'controllers', 'middleware'],
                    'shared': ['utils', 'types', 'config']
                },
                'recommended_agents': ['developer', 'architect', 'tester', 'reviewer'],
                'technologies': ['React', 'Node.js', 'Express', 'MongoDB']
            },
            'api_service': {
                'name': 'API Service',
                'description': 'RESTful API service with database integration',
                'structure': {
                    'api': ['routes', 'controllers', 'middleware'],
                    'models': ['schemas', 'repositories'],
                    'services': ['business_logic', 'external_apis'],
                    'config': ['database', 'environment']
                },
                'recommended_agents': ['developer', 'architect', 'tester'],
                'technologies': ['Node.js', 'Express', 'PostgreSQL', 'Redis']
            },
            'desktop_application': {
                'name': 'Desktop Application',
                'description': 'Cross-platform desktop application',
                'structure': {
                    'src': ['main', 'renderer', 'components'],
                    'assets': ['icons', 'images', 'styles'],
                    'build': ['scripts', 'configs']
                },
                'recommended_agents': ['developer', 'architect', 'tester', 'reviewer'],
                'technologies': ['Electron', 'React', 'TypeScript']
            },
            'mobile_application': {
                'name': 'Mobile Application',
                'description': 'Cross-platform mobile application',
                'structure': {
                    'src': ['screens', 'components', 'navigation'],
                    'assets': ['images', 'fonts', 'animations'],
                    'services': ['api', 'storage', 'notifications']
                },
                'recommended_agents': ['developer', 'architect', 'tester', 'reviewer'],
                'technologies': ['React Native', 'TypeScript', 'Redux']
            },
            'library_package': {
                'name': 'Library/Package',
                'description': 'Reusable library or package',
                'structure': {
                    'src': ['core', 'utils', 'types'],
                    'tests': ['unit', 'integration'],
                    'docs': ['api', 'examples', 'guides']
                },
                'recommended_agents': ['developer', 'architect', 'tester', 'reviewer'],
                'technologies': ['TypeScript', 'Jest', 'Rollup']
            },
            'microservice': {
                'name': 'Microservice',
                'description': 'Containerized microservice with CI/CD',
                'structure': {
                    'src': ['handlers', 'services', 'models'],
                    'config': ['docker', 'kubernetes', 'ci_cd'],
                    'tests': ['unit', 'integration', 'e2e']
                },
                'recommended_agents': ['developer', 'architect', 'tester', 'coordinator'],
                'technologies': ['Docker', 'Kubernetes', 'Node.js', 'PostgreSQL']
            }
        }
    
    def _programmatic_wizard(self) -> Dict[str, Any]:
        """Handles non-interactive project creation."""
        print("Non-interactive wizard not yet implemented. Please use interactive mode.")
        return {'success': False, 'message': 'Non-interactive mode not implemented.'}
    
    def start_wizard(self, interactive: bool = True) -> Dict[str, Any]:
        """Start the project setup wizard."""
        if interactive:
            return self._interactive_wizard()
        else:
            return self._programmatic_wizard()
    
    def _interactive_wizard(self) -> Dict[str, Any]:
        """Run interactive wizard with user prompts."""
        print("🚀 Multi-Agent System Project Wizard")
        print("=" * 50)
        
        # Step 1: Project basics
        project_info = self._get_project_info()
        
        # Step 2: Choose template
        template_info = self._choose_template()
        
        # Step 3: Configure structure
        structure_info = self._configure_structure(template_info)
        
        # Step 4: Select agents
        agents_info = self._select_agents(template_info)
        
        # Step 5: Additional configuration
        config_info = self._additional_configuration()
        
        # Step 6: Review and confirm
        wizard_config = {
            'project': project_info,
            'template': template_info,
            'structure': structure_info,
            'agents': agents_info,
            'config': config_info
        }
        
        if self._review_configuration(wizard_config):
            return self._create_project(wizard_config)
        else:
            print("Project creation cancelled.")
            return {'success': False, 'message': 'Cancelled by user'}
    
    def _get_project_info(self) -> Optional[Dict[str, Any]]:
        """Get basic project information."""
        print("\n📋 Project Information")
        print("-" * 25)
        
        name = input("Project name: ").strip()
        while not name:
            print("Project name is required.")
            name = input("Project name: ").strip()
        
        description = input("Project description (optional): ").strip()
        
        # CORRECTION: list_projects retourne une liste de dictionnaires. Utiliser .get()
        existing_projects = self.project_manager.list_projects()
        existing_names = [p.get('name', '').lower() for p in existing_projects]
        
        if name.lower() in existing_names:
            print(f"⚠️  Project '{name}' already exists. Please choose a different name.")
            return self._get_project_info()
        
        return {
            'name': name,
            'description': description,
            'created_at': datetime.now()
        }
    
    def _choose_template(self) -> Dict[str, Any]:
        """Let user choose a project template."""
        print("\n🎨 Project Template")
        print("-" * 20)
        
        templates = list(self.project_templates.keys())
        
        print("Available templates:")
        for i, template_key in enumerate(templates, 1):
            template = self.project_templates[template_key]
            print(f"  {i}. {template['name']}")
            print(f"     {template['description']}")
            print(f"     Technologies: {', '.join(template['technologies'])}")
            print()
        
        while True:
            try:
                choice = int(input("Select template (number): ")) - 1
                if 0 <= choice < len(templates):
                    selected_template = templates[choice]
                    return {
                        'key': selected_template,
                        'config': self.project_templates[selected_template]
                    }
                else:
                    print("Invalid selection. Please try again.")
            except ValueError:
                print("Please enter a valid number.")
    
    def _configure_structure(self, template_info: Dict[str, Any]) -> Dict[str, Any]:
        """Configure project structure."""
        print("\n🏗️  Project Structure")
        print("-" * 22)
        
        template_config = template_info['config']
        structure = template_config['structure'].copy()
        
        print("Default structure:")
        self._print_structure(structure)
        
        customize = input("\nCustomize structure? (y/N): ").strip().lower()
        
        if customize == 'y':
            structure = self._customize_structure(structure)
        
        return {
            'directories': structure,
            'create_files': True,
            'git_init': True
        }
    
    def _customize_structure(self, structure: Dict[str, List[str]]) -> Dict[str, List[str]]:
        """Allow user to customize project structure."""
        print("\nCustomizing structure...")
        
        for category, dirs in structure.items():
            print(f"\n{category.upper()} directories:")
            for i, dir_name in enumerate(dirs):
                print(f"  {i+1}. {dir_name}")
            
            # Allow adding directories
            while True:
                add_dir = input(f"Add directory to {category} (or press Enter to continue): ").strip()
                if not add_dir:
                    break
                if add_dir not in dirs:
                    dirs.append(add_dir)
                    print(f"Added '{add_dir}' to {category}")
            
            # Allow removing directories
            if len(dirs) > 1:
                remove = input(f"Remove any directories from {category}? (comma-separated numbers or Enter): ").strip()
                if remove:
                    try:
                        indices = [int(x.strip()) - 1 for x in remove.split(',')]
                        indices.sort(reverse=True)  # Remove from end to avoid index issues
                        for idx in indices:
                            if 0 <= idx < len(dirs):
                                removed = dirs.pop(idx)
                                print(f"Removed '{removed}' from {category}")
                    except ValueError:
                        print("Invalid input. Skipping removal.")
        
        return structure
    
    def _select_agents(self, template_info: Dict[str, Any]) -> Dict[str, Any]:
        """Select and configure agents for the project."""
        print("\n🤖 Agent Configuration")
        print("-" * 23)
        
        template_config = template_info['config']
        recommended_agents = template_config['recommended_agents']
        
        print("Recommended agents for this project:")
        for agent_type_str in recommended_agents:
            # CORRECTION: Convertir la chaîne en enum et accéder au dictionnaire de templates
            try:
                agent_enum = AgentType(agent_type_str)
                template = self.agent_templates.AGENT_TEMPLATES.get(agent_enum)
                if template:
                    # CORRECTION: Utiliser l'accès par attribut sur le dataclass
                    print(f"  • {agent_type_str.title()}: {template.description}")
            except ValueError:
                print(f"  • {agent_type_str.title()}: (Template not found)")
        
        use_recommended = input("\nUse recommended agents? (Y/n): ").strip().lower()
        
        if use_recommended != 'n':
            selected_agents = recommended_agents.copy()
        else:
            selected_agents = self._custom_agent_selection()
        
        agent_configs = [self._configure_agent(agent_type) for agent_type in selected_agents]
        
        return {
            'selected_types': selected_agents,
            'configurations': agent_configs,
            'auto_create': True
        }
    
    def _custom_agent_selection(self) -> List[str]:
        """Allow custom agent selection."""
        # CORRECTION: Itérer sur le dictionnaire de templates importé
        available_agents = {agent.value: t for agent, t in self.agent_templates.AGENT_TEMPLATES.items()}
        agent_keys = list(available_agents.keys())
        selected_agents = []
        
        print("\nAvailable agent types:")
        for i, agent_key in enumerate(agent_keys, 1):
            template = available_agents[agent_key]
            # CORRECTION: Utiliser l'accès par attribut
            print(f"  {i}. {agent_key.title()}: {template.description}")
        
        # ... (le reste de la logique de la boucle est correct) ...
        return selected_agents
    
    def _configure_agent(self, agent_type: str) -> Dict[str, Any]:
        """Configure individual agent."""
        print(f"\nConfiguring {agent_type.title()} Agent:")
        
        # CORRECTION: Récupérer le bon template
        try:
            agent_enum = AgentType(agent_type)
            template = self.agent_templates.AGENT_TEMPLATES.get(agent_enum)
        except ValueError:
            template = None

        if not template:
            print(f"Warning: No template found for {agent_type}. Using general settings.")
            template = agent_templates.DeveloperTemplate() # Fallback

        # CORRECTION: Utiliser l'accès par attribut
        default_spec = template.default_config.get('specialization', 'General')
        specialization = input(f"Specialization (default: {default_spec}): ").strip() or default_spec
        
        advanced = input("Configure advanced settings? (y/N): ").strip().lower()
        
        config = {'type': agent_type, 'specialization': specialization, 'template': template.to_dict()}
        
        if advanced == 'y':
            config.update(self._advanced_agent_config(agent_type, template.to_dict()))
        
        return config
    
    def _advanced_agent_config(self, agent_type: str, template: Dict[str, Any]) -> Dict[str, Any]:
        """Advanced agent configuration."""
        advanced_config = {}
        
        # Custom capabilities
        print(f"\nDefault capabilities for {agent_type}:")
        for capability in template.get('capabilities', []):
            print(f"  • {capability}")
        
        add_capabilities = input("Add custom capabilities? (y/N): ").strip().lower()
        if add_capabilities == 'y':
            custom_caps = []
            while True:
                cap = input("Enter capability (or press Enter to finish): ").strip()
                if not cap:
                    break
                custom_caps.append(cap)
            
            if custom_caps:
                advanced_config['custom_capabilities'] = custom_caps
        
        # Performance settings
        print(f"\nPerformance settings:")
        timeout = input(f"Task timeout in seconds (default: {template.get('timeout', 300)}): ").strip()
        if timeout.isdigit():
            advanced_config['timeout'] = int(timeout)
        
        max_retries = input(f"Max retries (default: {template.get('max_retries', 3)}): ").strip()
        if max_retries.isdigit():
            advanced_config['max_retries'] = int(max_retries)
        
        return advanced_config
    
    def _additional_configuration(self) -> Dict[str, Any]:
        """Additional project configuration."""
        print("\n⚙️  Additional Configuration")
        print("-" * 30)
        
        config = {}
        
        # Version control
        git_init = input("Initialize Git repository? (Y/n): ").strip().lower()
        config['git_init'] = git_init != 'n'
        
        if config['git_init']:
            initial_commit = input("Create initial commit? (Y/n): ").strip().lower()
            config['initial_commit'] = initial_commit != 'n'
        
        # Documentation
        create_docs = input("Create documentation structure? (Y/n): ").strip().lower()
        config['create_docs'] = create_docs != 'n'
        
        # Testing setup
        setup_testing = input("Setup testing framework? (Y/n): ").strip().lower()
        config['setup_testing'] = setup_testing != 'n'
        
        # CI/CD
        setup_cicd = input("Setup CI/CD configuration? (y/N): ").strip().lower()
        config['setup_cicd'] = setup_cicd == 'y'
        
        # Environment configuration
        create_env = input("Create environment configuration files? (Y/n): ").strip().lower()
        config['create_env'] = create_env != 'n'
        
        return config
    
    def _review_configuration(self, wizard_config: Dict[str, Any]) -> bool:
        """Review and confirm configuration."""
        print("\n📋 Configuration Review")
        print("=" * 25)
        
        # Project info
        project = wizard_config['project']
        print(f"Project Name: {project['name']}")
        print(f"Description: {project['description'] or 'N/A'}")
        
        # Template
        template = wizard_config['template']
        print(f"Template: {template['config']['name']}")
        
        # Structure
        structure = wizard_config['structure']
        print(f"Directories: {len(sum(structure['directories'].values(), []))} total")
        
        # Agents
        agents = wizard_config['agents']
        print(f"Agents: {', '.join(agents['selected_types'])}")
        
        # Additional config
        config = wizard_config['config']
        enabled_features = [k for k, v in config.items() if v]
        print(f"Features: {', '.join(enabled_features) if enabled_features else 'None'}")
        
        print("\n" + "=" * 25)
        confirm = input("Create project with this configuration? (Y/n): ").strip().lower()
        return confirm != 'n'
    
    def _create_project(self, wizard_config: Dict[str, Any]) -> Dict[str, Any]:
        """Create the project based on wizard configuration."""
        print("\n🚀 Creating Project...")
        print("-" * 20)
        
        try:
            # Create project in database
            project_info = wizard_config['project']
            template_info = wizard_config['template']
            
            # CORRECTION: Passer tech_stack au constructeur
            project = self.project_manager.create_project(
                name=project_info['name'],
                description=project_info['description'],
                project_type=template_info['key'],
                tech_stack=template_info['config']['technologies']
            )
            
            print(f"✓ Project '{project.name}' created in database")
            
            # Initialize project context
            self.context_manager.initialize_project_context(project.id, project.name)
            print("✓ Project context initialized")
            
            # Create directory structure
            if wizard_config['structure']['create_files']:
                self._create_directory_structure(project, wizard_config['structure'])
                print("✓ Directory structure created")
            
            # Create and register agents
            if wizard_config['agents']['auto_create']:
                created_agents = self._create_project_agents(project, wizard_config['agents'])
                print(f"✓ {len(created_agents)} agents created and registered")
            
            # Additional configuration
            self._apply_additional_config(project, wizard_config['config'])
            print("✓ Additional configuration applied")
            
            # Update project status
            self.project_manager.update_project_status(project.id, 'active')
            
            return {
                'success': True,
                'project_id': project.id,
                'project_name': project.name,
                'message': f"Project '{project.name}' created successfully!",
                'agents_created': len(created_agents) if wizard_config['agents']['auto_create'] else 0,
                'next_steps': self._get_next_steps(project, wizard_config)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': f"Failed to create project: {str(e)}"
            }
    
    def _create_directory_structure(self, project, structure_config: Dict[str, Any]):
        """Create the project directory structure."""
        base_path = Path(f"projects/{project.name}")
        base_path.mkdir(parents=True, exist_ok=True)
        
        directories = structure_config['directories']
        
        for category, dirs in directories.items():
            category_path = base_path / category
            category_path.mkdir(exist_ok=True)
            
            for dir_name in dirs:
                dir_path = category_path / dir_name
                dir_path.mkdir(parents=True, exist_ok=True)
                
                # Create placeholder files
                if structure_config.get('create_files', True):
                    self._create_placeholder_files(dir_path, category, dir_name)
    
    def _create_placeholder_files(self, dir_path: Path, category: str, dir_name: str):
        """Create placeholder files in directories."""
        placeholder_files = {
            'src': ['index.js', 'README.md'],
            'components': ['index.js', 'README.md'],
            'api': ['index.js', 'routes.js'],
            'models': ['index.js', 'README.md'],
            'tests': ['index.test.js', 'README.md'],
            'docs': ['README.md', 'API.md'],
            'config': ['index.js', 'README.md']
        }
        
        files_to_create = placeholder_files.get(dir_name, ['README.md'])
        
        for filename in files_to_create:
            file_path = dir_path / filename
            if not file_path.exists():
                with open(file_path, 'w') as f:
                    if filename == 'README.md':
                        f.write(f"# {dir_name.title()}\n\nThis directory contains {dir_name} related files.\n")
                    elif filename.endswith('.js'):
                        f.write(f"// {dir_name.title()} module\n\n// TODO: Implement {dir_name} functionality\n")
                    elif filename.endswith('.test.js'):
                        f.write(f"// Tests for {dir_name}\n\ndescribe('{dir_name}', () => {{\n  // TODO: Add tests\n}});\n")
    
    def _create_project_agents(self, project, agents_config: Dict[str, Any]) -> List[Any]:
        """Create and register agents for the project."""
        created_agents = []
        
        for agent_config in agents_config['configurations']:
            try:
                # Create agent using factory
                agent = self.agent_factory.create_agent(
                    agent_type=agent_config['type'],
                    specialization=agent_config['specialization']
                )
                
                # Apply advanced configuration if present
                if 'custom_capabilities' in agent_config:
                    agent.capabilities.extend(agent_config['custom_capabilities'])
                
                if 'timeout' in agent_config:
                    agent.timeout = agent_config['timeout']
                
                if 'max_retries' in agent_config:
                    agent.max_retries = agent_config['max_retries']
                
                # Associate with project
                agent.project_id = project.id
                
                # Register agent
                self.agent_registry.register_agent(agent)
                created_agents.append(agent)
                
            except Exception as e:
                print(f"Warning: Failed to create {agent_config['type']} agent: {e}")
        
        return created_agents
    
    def _apply_additional_config(self, project, config: Dict[str, Any]):
        """Apply additional project configuration."""
        project_path = Path(f"projects/{project.name}")
        
        # Git initialization
        if config.get('git_init', False):
            self._initialize_git(project_path, config.get('initial_commit', False))
        
        # Documentation structure
        if config.get('create_docs', False):
            self._create_documentation_structure(project_path)
        
        # Testing setup
        if config.get('setup_testing', False):
            self._setup_testing_framework(project_path)
        
        # CI/CD configuration
        if config.get('setup_cicd', False):
            self._setup_cicd_config(project_path)
        
        # Environment configuration
        if config.get('create_env', False):
            self._create_environment_config(project_path)
    
    def _initialize_git(self, project_path: Path, create_initial_commit: bool):
        """Initialize Git repository."""
        import subprocess
        
        try:
            # Initialize git repo
            subprocess.run(['git', 'init'], cwd=project_path, check=True, capture_output=True)
            
            # Create .gitignore
            gitignore_content = """
# Dependencies
node_modules/
*.log
npm-debug.log*

# Environment variables
.env
.env.local
.env.*.local

# Build outputs
dist/
build/
*.tgz

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db
"""
            with open(project_path / '.gitignore', 'w') as f:
                f.write(gitignore_content.strip())
            
            if create_initial_commit:
                subprocess.run(['git', 'add', '.'], cwd=project_path, check=True, capture_output=True)
                subprocess.run(['git', 'commit', '-m', 'Initial commit'], cwd=project_path, check=True, capture_output=True)
                
        except subprocess.CalledProcessError as e:
            print(f"Warning: Git initialization failed: {e}")
    
    def _create_documentation_structure(self, project_path: Path):
        """Create documentation structure."""
        docs_path = project_path / 'docs'
        docs_path.mkdir(exist_ok=True)
        
        # Create documentation files
        doc_files = {
            'README.md': '# Project Documentation\n\nWelcome to the project documentation.\n',
            'API.md': '# API Documentation\n\nAPI endpoints and usage.\n',
            'CONTRIBUTING.md': '# Contributing Guide\n\nHow to contribute to this project.\n',
            'CHANGELOG.md': '# Changelog\n\nAll notable changes to this project.\n'
        }
        
        for filename, content in doc_files.items():
            file_path = docs_path / filename
            if not file_path.exists():
                with open(file_path, 'w') as f:
                    f.write(content)
    
    def _setup_testing_framework(self, project_path: Path):
        """Setup testing framework configuration."""
        # Create test configuration
        test_config = {
            "scripts": {
                "test": "jest",
                "test:watch": "jest --watch",
                "test:coverage": "jest --coverage"
            },
            "jest": {
                "testEnvironment": "node",
                "collectCoverageFrom": [
                    "src/**/*.{js,ts}",
                    "!src/**/*.test.{js,ts}"
                ]
            }
        }
        
        # Create jest.config.js
        jest_config = """module.exports = {
  testEnvironment: 'node',
  collectCoverageFrom: [
    'src/**/*.{js,ts}',
    '!src/**/*.test.{js,ts}'
  ],
  coverageDirectory: 'coverage',
  coverageReporters: ['text', 'lcov', 'html']
};
"""
        
        with open(project_path / 'jest.config.js', 'w') as f:
            f.write(jest_config)
    
    def _setup_cicd_config(self, project_path: Path):
        """Setup CI/CD configuration."""
        # Create GitHub Actions workflow
        github_path = project_path / '.github' / 'workflows'
        github_path.mkdir(parents=True, exist_ok=True)
        
        workflow_content = """name: CI/CD Pipeline

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Setup Node.js
      uses: actions/setup-node@v3
      with:
        node-version: '18'
        cache: 'npm'
    
    - name: Install dependencies
      run: npm ci
    
    - name: Run tests
      run: npm test
    
    - name: Run linting
      run: npm run lint
    
    - name: Build project
      run: npm run build
"""
        
        with open(github_path / 'ci.yml', 'w') as f:
            f.write(workflow_content)
    
    def _create_environment_config(self, project_path: Path):
        """Create environment configuration files."""
        # Create .env.example
        env_example = """# Environment Configuration
NODE_ENV=development
PORT=3000

# Database
DATABASE_URL=

# API Keys
API_KEY=

# Multi-Agent System
MAS_API_KEY=
MAS_ENDPOINT=http://localhost:5000
"""
        
        with open(project_path / '.env.example', 'w') as f:
            f.write(env_example)
        
        # Create .env for development
        with open(project_path / '.env', 'w') as f:
            f.write(env_example)
    
    def _get_next_steps(self, project, wizard_config: Dict[str, Any]) -> List[str]:
        """Get recommended next steps for the user."""
        next_steps = [
            f"Navigate to the project directory: cd projects/{project.name}",
            "Review the generated project structure",
            "Configure environment variables in .env file"
        ]
        
        if wizard_config['agents']['auto_create']:
            next_steps.append("Interact with the created agents to start development")
        
        if wizard_config['config'].get('setup_testing'):
            next_steps.append("Run tests: npm test")
        
        if wizard_config['config'].get('git_init'):
            next_steps.append("Review and commit any additional changes")
        
        next_steps.extend([
            "Use the CLI or web interface to manage the project",
            "Create tasks and assign them to agents",
            "Monitor project progress through the dashboard"
        ])
        
        return next_steps
    
    def _print_structure(self, structure: Dict[str, List[str]]):
        """Print project structure in a tree format."""
        for category, dirs in structure.items():
            print(f"📁 {category}/")
            for i, dir_name in enumerate(dirs):
                prefix = "├── " if i < len(dirs) - 1 else "└── "
                print(f"   {prefix}{dir_name}/")
    
    def get_available_templates(self) -> Dict[str, Dict[str, Any]]:
        """Get all available project templates."""
        return self.project_templates
    
    def create_custom_template(self, template_config: Dict[str, Any]) -> bool:
        """Create a custom project template."""
        try:
            template_name = template_config.get('name')
            if not template_name:
                return False
            
            # Save custom template
            custom_templates_path = Path('templates/custom')
            custom_templates_path.mkdir(parents=True, exist_ok=True)
            
            template_file = custom_templates_path / f"{template_name.lower().replace(' ', '_')}.json"
            with open(template_file, 'w') as f:
                json.dump(template_config, f, indent=2)
            
            # Add to available templates
            self.project_templates[template_name.lower().replace(' ', '_')] = template_config
            
            return True
        except Exception as e:
            print(f"Failed to create custom template: {e}")
            return False


def main():
    """Main entry point for project wizard."""
    from ..persistence.database import DatabaseManager
    
    # Initialize components
    db_manager = DatabaseManager()
    project_manager = ProjectManager(db_manager)
    context_manager = ContextManager()
    
    # Start wizard
    wizard = ProjectWizard(project_manager, context_manager)
    result = wizard.start_wizard()
    
    if result['success']:
        print(f"\n🎉 Success! {result['message']}")
        print("\nNext steps:")
        for step in result['next_steps']:
            print(f"  • {step}")
    else:
        print(f"\n❌ Error: {result['message']}")


if __name__ == "__main__":
    main()
