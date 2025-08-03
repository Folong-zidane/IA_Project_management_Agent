"""
Web Interface for the Multi-Agent System.
Provides a Flask-based web interface for system management and monitoring.
"""

import os
import json
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.security import generate_password_hash, check_password_hash


from core.project_manager import ProjectManager
from core.context_manager import ContextManager
from persistence.database import DatabaseManager
from agents.registry import AgentRegistry
from agents.factory import AgentFactory
from monitoring.performance_monitor import PerformanceMonitor
# Imports à ajouter
from context.project_context import ProjectContextManager
from context.snapshot_manager import SnapshotManager


class WebInterface:
    """Web-based interface for the Multi-Agent System."""
    
    def __init__(self, host='localhost', port=5000, debug=False):
        self.root_path = Path(__file__).parent.parent.resolve()
        self.app = Flask(__name__, 
                        
                        template_folder=self.root_path/'templates',
                        static_folder=self.root_path/'static')
        self.app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
        
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        self.host = host
        self.port = port
        self.debug = debug
        
        # System components
        self.db_manager = None
        self.project_manager = None
        self.context_manager = None
        self.agent_registry = None
        self.agent_factory = None
        self.performance_monitor = None
        self.root_path = Path(__file__).parent.parent.resolve()
        template_folder = self.root_path / 'templates'
        static_folder = self.root_path / 'static'
        
        self.setup_routes()
        self.setup_socketio_events()
    
    def initialize_system(self):
        """Initialize all system components."""
        try:
            print("Initializing system components...")
            # 1. Composants de base
            self.db_manager = DatabaseManager()
            self.performance_monitor = PerformanceMonitor()
            
            # 2. Composants qui dépendent des composants de base
            self.agent_registry = AgentRegistry(db_manager=self.db_manager)
            self.agent_factory = AgentFactory(config={}) # Fournir un dictionnaire de config
            self.project_context_manager = ProjectContextManager()
            self.snapshot_manager = SnapshotManager(db_manager=self.db_manager)
            
            # Le ContextManager aussi a besoin du db_manager
            self.context_manager = ContextManager(db_manager=self.db_manager)

            # 3. Manager principal qui orchestre les autres
            self.project_manager = ProjectManager(
                db_manager=self.db_manager,
                agent_factory=self.agent_factory,
                agent_registry=self.agent_registry,
                project_context=self.project_context_manager,
                snapshot_manager=self.snapshot_manager,
                performance_monitor=self.performance_monitor
            )
            
            print("System components initialized successfully.")
            return True
        except Exception as e:
            print(f"Failed to initialize system: {e}")
            import traceback
            traceback.print_exc()
            return False
        
    
    def setup_routes(self):
        """Setup Flask routes."""
        
        @self.app.route('/')
        def index():
            """Main dashboard."""
            if not self.is_system_initialized():
                return render_template('setup.html')
            
            # Get system overview data
            overview_data = self.get_system_overview()
            return render_template('dashboard.html', **overview_data)
        
        @self.app.route('/projects')
        def projects():
            """Projects management page."""
            projects_data = self.get_projects_data()
            return render_template('projects.html', **projects_data)
        
        @self.app.route('/agents')
        def agents():
            """Agents management page."""
            agents_data = self.get_agents_data()
            return render_template('agents.html', **agents_data)
        
        @self.app.route('/tasks')
        def tasks():
            """Tasks management page."""
            tasks_data = self.get_tasks_data()
            return render_template('tasks.html', **tasks_data)
        
        @self.app.route('/monitoring')
        def monitoring():
            """System monitoring page."""
            monitoring_data = self.get_monitoring_data()
            return render_template('monitoring.html', **monitoring_data)
        
        @self.app.route('/settings')
        def settings():
            """System settings page."""
            settings_data = self.get_settings_data()
            return render_template('settings.html', **settings_data)
        
        # API Routes
        @self.app.route('/api/projects', methods=['GET', 'POST'])
        def api_projects():
            """Projects API endpoint."""
            if request.method == 'GET':
                return jsonify(self.get_projects_list())
            elif request.method == 'POST':
                return jsonify(self.create_project(request.json))
        
        @self.app.route('/api/projects/<project_id>', methods=['GET', 'PUT', 'DELETE'])
        def api_project(project_id):
            """Individual project API endpoint."""
            if request.method == 'GET':
                return jsonify(self.get_project_details(project_id))
            elif request.method == 'PUT':
                return jsonify(self.update_project(project_id, request.json))
            elif request.method == 'DELETE':
                return jsonify(self.delete_project(project_id))
        
        @self.app.route('/api/agents', methods=['GET', 'POST'])
        def api_agents():
            """Agents API endpoint."""
            if request.method == 'GET':
                return jsonify(self.get_agents_list())
            elif request.method == 'POST':
                return jsonify(self.create_agent(request.json))
        
        @self.app.route('/api/agents/<agent_id>', methods=['GET', 'PUT', 'DELETE'])
        def api_agent(agent_id):
            """Individual agent API endpoint."""
            if request.method == 'GET':
                return jsonify(self.get_agent_details(agent_id))
            elif request.method == 'PUT':
                return jsonify(self.update_agent(agent_id, request.json))
            elif request.method == 'DELETE':
                return jsonify(self.remove_agent(agent_id))
        
        @self.app.route('/api/tasks', methods=['GET', 'POST'])
        def api_tasks():
            """Tasks API endpoint."""
            if request.method == 'GET':
                return jsonify(self.get_tasks_list())
            elif request.method == 'POST':
                return jsonify(self.create_task(request.json))
        
        @self.app.route('/api/tasks/<task_id>/run', methods=['POST'])
        def api_run_task(task_id):
            """Run task API endpoint."""
            return jsonify(self.run_task(task_id))
        
        @self.app.route('/api/monitoring/metrics')
        def api_monitoring_metrics():
            """Get monitoring metrics."""
            return jsonify(self.get_performance_metrics())
        
        @self.app.route('/api/context/<project_id>')
        def api_project_context(project_id):
            """Get project context."""
            return jsonify(self.get_project_context(project_id))
    
    def setup_socketio_events(self):
        """Setup SocketIO event handlers."""
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection."""
            emit('status', {'message': 'Connected to Multi-Agent System'})
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection."""
            print('Client disconnected')
        
        @self.socketio.on('join_project')
        def handle_join_project(data):
            """Join project room for real-time updates."""
            project_id = data.get('project_id')
            if project_id:
                join_room(f'project_{project_id}')
                emit('joined_project', {'project_id': project_id})
        
        @self.socketio.on('leave_project')
        def handle_leave_project(data):
            """Leave project room."""
            project_id = data.get('project_id')
            if project_id:
                leave_room(f'project_{project_id}')
                emit('left_project', {'project_id': project_id})
        
        @self.socketio.on('request_metrics')
        def handle_request_metrics():
            """Send real-time metrics to client."""
            metrics = self.get_performance_metrics()
            emit('metrics_update', metrics)
    
    def is_system_initialized(self):
        """Check if system is initialized."""
        return all([
            self.db_manager,
            self.project_manager,
            self.context_manager,
            self.agent_registry,
            self.agent_factory,
            self.performance_monitor
        ])
    
    def get_system_overview(self):
        """Get system overview data for dashboard."""
        try:
            projects = []
            agents = []
            
            if self.project_manager:
                try:
                    projects = self.project_manager.list_projects() or []
                except Exception as e:
                    print(f"Error getting projects: {e}")
                    projects = []
            
            if self.agent_registry:
                try:
                    agents = self.agent_registry.list_agents() or []
                except Exception as e:
                    print(f"Error getting agents: {e}")
                    agents = []
            
            # Calculate statistics
            active_projects = len([p for p in projects if hasattr(p, 'status') and 
                                 (p.status == 'active' or (hasattr(p.status, 'value') and p.status.value == 'active'))])
            active_agents = len([a for a in agents if hasattr(a, 'status') and 
                               (a.status == 'active' or (hasattr(a.status, 'value') and a.status.value == 'active'))])
            
            # Recent activity (mock data for now)
            recent_activity = [
                {
                    'timestamp': datetime.now().strftime('%H:%M:%S'),
                    'type': 'project',
                    'message': 'Project "WebApp" updated'
                },
                {
                    'timestamp': datetime.now().strftime('%H:%M:%S'),
                    'type': 'agent',
                    'message': 'Agent "dev-001" completed task'
                }
            ]
            
            return {
                'total_projects': len(projects),
                'active_projects': active_projects,
                'total_agents': len(agents),
                'active_agents': active_agents,
                'recent_activity': recent_activity,
                'system_status': 'healthy'
            }
        except Exception as e:
            return {
                'error': str(e),
                'system_status': 'error',
                'total_projects': 0,
                'active_projects': 0,
                'total_agents': 0,
                'active_agents': 0,
                'recent_activity': []
            }
    
    def get_projects_data(self):
        """Get projects data for projects page."""
        try:
            if not self.project_manager:
                return {
                    'error': 'Project manager not initialized',
                    'projects': [],
                    'total_count': 0
                }
            
            projects = self.project_manager.list_projects() or []
            
            projects_data = []
            for project in projects:
                # Get project context
                context = None
                if self.context_manager:
                    try:
                        context = self.context_manager.get_project_context(project.id)
                    except Exception as e:
                        print(f"Error getting context for project {project.id}: {e}")
                
                project_data = {
                    'id': project.id,
                    'name': project.name,
                    'description': getattr(project, 'description', ''),
                    'type': getattr(project, 'project_type', 'Unknown'),
                    'status': project.status.value if hasattr(project.status, 'value') else str(project.status),
                    'created_at': project.created_at.strftime('%Y-%m-%d %H:%M') if hasattr(project, 'created_at') and project.created_at else 'Unknown',
                    'updated_at': project.updated_at.strftime('%Y-%m-%d %H:%M') if hasattr(project, 'updated_at') and project.updated_at else 'Unknown',
                    'files_count': len(getattr(context, 'files', [])) if context else 0,
                    'dependencies_count': len(getattr(context, 'dependencies', [])) if context else 0
                }
                projects_data.append(project_data)
            
            return {
                'projects': projects_data,
                'total_count': len(projects_data)
            }
        except Exception as e:
            return {
                'error': str(e),
                'projects': [],
                'total_count': 0
            }
    
    def get_agents_data(self):
        """Get agents data for agents page."""
        try:
            if not self.agent_registry:
                return {
                    'error': 'Agent registry not initialized',
                    'agents': [],
                    'total_count': 0,
                    'active_count': 0
                }
            
            agents = self.agent_registry.list_agents() or []
            
            agents_data = []
            for agent in agents:
                agent_data = {
                    'id': agent.agent_id,
                    'type': agent.agent_type,
                    'status': agent.status.value if hasattr(agent.status, 'value') else str(agent.status),
                    'specialization': getattr(agent, 'specialization', 'General') or 'General',
                    'tasks_completed': getattr(agent, 'tasks_completed', 0),
                    'success_rate': f"{getattr(agent, 'success_rate', 0):.1%}",
                    'created_at': agent.created_at.strftime('%Y-%m-%d %H:%M') if hasattr(agent, 'created_at') and agent.created_at else 'Unknown',
                    'capabilities': getattr(agent, 'capabilities', [])
                }
                agents_data.append(agent_data)
            
            active_count = len([a for a in agents if hasattr(a, 'status') and 
                              (a.status == 'active' or (hasattr(a.status, 'value') and a.status.value == 'active'))])
            
            return {
                'agents': agents_data,
                'total_count': len(agents_data),
                'active_count': active_count
            }
        except Exception as e:
            return {
                'error': str(e),
                'agents': [],
                'total_count': 0,
                'active_count': 0
            }
    
    def get_tasks_data(self):
        """Get tasks data for tasks page."""
        # Mock data for now - would integrate with actual task system
        return {
            'tasks': [],
            'total_count': 0,
            'pending_count': 0,
            'running_count': 0,
            'completed_count': 0
        }
    
    def get_monitoring_data(self):
        """Get monitoring data for monitoring page."""
        try:
            metrics = {}
            if self.performance_monitor:
                try:
                    metrics = self.performance_monitor.get_current_metrics() or {}
                except Exception as e:
                    print(f"Error getting metrics: {e}")
                    metrics = {}
            
            return {
                'metrics': metrics,
                'system_health': 'good',
                'alerts': [],
                'performance_history': []  # Would contain historical data
            }
        except Exception as e:
            return {
                'error': str(e),
                'metrics': {},
                'system_health': 'unknown',
                'alerts': [],
                'performance_history': []
            }
    
    def get_settings_data(self):
        """Get settings data for settings page."""
        return {
            'system_settings': {
                'max_agents': 10,
                'context_cache_ttl': 1800,
                'performance_monitoring': True,
                'log_level': 'INFO'
            },
            'agent_settings': {
                'default_timeout': 300,
                'max_retries': 3,
                'enable_learning': True
            },
            'project_settings': {
                'auto_context_update': True,
                'snapshot_frequency': 'daily',
                'backup_enabled': True
            }
        }
    
    # API Methods
    def get_projects_list(self):
        """Get list of projects for API."""
        try:
            if not self.project_manager:
                return {'success': False, 'error': 'Project manager not initialized'}
            
            projects = self.project_manager.list_projects() or []
            return {
                'success': True,
                'data': [
                    {
                        'id': p.id,
                        'name': p.name,
                        'description': getattr(p, 'description', ''),
                        'type': getattr(p, 'project_type', 'Unknown'),
                        'status': p.status.value if hasattr(p.status, 'value') else str(p.status),
                        'created_at': p.created_at.isoformat() if hasattr(p, 'created_at') and p.created_at else None,
                        'updated_at': p.updated_at.isoformat() if hasattr(p, 'updated_at') and p.updated_at else None
                    }
                    for p in projects
                ]
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def create_project(self, data):
        """Create new project via API."""
        try:
            if not self.project_manager:
                return {'success': False, 'error': 'Project manager not initialized'}
            
            project = self.project_manager.create_project(
                name=data.get('name'),
                description=data.get('description', ''),
                project_type=data.get('type', 'web')
            )
            
            if not project:
                return {'success': False, 'error': 'Failed to create project'}
            
            # Initialize project context
            if self.context_manager:
                try:
                    self.context_manager.initialize_project_context(project.id, project.name)
                except Exception as e:
                    print(f"Warning: Could not initialize project context: {e}")
            
            return {
                'success': True,
                'data': {
                    'id': project.id,
                    'name': project.name,
                    'message': 'Project created successfully'
                }
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_project_details(self, project_id):
        """Get project details by ID."""
        try:
            if not self.project_manager:
                return {'success': False, 'error': 'Project manager not initialized'}
            
            project = self.project_manager.get_project(project_id)
            if not project:
                return {'success': False, 'error': 'Project not found'}
            
            context = None
            if self.context_manager:
                try:
                    context = self.context_manager.get_project_context(project_id)
                except Exception as e:
                    print(f"Error getting context: {e}")
            
            return {
                'success': True,
                'data': {
                    'id': project.id,
                    'name': project.name,
                    'description': getattr(project, 'description', ''),
                    'type': getattr(project, 'project_type', 'Unknown'),
                    'status': project.status.value if hasattr(project.status, 'value') else str(project.status),
                    'created_at': project.created_at.isoformat() if hasattr(project, 'created_at') and project.created_at else None,
                    'updated_at': project.updated_at.isoformat() if hasattr(project, 'updated_at') and project.updated_at else None,
                    'files_count': len(getattr(context, 'files', [])) if context else 0,
                    'dependencies_count': len(getattr(context, 'dependencies', [])) if context else 0
                }
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def update_project(self, project_id, data):
        """Update project via API."""
        try:
            if not self.project_manager:
                return {'success': False, 'error': 'Project manager not initialized'}
            
            project = self.project_manager.update_project(
                project_id=project_id,
                name=data.get('name'),
                description=data.get('description'),
                status=data.get('status')
            )
            
            if not project:
                return {'success': False, 'error': 'Project not found or update failed'}
            
            return {
                'success': True,
                'data': {
                    'id': project.id,
                    'name': project.name,
                    'message': 'Project updated successfully'
                }
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def delete_project(self, project_id):
        """Delete project via API."""
        try:
            if not self.project_manager:
                return {'success': False, 'error': 'Project manager not initialized'}
            
            result = self.project_manager.delete_project(project_id)
            if result:
                # Clean up project context
                if self.context_manager:
                    try:
                        self.context_manager.cleanup_project_context(project_id)
                    except Exception as e:
                        print(f"Warning: Could not clean up context: {e}")
                
                return {'success': True, 'message': 'Project deleted successfully'}
            else:
                return {'success': False, 'error': 'Project not found or deletion failed'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_agents_list(self):
        """Get list of agents for API."""
        try:
            if not self.agent_registry:
                return {'success': False, 'error': 'Agent registry not initialized'}
            
            agents = self.agent_registry.list_agents() or []
            return {
                'success': True,
                'data': [
                    {
                        'id': a.agent_id,
                        'type': a.agent_type,
                        'status': a.status.value if hasattr(a.status, 'value') else str(a.status),
                        'specialization': getattr(a, 'specialization', None),
                        'tasks_completed': getattr(a, 'tasks_completed', 0),
                        'success_rate': getattr(a, 'success_rate', 0),
                        'created_at': a.created_at.isoformat() if hasattr(a, 'created_at') and a.created_at else None
                    }
                    for a in agents
                ]
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def create_agent(self, data):
        """Create new agent via API."""
        try:
            if not self.agent_factory or not self.agent_registry:
                return {'success': False, 'error': 'Agent factory or registry not initialized'}
            
            agent = self.agent_factory.create_agent(
                agent_type=data.get('type'),
                specialization=data.get('specialization')
            )
            
            if not agent:
                return {'success': False, 'error': 'Failed to create agent'}
            
            self.agent_registry.register_agent(agent)
            
            return {
                'success': True,
                'data': {
                    'id': agent.agent_id,
                    'type': agent.agent_type,
                    'message': 'Agent created successfully'
                }
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_agent_details(self, agent_id):
        """Get agent details by ID."""
        try:
            if not self.agent_registry:
                return {'success': False, 'error': 'Agent registry not initialized'}
            
            agent = self.agent_registry.get_agent(agent_id)
            if not agent:
                return {'success': False, 'error': 'Agent not found'}
            
            return {
                'success': True,
                'data': {
                    'id': agent.agent_id,
                    'type': agent.agent_type,
                    'status': agent.status.value if hasattr(agent.status, 'value') else str(agent.status),
                    'specialization': getattr(agent, 'specialization', None),
                    'tasks_completed': getattr(agent, 'tasks_completed', 0),
                    'success_rate': getattr(agent, 'success_rate', 0),
                    'created_at': agent.created_at.isoformat() if hasattr(agent, 'created_at') and agent.created_at else None,
                    'capabilities': getattr(agent, 'capabilities', [])
                }
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def update_agent(self, agent_id, data):
        """Update agent via API."""
        try:
            if not self.agent_registry:
                return {'success': False, 'error': 'Agent registry not initialized'}
            
            # Check if update_agent method exists, otherwise use alternative approach
            if hasattr(self.agent_registry, 'update_agent'):
                agent = self.agent_registry.update_agent(
                    agent_id=agent_id,
                    status=data.get('status'),
                    specialization=data.get('specialization')
                )
            else:
                # Alternative: get agent and update manually
                agent = self.agent_registry.get_agent(agent_id)
                if agent:
                    if 'status' in data:
                        agent.status = data['status']
                    if 'specialization' in data:
                        if hasattr(agent, 'specialization'):
                            agent.specialization = data['specialization']
                else:
                    return {'success': False, 'error': 'Agent not found'}
            
            if not agent:
                return {'success': False, 'error': 'Agent not found or update failed'}
            
            return {
                'success': True,
                'data': {
                    'id': agent.agent_id,
                    'type': agent.agent_type,
                    'message': 'Agent updated successfully'
                }
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def remove_agent(self, agent_id):
        """Remove agent via API."""
        try:
            if not self.agent_registry:
                return {'success': False, 'error': 'Agent registry not initialized'}
            
            # Try different method names that might exist
            result = False
            if hasattr(self.agent_registry, 'remove_agent'):
                result = self.agent_registry.remove_agent(agent_id)
            elif hasattr(self.agent_registry, 'unregister_agent'):
                result = self.agent_registry.unregister_agent(agent_id)
            elif hasattr(self.agent_registry, 'delete_agent'):
                result = self.agent_registry.delete_agent(agent_id)
            else:
                return {'success': False, 'error': 'Remove agent method not available'}
            
            if result:
                return {'success': True, 'message': 'Agent removed successfully'}
            else:
                return {'success': False, 'error': 'Agent not found or removal failed'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_tasks_list(self):
        """Get list of tasks for API."""
        # Mock implementation - would integrate with actual task system
        return {
            'success': True,
            'data': []
        }
    
    def create_task(self, data):
        """Create new task via API."""
        # Mock implementation - would integrate with actual task system
        return {
            'success': True,
            'data': {
                'id': 'task_001',
                'message': 'Task created successfully'
            }
        }
    
    def run_task(self, task_id):
        """Run task via API."""
        # Mock implementation - would integrate with actual task system
        return {
            'success': True,
            'data': {
                'task_id': task_id,
                'status': 'running',
                'message': 'Task started successfully'
            }
        }
    
    def get_project_context(self, project_id):
        """Get project context via API."""
        try:
            if not self.context_manager:
                return {'success': False, 'error': 'Context manager not initialized'}
            
            context = self.context_manager.get_project_context(project_id)
            if not context:
                return {'success': False, 'error': 'Project context not found'}
            
            return {
                'success': True,
                'data': {
                    'project_id': project_id,
                    'files_count': len(getattr(context, 'files', [])),
                    'dependencies_count': len(getattr(context, 'dependencies', [])),
                    'last_updated': getattr(context, 'last_updated', datetime.now()).isoformat() if hasattr(context, 'last_updated') else None
                }
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def get_performance_metrics(self):
        """Get current performance metrics."""
        try:
            if not self.performance_monitor:
                return {'success': False, 'error': 'Performance monitor not initialized'}
            
            metrics = self.performance_monitor.get_current_metrics() or {}
            return {
                'success': True,
                'data': metrics,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def broadcast_update(self, event_type, data, room=None):
        """Broadcast real-time updates to connected clients."""
        if room:
            self.socketio.emit(event_type, data, room=room)
        else:
            self.socketio.emit(event_type, data)
    
    def run(self):
        """Start the web interface."""
        if not self.initialize_system():
            print("Failed to initialize system. Exiting.")
            return
        
        print(f"Starting Multi-Agent System Web Interface...")
        print(f"Access the interface at: http://{self.host}:{self.port}")
        
        self.socketio.run(
            self.app,
            host=self.host,
            port=self.port,
            debug=self.debug
        )


def main():
    """Main entry point for web interface."""
    web_interface = WebInterface(debug=True)
    web_interface.run()


if __name__ == "__main__":
    main()
