"""
Command Line Interface for the Multi-Agent System.
Provides interactive CLI with commands for project management, agent operations, and system monitoring.
"""

import os
import sys
import json
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt, Confirm
from rich.syntax import Syntax
from rich.tree import Tree

from agents.prompt_manager import ModularPromptManager
from context.project_context import ProjectContextManager
from context.snapshot_manager import SnapshotManager
from core.contextual_memory_manager import ContextualMemoryManager
from core.project_manager import ProjectManager
from core.context_manager import ContextManager
from agents.registry import AgentRegistry
from agents.factory import AgentFactory
from persistence.database import DatabaseManager
from monitoring.performance_monitor import PerformanceMonitor
from core.memory_system import MemorySystem


class CLI:
    """Interactive Command Line Interface for the Multi-Agent System."""
    
    def __init__(self):
        self.console = Console()
        self.db_manager: Optional[DatabaseManager] = None
        self.performance_monitor: Optional[PerformanceMonitor] = None
        self.agent_registry: Optional[AgentRegistry] = None
        self.agent_factory: Optional[AgentFactory] = None
        self.project_context_manager: Optional[ProjectContextManager] = None
        self.project_manager: Optional[ProjectManager] = None
        self.current_project_id: Optional[str] = None
        
    def initialize(self):
        """Initialize all system components in the correct order of dependency."""
        try:
            with self.console.status("[bold green]Initializing system components...") as status:
                
                status.update("Connecting to database...")
                self.db_manager = DatabaseManager()
                
                status.update("Starting monitors...")
                self.performance_monitor = PerformanceMonitor()
                
                status.update("Setting up core managers...")
                self.project_context_manager = ProjectContextManager()
                
                # CORRECTION : Ajouter le FileContextManager
                from context.file_context import FileContextManager
                file_context_manager = FileContextManager()
                
                snapshot_manager = SnapshotManager(db_manager=self.db_manager)
                memory_system = MemorySystem(db_manager=self.db_manager)
                self.agent_registry = AgentRegistry(db_manager=self.db_manager)

                # Ces managers dépendent d'autres composants
                contextual_memory_manager = ContextualMemoryManager(
                    db_manager=self.db_manager,
                    memory_system=memory_system,
                    agent_registry=self.agent_registry,
                    project_context_manager=self.project_context_manager,
                    file_context_manager=file_context_manager,  # CORRECTION : Passer le file_context_manager
                    dependency_tracker=None,   # À implémenter si nécessaire
                    snapshot_manager=snapshot_manager
                )
                prompt_manager = ModularPromptManager(memory_manager=contextual_memory_manager)
                
                # Configuration pour la factory d'agents
                agent_config = {
                    "llm_config": {
                        "config_list": [{"model": "gpt-4", "api_key": os.environ.get("OPENAI_API_KEY")}],
                        "temperature": 0.7,
                    }
                }

                status.update("Initializing agent factory...")
                self.agent_factory = AgentFactory(
                    db_manager=self.db_manager,
                    memory_manager=contextual_memory_manager,
                    prompt_manager=prompt_manager,
                    config=agent_config
                )

                status.update("Initializing project manager...")
                self.project_manager = ProjectManager(
                    db_manager=self.db_manager,
                    agent_factory=self.agent_factory,
                    agent_registry=self.agent_registry,
                    project_context=self.project_context_manager,
                    snapshot_manager=snapshot_manager,
                    performance_monitor=self.performance_monitor,
                    file_context_manager=file_context_manager  # CORRECTION : Ajouter file_context_manager
                )
            
            self.console.print("[green]✓[/green] Multi-Agent System initialized successfully")
            return True
        except Exception as e:
            self.console.print(f"[red]✗[/red] Failed to initialize system: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
        
           
    def run(self):
        """Main CLI loop."""
        if not self.initialize():
            return
        self.show_welcome()
        while True:
            try:
                command = self.get_command()
                if command.lower() in ['quit', 'exit']:
                    self.console.print("[yellow]Goodbye![/yellow]")
                    break
                if command:
                    self.execute_command(command)
            except KeyboardInterrupt:
                self.console.print("\n[yellow]Operation cancelled by user[/yellow]")
            except Exception as e:
                self.console.print(f"[red]Error: {str(e)}[/red]")
    
    def show_welcome(self):
        """Display welcome message and system status."""
        welcome_text = """
        🤖 [bold]Multi-Agent Development System[/bold] 🤖
        
        A sophisticated multi-agent system for software development,
        featuring intelligent agents, contextual memory, and collaborative workflows.
        
        Type 'help' for available commands or 'quit' to exit.
        """
        self.console.print(Panel(welcome_text, title="[bold blue]Welcome[/bold blue]", border_style="blue", expand=False))
        self.show_status()
    
    def show_status(self):
        """Display current system status."""
        table = Table(title="System Status")
        table.add_column("Component", style="cyan", no_wrap=True)
        table.add_column("Status", style="green")
        table.add_column("Details")

        db_status = "Connected" if self.db_manager else "Disconnected"
        pm_status = "Ready" if self.project_manager else "Not Ready"
        ar_status = "Ready" if self.agent_registry else "Not Ready"
        
        project_name = "None"
        if self.current_project_id and self.project_manager:
            project = self.project_manager.get_project(self.current_project_id)
            if project:
                project_name = project.get('name') if isinstance(project, dict) else project.name

        agent_count = 0
        if self.agent_registry and self.current_project_id:
            agent_count = len(self.agent_registry.list_agents(self.current_project_id))
            
        components = [
            ("Database", db_status, "PostgreSQL"),
            ("Project Manager", pm_status, ""),
            ("Agent Registry", ar_status, f"{agent_count} agents registered"),
            ("Current Project", project_name, f"ID: {self.current_project_id}" if self.current_project_id else ""),
        ]
        
        for name, status, details in components:
            table.add_row(name, status, details)
        
        self.console.print(table)
    
    def get_command(self):
        """Get command from user."""
        prompt_text = "[bold blue]mas[/bold blue]"
        if self.current_project_id and self.project_manager:
            project = self.project_manager.get_project(self.current_project_id)
            if project:
                project_name = project.get('name') if isinstance(project, dict) else project.name
                prompt_text += f" [dim]({project_name})[/dim]"
        prompt_text += " > "
        return Prompt.ask(prompt_text, default="").strip()
    
    def execute_command(self, command: str):
        """Execute a CLI command."""
        parts = command.split()
        cmd = parts[0].lower()
        args = parts[1:]
        
        commands = {
            'help': self.show_help,
            'status': self.show_status,
            'project': lambda: self.handle_project_command(args),
            'agent': lambda: self.handle_agent_command(args),
            'task': lambda: self.handle_task_command(args),
            'context': lambda: self.handle_context_command(args),
            'monitor': lambda: self.handle_monitor_command(args),
            'config': lambda: self.handle_config_command(args),
        }
        
        handler = commands.get(cmd)
        if handler:
            handler()
        else:
            self.console.print(f"[red]Unknown command: {cmd}[/red]. Type 'help' for options.")
    
    def show_help(self):
        """Display help information."""
        help_table = Table(title="Available Commands")
        help_table.add_column("Command", style="cyan")
        help_table.add_column("Description")
        help_table.add_column("Usage")
        
        commands = [
            ("help", "Show this help message", "help"),
            ("status", "Show system status", "status"),
            ("project", "Project management", "project [create|list|load|info|delete]"),
            ("agent", "Agent management", "agent [list|create|info|remove]"),
            ("task", "Task management", "task [create|list|run|status]"),
            ("context", "Context management", "context [show|update|clear|files|dependencies]"),
            ("monitor", "System monitoring", "monitor [performance|agents|system]"),
            ("config", "Configuration", "config [show|set|reset]"),
            ("quit/exit", "Exit the system", "quit"),
        ]
        
        for cmd, desc, usage in commands:
            help_table.add_row(cmd, desc, usage)
        
        self.console.print(help_table)
    
    def handle_project_command(self, args: List[str]):
        """Handle project-related commands."""
        if not self.project_manager:
            self.console.print("[red]Project Manager is not initialized.[/red]")
            return

        if not args:
            self.console.print("Usage: project [create|list|load|info|delete]")
            return
            
        subcommand = args[0]
        
        if subcommand == 'create': self.create_project()
        elif subcommand == 'list': self.list_projects()
        elif subcommand == 'load': self.load_project(args[1] if len(args) > 1 else None)
        elif subcommand == 'info': self.show_project_info()
        elif subcommand == 'delete': self.delete_project(args[1] if len(args) > 1 else None)
        else: self.console.print(f"Unknown project command: {subcommand}")

    def create_project(self):
        """Create a new project interactively."""
        if not self.project_manager:
            self.console.print("[red]Project Manager not initialized.[/red]")
            return
        
        self.console.print("[bold]Creating New Project[/bold]")
        name = Prompt.ask("Project name")
        if not name:
            self.console.print("[red]Project name cannot be empty.[/red]")
            return
        
        description = Prompt.ask("Project description", default="")
        project_type = Prompt.ask("Project type", choices=["web_app", "api", "mobile_app"], default="web_app")
        tech_stack_str = Prompt.ask("Technologies (comma-separated)", default="python, fastapi, react")
        tech_stack = [tech.strip() for tech in tech_stack_str.split(',') if tech.strip()]

        try:
            with self.console.status("[bold green]Creating project...") as status:
                status.update("Initializing project structure...")
                
                project_id = self.project_manager.create_project(
                    name=name,
                    description=description,
                    project_type=project_type,
                    tech_stack=tech_stack
                )
                
                if project_id:
                    status.update("Setting up project context...")
                    self.current_project_id = project_id
                    
                    status.update("Project created successfully!")
                    self.console.print(f"[green]✓[/green] Project '{name}' created with ID: {project_id}")
                    
                    # Afficher les agents créés
                    if self.agent_registry:
                        agents = self.agent_registry.list_agents(project_id)
                        if agents:
                            self.console.print(f"[green]✓[/green] {len(agents)} agents created for the project:")
                            for agent in agents:
                                self.console.print(f"  • {agent.name} ({agent.agent_type})")
                else:
                    self.console.print("[red]✗[/red] Failed to create project")
                    
        except Exception as e:
            self.console.print(f"[red]✗[/red] Failed to create project: {e}")
            import traceback
            traceback.print_exc()

    def load_project(self, project_id: Optional[str]):
        """Load a project."""
        if not self.project_manager:
            self.console.print("[red]Project Manager not initialized.[/red]")
            return
        if not project_id:
            self.console.print("Usage: project load <project_id>")
            return
        
        try:
            with self.console.status(f"[bold green]Loading project {project_id}...") as status:
                project = self.project_manager.load_project(project_id)
                if project:
                    self.current_project_id = project_id
                    project_name = project.get('name') if isinstance(project, dict) else project.name
                    self.console.print(f"[green]✓[/green] Project '{project_name}' loaded.")
                    
                    # Afficher les agents disponibles
                    if self.agent_registry:
                        agents = self.agent_registry.list_agents(project_id)
                        if agents:
                            self.console.print(f"[green]✓[/green] {len(agents)} agents available:")
                            for agent in agents:
                                self.console.print(f"  • {agent.name} ({agent.agent_type})")
                        else:
                            self.console.print("[yellow]⚠[/yellow] No agents found for this project")
                else:
                    self.console.print(f"[red]Project with ID '{project_id}' not found.[/red]")
        except Exception as e:
            self.console.print(f"[red]Error loading project: {str(e)}[/red]")

    def list_projects(self):
        """List all projects."""
        if not self.project_manager:
            self.console.print("[red]Project Manager not initialized.[/red]")
            return
        
        try:
            projects = self.project_manager.list_projects()
            if not projects:
                self.console.print("No projects found.")
                return

            table = Table(title="Projects")
            table.add_column("ID", style="dim")
            table.add_column("Name", style="cyan")
            table.add_column("Type")
            table.add_column("Status")
            table.add_column("Last Modified")

            for project in projects:
                # Projects are returned as dictionaries from list_projects
                table.add_row(
                    project['id'][:8] + "...",  # Truncate ID for display
                    project['name'],
                    project['project_type'],
                    project['status'],
                    project['updated_at'][:19] if project['updated_at'] else "N/A"  # Format datetime
                )
            self.console.print(table)
        except Exception as e:
            self.console.print(f"[red]Error listing projects: {str(e)}[/red]")
    
   
    def delete_project(self, project_id: Optional[str]):
        """Delete a project."""
        if not self.project_manager:
            self.console.print("[red]Project Manager not initialized.[/red]")
            return
        if not project_id:
            self.console.print("Usage: project delete <project_id>")
            return
        
        try:
            project = self.project_manager.get_project(project_id)
            if not project:
                self.console.print(f"[red]Project '{project_id}' not found.[/red]")
                return

            project_name = project.get('name') if isinstance(project, dict) else project.name
            
            if Confirm.ask(f"Are you sure you want to delete project '{project_name}'?"):
                if self.project_manager.delete_project(project_id):
                    if self.current_project_id == project_id:
                        self.current_project_id = None
                    self.console.print(f"[green]✓[/green] Project '{project_name}' deleted.")
                else:
                    self.console.print(f"[red]✗[/red] Failed to delete project.")
        except Exception as e:
            self.console.print(f"[red]Error deleting project: {str(e)}[/red]")
    
    def show_project_info(self):
        """Show current project information."""
        if not self.project_manager:
            self.console.print("[red]Project Manager not initialized.[/red]")
            return
        if not self.current_project_id:
            self.console.print("No project loaded. Use 'project load <id>'.")
            return
        
        try:
            project = self.project_manager.get_project(self.current_project_id)
            if not project:
                self.console.print(f"[red]Project with ID '{self.current_project_id}' not found.[/red]")
                return

            # Gérer le cas où project est un dictionnaire ou un objet
            if isinstance(project, dict):
                info_table = Table(title=f"Project: {project.get('name', 'Unknown')}")
                info_table.add_column("Property", style="cyan")
                info_table.add_column("Value")
                
                info_table.add_row("ID", project.get('id', 'N/A'))
                info_table.add_row("Name", project.get('name', 'N/A'))
                info_table.add_row("Description", project.get('description', 'N/A') or "N/A")
                info_table.add_row("Type", project.get('project_type', 'N/A'))
                info_table.add_row("Status", project.get('status', 'N/A'))
                info_table.add_row("Tech Stack", ", ".join(project.get('tech_stack', [])))
                info_table.add_row("Current Phase", project.get('current_phase', 'N/A'))
                info_table.add_row("Completion", f"{project.get('completion_percentage', 0):.1f}%")
                info_table.add_row("Created", project.get('created_at', 'N/A'))
                info_table.add_row("Updated", project.get('updated_at', 'N/A'))
            else:
                # Si c'est un objet Project
                info_table = Table(title=f"Project: {project.name}")
                info_table.add_column("Property", style="cyan")
                info_table.add_column("Value")
                
                info_table.add_row("ID", project.id)
                info_table.add_row("Name", project.name)
                info_table.add_row("Description", project.description or "N/A")
                info_table.add_row("Type", project.project_type)
                info_table.add_row("Status", project.status.value if hasattr(project.status, 'value') else str(project.status))
                info_table.add_row("Tech Stack", ", ".join(project.tech_stack))
                info_table.add_row("Current Phase", project.current_phase)
                info_table.add_row("Completion", f"{project.completion_percentage:.1f}%")
                info_table.add_row("Created", project.created_at.strftime("%Y-%m-%d %H:%M") if project.created_at else "N/A")
                info_table.add_row("Updated", project.updated_at.strftime("%Y-%m-%d %H:%M") if project.updated_at else "N/A")
            
            self.console.print(info_table)
            
            # Afficher les agents du projet
            if self.agent_registry:
                agents = self.agent_registry.list_agents(self.current_project_id)
                if agents:
                    agents_table = Table(title="Project Agents")
                    agents_table.add_column("Name", style="cyan")
                    agents_table.add_column("Type")
                    agents_table.add_column("Status")
                    agents_table.add_column("Specialization")
                    
                    for agent in agents:
                        specialization = agent.config.specialization if agent.config and agent.config.specialization else "General"
                        agents_table.add_row(
                            agent.name or "Unnamed",
                            agent.agent_type or "Unknown",
                            agent.status.value if agent.status else "Unknown",
                            specialization
                        )
                    
                    self.console.print(agents_table)
                    
        except Exception as e:
            self.console.print(f"[red]Error showing project info: {str(e)}[/red]")

    def show_context(self):
        """Show current project context."""
        if not self.project_manager or not self.project_context_manager:
            self.console.print("[red]Required managers not initialized.[/red]")
            return
            
        if not self.current_project_id:
            self.console.print("[red]Please load a project first[/red]")
            return
            
        try:
            project = self.project_manager.get_project(self.current_project_id)
            if not project:
                self.console.print("[red]Current project not found[/red]")
                return
                
            context = self.project_context_manager.get_project_context(self.current_project_id)
            
            if not context:
                self.console.print("No context available for current project")
                return
            
            # Context summary
            summary_table = Table(title="Project Context Summary")
            summary_table.add_column("Metric", style="cyan")
            summary_table.add_column("Value")
            
            summary_table.add_row("Files tracked", str(len(context.get('files', {}))))
            summary_table.add_row("Dependencies", str(len(context.get('dependencies', {}))))
            summary_table.add_row("Current phase", context.get('phase', 'N/A'))
            summary_table.add_row("Architectural decisions", str(len(context.get('architecture', {}).get('decisions', []))))
            summary_table.add_row("Technical debt items", str(len(context.get('technical_debt', []))))
            
            self.console.print(summary_table)
            
            # Recent activity
            timeline = context.get('timeline', {})
            phases_history = timeline.get('phases_history', [])
            if phases_history:
                self.console.print(f"\n[bold]Phase History:[/bold]")
                for phase_info in phases_history[-3:]:  # Show last 3 phases
                    phase = phase_info.get('phase', 'Unknown')
                    started = phase_info.get('started_at', 'Unknown')
                    completed = phase_info.get('completed_at', 'In Progress')
                    self.console.print(f"  • {phase}: {started} - {completed}")
            
        except Exception as e:
            self.console.print(f"[red]Error showing context: {str(e)}[/red]")

    def handle_agent_command(self, args: List[str]):
        """Handle agent-related commands."""
        if not args:
            self.console.print("Usage: agent [list|create|info|remove]")
            return
            
        subcommand = args[0]

        if subcommand == 'list':
            self.list_agents()
        elif subcommand == 'create':
            self.create_agent()
        elif subcommand == 'info':
            if len(args) > 1:
                self.show_agent_info(args[1])
            else:
                self.console.print("Usage: agent info <agent_id>")
        elif subcommand == 'remove':
            if len(args) > 1:
                self.remove_agent(args[1])
            else:
                self.console.print("Usage: agent remove <agent_id>")
        else:
            self.console.print(f"Unknown agent command: {subcommand}")
    
    def list_agents(self):
        """List all agents for the current project."""
        if not self.agent_registry:
            self.console.print("[red]Agent Registry not initialized.[/red]")
            return
        
        if not self.current_project_id:
            self.console.print("[red]No project loaded. Use 'project load <id>' first.[/red]")
            return
            
        try:
            agents = self.agent_registry.list_agents(self.current_project_id)
            
            if not agents:
                self.console.print("No agents registered for this project.")
                return
            
            table = Table(title=f"Agents for Project {self.current_project_id[:8]}...")
            table.add_column("ID", style="cyan")
            table.add_column("Type")
            table.add_column("Name")
            table.add_column("Status")
            table.add_column("Specialization")
            
            for agent in agents:
                specialization = agent.config.specialization if agent.config and agent.config.specialization else "General"
                table.add_row(
                    agent.agent_id or "Unknown",
                    agent.agent_type or "Unknown",
                    agent.name or "Unnamed",
                    agent.status.value if agent.status else "Unknown",
                    specialization
                )
            
            self.console.print(table)
            
        except Exception as e:
            self.console.print(f"[red]Error listing agents: {str(e)}[/red]")
            import traceback
            traceback.print_exc()

    def create_agent(self):
        """Create a new agent interactively."""
        if not self.agent_factory or not self.agent_registry:
            self.console.print("[red]Required components not initialized.[/red]")
            return
            
        if not self.current_project_id:
            self.console.print("[red]Please load a project first.[/red]")
            return
            
        self.console.print("[bold]Creating New Agent[/bold]")
        
        try:
            agent_type = Prompt.ask(
                "Agent type",
                choices=["developer", "architect", "analyzer", "coordinator", "tester", "reviewer"],
                default="developer"
            )
            
            specialization = Prompt.ask("Specialization (optional)", default="")
            agent_name = Prompt.ask("Agent name (optional)", default="")
            
            with self.console.status("[bold green]Creating agent...") as status:
                agent = self.agent_factory.create_agent(
                    agent_type=agent_type, 
                    project_id=self.current_project_id,
                    name=agent_name if agent_name else None,
                    specialization=specialization
                )
                
                status.update("Registering agent...")
                self.agent_registry.register_agent(agent)
                
                self.console.print(f"[green]✓[/green] Agent '{agent.name}' created successfully")
                self.console.print(f"  • Type: {agent.agent_type}")
                self.console.print(f"  • Specialization: {specialization or 'General'}")
                self.console.print(f"  • ID: {agent.agent_id}")
            
        except Exception as e:
            self.console.print(f"[red]✗[/red] Failed to create agent: {str(e)}")
            import traceback
            traceback.print_exc()

    def remove_agent(self, agent_id: str):
        """Remove an agent."""
        if not self.agent_registry:
            self.console.print("[red]Agent Registry not initialized.[/red]")
            return
            
        if not self.current_project_id:
            self.console.print("[red]Please load a project first.[/red]")
            return
            
        try:
            agent = self.agent_registry.get_agent(self.current_project_id, agent_id)
            if not agent:
                self.console.print(f"[red]Agent '{agent_id}' not found[/red]")
                return
                
            if Confirm.ask(f"Are you sure you want to remove agent '{agent.name}' ({agent_id})?"):
                self.agent_registry.unregister_agent(self.current_project_id, agent_id)
                self.console.print(f"[green]✓[/green] Agent '{agent.name}' removed")
            else:
                self.console.print("Operation cancelled")
                
        except Exception as e:
            self.console.print(f"[red]Error removing agent: {str(e)}[/red]")
    
    def show_agent_info(self, agent_id: str):
        """Show detailed agent information."""
        if not self.agent_registry:
            self.console.print("[red]Agent Registry not initialized.[/red]")
            return
            
        if not self.current_project_id:
            self.console.print("[red]Please load a project first.[/red]")
            return
            
        try:
            agent = self.agent_registry.get_agent(self.current_project_id, agent_id)
            if not agent:
                self.console.print(f"Agent '{agent_id}' not found")
                return
            
            info_table = Table(title=f"Agent: {agent.name}")
            info_table.add_column("Property", style="cyan")
            info_table.add_column("Value")
            
            info_table.add_row("ID", agent.agent_id or "N/A")
            info_table.add_row("Name", agent.name or "N/A")
            info_table.add_row("Type", agent.agent_type or "N/A")
            info_table.add_row("Status", agent.status.value if agent.status else "N/A")
            info_table.add_row("Specialization", agent.config.specialization if agent.config else "General")
            info_table.add_row("Project ID", agent.project_id or "N/A")
            info_table.add_row("Created", agent.created_at.strftime("%Y-%m-%d %H:%M:%S") if hasattr(agent, 'created_at') and agent.created_at else "N/A")
            
            self.console.print(info_table)
            
            # Show capabilities if available
            if hasattr(agent, 'get_capabilities'):
                capabilities = agent.get_capabilities()
                if capabilities:
                    self.console.print(f"\n[bold]Capabilities:[/bold]")
                    for capability in capabilities[:10]:  # Show first 10
                        self.console.print(f"  • {capability}")
                    if len(capabilities) > 10:
                        self.console.print(f"  ... and {len(capabilities) - 10} more")
                        
            # Show specialization info if available
            if hasattr(agent, 'get_specialization_info'):
                spec_info = agent.get_specialization_info()
                if spec_info:
                    self.console.print(f"\n[bold]Specialization Details:[/bold]")
                    for key, value in spec_info.items():
                        if isinstance(value, list):
                            self.console.print(f"  • {key}: {', '.join(value[:3])}{'...' if len(value) > 3 else ''}")
                        else:
                            self.console.print(f"  • {key}: {value}")
                   
        except Exception as e:
            self.console.print(f"[red]Error showing agent info: {str(e)}[/red]")
    
    def handle_task_command(self, args: List[str]):
        """Handle task-related commands."""
        if not args:
            self.console.print("Usage: task [create|list|run|status]")
            return
            
        subcommand = args[0]
        
        if subcommand == 'create':
            self.create_task()
        elif subcommand == 'list':
            self.list_tasks()
        elif subcommand == 'run':
            if len(args) > 1:
                try:
                    asyncio.run(self.run_task(args[1]))
                except Exception as e:
                    self.console.print(f"[red]Error running task: {str(e)}[/red]")
            else:
                self.console.print("Usage: task run <task_description>")
        elif subcommand == 'status':
            if len(args) > 1:
                self.show_task_status(args[1])
            else:
                self.list_tasks()
        else:
            self.console.print(f"Unknown task command: {subcommand}")
    
    def create_task(self):
        """Create a new task interactively."""
        if not self.current_project_id:
            self.console.print("[red]Please load a project first[/red]")
            return
            
        if not self.agent_registry:
            self.console.print("[red]Agent Registry not initialized.[/red]")
            return
            
        self.console.print("[bold]Creating New Task[/bold]")
        
        try:
            task_type = Prompt.ask(
                "Task type",
                choices=["analysis", "development", "testing", "review", "architecture"],
                default="development"
            )
            
            description = Prompt.ask("Task description")
            if not description or not description.strip():
                self.console.print("[red]Task description cannot be empty[/red]")
                return
                
            priority = Prompt.ask("Priority", choices=["low", "medium", "high", "critical"], default="medium")
            
            # Show available agents
            agents = self.agent_registry.list_agents(self.current_project_id)
            if not agents:
                self.console.print("[red]No agents available. Create an agent first.[/red]")
                return
            
            self.console.print("\nAvailable agents:")
            for i, agent in enumerate(agents):
                specialization = agent.config.specialization if agent.config and agent.config.specialization else "General"
                self.console.print(f"  {i+1}. {agent.name} ({agent.agent_type}) - {specialization}")
            
            try:
                agent_choice = int(Prompt.ask("Select agent (number)", default="1")) - 1
                if 0 <= agent_choice < len(agents):
                    selected_agent = agents[agent_choice]
                    
                    # Execute the task immediately
                    with self.console.status("[bold green]Executing task...") as status:
                        result = self.project_manager.execute_task(self.current_project_id, description)
                        
                        if result.get("error"):
                            self.console.print(f"[red]✗[/red] Task failed: {result['error']}")
                        else:
                            self.console.print(f"[green]✓[/green] Task completed successfully")
                            
                            # Show results if available
                            if result.get("agents_results"):
                                self.console.print("\n[bold]Results:[/bold]")
                                for agent_result in result["agents_results"]:
                                    agent_name = agent_result.get("agent", "Unknown")
                                    if agent_result.get("error"):
                                        self.console.print(f"  • {agent_name}: [red]Error - {agent_result['error']}[/red]")
                                    else:
                                        result_data = agent_result.get("result", {})
                                        if isinstance(result_data, dict):
                                            success = result_data.get("success", False)
                                            message = result_data.get("message", "Task completed")
                                            status_color = "green" if success else "yellow"
                                            self.console.print(f"  • {agent_name}: [{status_color}]{message}[/{status_color}]")
                                        else:
                                            self.console.print(f"  • {agent_name}: {result_data}")
                            
                            # Show completion info
                            completion_delta = result.get("completion_delta", 0)
                            if completion_delta > 0:
                                self.console.print(f"\n[green]Project completion increased by {completion_delta}%[/green]")
                   
                else:
                    self.console.print("[red]Invalid agent selection[/red]")
                    
            except (ValueError, IndexError):
                self.console.print("[red]Invalid selection[/red]")
                
        except Exception as e:
            self.console.print(f"[red]Error creating/executing task: {str(e)}[/red]")
            import traceback
            traceback.print_exc()
    
    def list_tasks(self):
        """List all tasks."""
        if not self.current_project_id:
            self.console.print("[red]Please load a project first[/red]")
            return
            
        # For now, show a placeholder since task storage isn't fully implemented
        self.console.print("[yellow]Task history not yet fully implemented[/yellow]")
        self.console.print("Use 'task create' to create and execute a new task")
    
    def show_task_status(self, task_id: str):
        """Show task status."""
        self.console.print(f"[yellow]Task status for '{task_id}' not yet implemented[/yellow]")
    
    async def run_task(self, task_description: str):
        """Run a specific task by description."""
        if not self.current_project_id:
            self.console.print("[red]Please load a project first[/red]")
            return
            
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        ) as progress:
            task = progress.add_task(f"Running task: {task_description}...", total=None)
            
            try:
                result = self.project_manager.execute_task(self.current_project_id, task_description)
                
                if result.get("error"):
                    progress.update(task, description=f"Task failed: {result['error']}")
                    self.console.print(f"[red]✗[/red] Task failed: {result['error']}")
                else:
                    progress.update(task, description="Task completed successfully")
                    self.console.print(f"[green]✓[/green] Task completed successfully")
                    
                    # Show detailed results
                    if result.get("agents_results"):
                        for agent_result in result["agents_results"]:
                            agent_name = agent_result.get("agent", "Unknown")
                            if agent_result.get("error"):
                                self.console.print(f"  • {agent_name}: [red]{agent_result['error']}[/red]")
                            else:
                                result_data = agent_result.get("result", {})
                                if isinstance(result_data, dict) and result_data.get("message"):
                                    self.console.print(f"  • {agent_name}: {result_data['message']}")
                
            except Exception as e:
                progress.update(task, description=f"Task failed: {str(e)}")
                self.console.print(f"[red]✗[/red] Task failed: {str(e)}")
                raise
    
    def handle_context_command(self, args: List[str]):
        """Handle context-related commands."""
        if not args:
            self.console.print("Usage: context [show|update|clear|files|dependencies]")
            return
            
        if not self.current_project_id:
            self.console.print("[red]Please load a project first[/red]")
            return
            
        subcommand = args[0]
        
        if subcommand == 'show':
            self.show_context()
        elif subcommand == 'update':
            self.update_context()
        elif subcommand == 'clear':
            self.clear_context()
        elif subcommand == 'files':
            self.show_context_files()
        elif subcommand == 'dependencies':
            self.show_context_dependencies()
        else:
            self.console.print(f"Unknown context command: {subcommand}")
    
    def update_context(self):
        """Update project context."""
        if not self.project_context_manager:
            self.console.print("[red]Project Context Manager not initialized.[/red]")
            return
            
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console
        ) as progress:
            task = progress.add_task("Updating project context...", total=None)
            
            try:
                # Update context through the context manager
                self.project_context_manager.update_project_context(
                    self.current_project_id,
                    {"last_update": datetime.now().isoformat()}
                )
                
                progress.update(task, description="Context updated successfully")
                self.console.print("[green]✓[/green] Project context updated")
                
            except Exception as e:
                progress.update(task, description=f"Context update failed: {str(e)}")
                self.console.print(f"[red]Error updating context: {str(e)}[/red]")
    
    def clear_context(self):
        """Clear project context."""
        if not self.project_context_manager:
            self.console.print("[red]Project Context Manager not initialized.[/red]")
            return
            
        if Confirm.ask("Are you sure you want to clear the project context?"):
            try:
                self.project_context_manager.clear_project_context(self.current_project_id)
                self.console.print("[green]✓[/green] Project context cleared")
            except Exception as e:
                self.console.print(f"[red]Error clearing context: {str(e)}[/red]")
        else:
            self.console.print("Operation cancelled")

    def show_context_files(self):
        """Show context files."""
        if not self.project_context_manager:
            self.console.print("[red]Project Context Manager not initialized.[/red]")
            return
            
        try:
            context = self.project_context_manager.get_project_context(self.current_project_id)
            files = context.get('files', {}) if context else {}
            
            if not files:
                self.console.print("No files tracked in project context")
                return
                
            files_table = Table(title="Context Files")
            files_table.add_column("File Path", style="cyan")
            files_table.add_column("Type")
            files_table.add_column("Size")
            files_table.add_column("Last Modified")
            
            for file_path, file_info in files.items():
                if isinstance(file_info, dict):
                    file_type = file_info.get('type', 'unknown')
                    size = file_info.get('size', 0)
                    modified = file_info.get('modified', 'N/A')
                    files_table.add_row(file_path, file_type, str(size), str(modified))
                else:
                    files_table.add_row(file_path, "unknown", "N/A", "N/A")
            
            self.console.print(files_table)
            
        except Exception as e:
            self.console.print(f"[red]Error showing context files: {str(e)}[/red]")
    
    def show_context_dependencies(self):
        """Show context dependencies."""
        if not self.project_context_manager:
            self.console.print("[red]Project Context Manager not initialized.[/red]")
            return
            
        try:
            context = self.project_context_manager.get_project_context(self.current_project_id)
            dependencies = context.get('dependencies', {}) if context else {}
            
            if not dependencies:
                self.console.print("No dependencies tracked in project context")
                return
                
            deps_table = Table(title="Project Dependencies")
            deps_table.add_column("Dependency", style="cyan")
            deps_table.add_column("Version")
            deps_table.add_column("Type")
            deps_table.add_column("Status")
            
            for dep_name, dep_info in dependencies.items():
                if isinstance(dep_info, dict):
                    version = dep_info.get('version', 'N/A')
                    dep_type = dep_info.get('type', 'unknown')
                    status = dep_info.get('status', 'unknown')
                    deps_table.add_row(dep_name, version, dep_type, status)
                else:
                    deps_table.add_row(dep_name, str(dep_info), "unknown", "unknown")
            
            self.console.print(deps_table)
            
        except Exception as e:
            self.console.print(f"[red]Error showing context dependencies: {str(e)}[/red]")
    
    def handle_monitor_command(self, args: List[str]):
        """Handle monitoring commands."""
        if not args:
            self.console.print("Usage: monitor [performance|agents|system]")
            return
            
        subcommand = args[0]
        
        if subcommand == 'performance':
            self.show_performance_metrics()
        elif subcommand == 'agents':
            self.show_agent_metrics()
        elif subcommand == 'system':
            self.show_system_metrics()
        else:
            self.console.print(f"Unknown monitor command: {subcommand}")
    
    def show_performance_metrics(self):
        """Show system performance metrics."""
        if not self.performance_monitor:
            self.console.print("[red]Performance Monitor not initialized.[/red]")
            return
            
        try:
            system_metrics = self.performance_monitor.get_system_metrics()
            
            perf_table = Table(title="Performance Metrics")
            perf_table.add_column("Metric", style="cyan")
            perf_table.add_column("Value")
            perf_table.add_column("Status")
            
            if system_metrics:
                metrics_data = [
                    ("CPU Usage", f"{system_metrics.get('cpu_percent', 0):.1f}%", 
                     "Good" if system_metrics.get('cpu_percent', 0) < 80 else "Warning"),
                    ("Memory Usage", f"{system_metrics.get('memory_percent', 0):.1f}%", 
                     "Good" if system_metrics.get('memory_percent', 0) < 80 else "Warning"),
                    ("Active Operations", str(system_metrics.get('active_operations', 0)), "Good"),
                    ("Total Metrics", str(system_metrics.get('total_metrics', 0)), "Good"),
                    ("Uptime", f"{system_metrics.get('uptime_seconds', 0) / 3600:.1f} hours", "Good")
                ]
                
                for metric_name, value, status in metrics_data:
                    status_color = "green" if status == "Good" else "yellow"
                    perf_table.add_row(metric_name, value, f"[{status_color}]{status}[/{status_color}]")
            else:
                perf_table.add_row("No metrics", "N/A", "[red]Error[/red]")
            
            self.console.print(perf_table)
            
        except Exception as e:
            self.console.print(f"[red]Error showing performance metrics: {str(e)}[/red]")
    
    def show_agent_metrics(self):
        """Show agent performance metrics."""
        if not self.agent_registry:
            self.console.print("[red]Agent Registry not initialized.[/red]")
            return
            
        if not self.current_project_id:
            self.console.print("[red]Please load a project first[/red]")
            return
            
        try:
            agents = self.agent_registry.list_agents(self.current_project_id)
            
            if not agents:
                self.console.print("No agents to monitor")
                return
            
            metrics_table = Table(title="Agent Metrics")
            metrics_table.add_column("Agent Name", style="cyan")
            metrics_table.add_column("Type")
            metrics_table.add_column("Status")
            metrics_table.add_column("Tasks")
            metrics_table.add_column("Success Rate")
            
            for agent in agents:
                # Get basic metrics (these would be enhanced with real performance data)
                tasks_completed = getattr(agent, 'tasks_completed', 0)
                success_rate = getattr(agent, 'success_rate', 1.0)
                
                status_color = "green" if agent.status and hasattr(agent.status, 'value') and agent.status.value == "active" else "yellow"
                
                metrics_table.add_row(
                    agent.name or "Unnamed",
                    agent.agent_type or "Unknown",
                    f"[{status_color}]{agent.status.value if agent.status else 'Unknown'}[/{status_color}]",
                    str(tasks_completed),
                    f"{success_rate:.1%}"
                )
            
            self.console.print(metrics_table)
            
        except Exception as e:
            self.console.print(f"[red]Error showing agent metrics: {str(e)}[/red]")
    
    def show_system_metrics(self):
        """Show system metrics."""
        try:
            system_table = Table(title="System Metrics")
            system_table.add_column("Metric", style="cyan")
            system_table.add_column("Value")
            system_table.add_column("Status")
            
            # Get system metrics from performance monitor
            if self.performance_monitor:
                sys_metrics = self.performance_monitor.get_system_metrics()
                
                metrics = [
                    ("CPU Usage", f"{sys_metrics.get('cpu_percent', 0):.1f}%", 
                     "Good" if sys_metrics.get('cpu_percent', 0) < 80 else "Warning"),
                    ("Memory Usage", f"{sys_metrics.get('memory_percent', 0):.1f}%", 
                     "Good" if sys_metrics.get('memory_percent', 0) < 80 else "Warning"),
                    ("Disk Usage", f"{sys_metrics.get('disk_percent', 0):.1f}%", 
                     "Good" if sys_metrics.get('disk_percent', 0) < 90 else "Warning"),
                    ("Active Agents", str(len(self.agent_registry.list_agents(self.current_project_id)) if self.agent_registry and self.current_project_id else 0), "Good"),
                    ("Active Projects", "1" if self.current_project_id else "0", "Good"),
                    ("Database Status", "Connected" if self.db_manager else "Disconnected", 
                     "Good" if self.db_manager else "Warning"),
                ]
            else:
                metrics = [
                    ("Performance Monitor", "Not initialized", "Error"),
                ]
            
            for metric, value, status in metrics:
                status_color = "green" if status == "Good" else "yellow" if status == "Warning" else "red"
                system_table.add_row(metric, value, f"[{status_color}]{status}[/{status_color}]")
            
            self.console.print(system_table)
            
        except Exception as e:
            self.console.print(f"[red]Error showing system metrics: {str(e)}[/red]")
    
    def handle_config_command(self, args: List[str]):
        """Handle configuration commands."""
        if not args:
            self.console.print("Usage: config [show|set|reset]")
            return
            
        subcommand = args[0]
        
        if subcommand == 'show':
            self.show_config()
        elif subcommand == 'set':
            if len(args) >= 3:
                self.set_config(args[1], args[2])
            else:
                self.console.print("Usage: config set <key> <value>")
        elif subcommand == 'reset':
            self.reset_config()
        else:
            self.console.print(f"Unknown config command: {subcommand}")
    
    def show_config(self):
        """Show current configuration."""
        try:
            config_table = Table(title="System Configuration")
            config_table.add_column("Setting", style="cyan")
            config_table.add_column("Value")
            config_table.add_column("Description")
            
            # Show current configuration
            configs = [
                ("database_path", getattr(self.db_manager, 'db_path', 'N/A') if self.db_manager else 'N/A', "Database file path"),
                ("current_project", self.current_project_id or "None", "Currently loaded project ID"),
                ("agent_count", str(len(self.agent_registry.list_agents(self.current_project_id)) if self.agent_registry and self.current_project_id else 0), "Number of active agents"),
                ("performance_monitoring", "Enabled" if self.performance_monitor else "Disabled", "Performance monitoring status"),
                ("context_management", "Enabled" if self.project_context_manager else "Disabled", "Project context management"),
            ]
            
            for setting, value, desc in configs:
                config_table.add_row(setting, str(value), desc)
            
            self.console.print(config_table)
            
        except Exception as e:
            self.console.print(f"[red]Error showing configuration: {str(e)}[/red]")
    
    def set_config(self, key: str, value: str):
        """Set a configuration value."""
        try:
            # For now, just show what would be set
            self.console.print(f"[green]✓[/green] Configuration '{key}' would be set to '{value}'")
            self.console.print("[yellow]Note: Configuration persistence not yet fully implemented[/yellow]")
            
        except Exception as e:
            self.console.print(f"[red]Error setting configuration: {str(e)}[/red]")
    
    def reset_config(self):
        """Reset configuration to defaults."""
        if Confirm.ask("Are you sure you want to reset all configuration to defaults?"):
            try:
                self.console.print("[green]✓[/green] Configuration would be reset to defaults")
                self.console.print("[yellow]Note: Configuration system not fully implemented[/yellow]")
                
            except Exception as e:
                self.console.print(f"[red]Error resetting configuration: {str(e)}[/red]")
        else:
            self.console.print("Operation cancelled")
    
    def cleanup(self):
        """Clean up resources before exit."""
        try:
            if self.performance_monitor:
                # Clear metrics on exit
                self.performance_monitor.clear_metrics()
                
            self.console.print("[green]✓[/green] Cleanup completed")
                
        except Exception as e:
            self.console.print(f"[red]Error during cleanup: {str(e)}[/red]")


def main():
    """Main entry point for CLI."""
    cli = CLI()
    try:
        cli.run()
    except KeyboardInterrupt:
        cli.console.print("\n[yellow]Interrupted by user[/yellow]")
    except Exception as e:
        cli.console.print(f"[red]Fatal error: {str(e)}[/red]")
        import traceback
        traceback.print_exc()
    finally:
        cli.cleanup()


if __name__ == "__main__":
    main()
