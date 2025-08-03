"""
Database Manager for the Multi-Agent System.
Handles database connections, transactions, and basic operations.
"""

from dataclasses import asdict
import hashlib
import sqlite3
import json
import logging
from typing import Dict, List, Optional, Any, Union
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timedelta
from core.models import AgentConfiguration, AgentType 
from core.models import Project, Agent, Task, Context, Memory, Snapshot, PerformanceMetric,CodeSnapshot
#from core.memory_system import MemoryEntry
from core.models import Project, ProjectStatus 
class DatabaseManager:
    """Manages database operations for the multi-agent system."""
    
    def __init__(self, db_path: str = "data/multiagent.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(__name__)
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize the database with required tables."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Projects table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    project_type TEXT,
                    status TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    tech_stack TEXT,
                    requirements TEXT,
                    user_inputs TEXT,
                    current_phase TEXT,
                    completion_percentage REAL,
                    agents_involved TEXT,
                    file_structure TEXT,
                    dependencies TEXT,
                    metadata TEXT,
                    settings TEXT
                )
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_configurations (
                name TEXT PRIMARY KEY,
                agent_type TEXT NOT NULL,
                specialization TEXT,
                system_message TEXT,
                llm_config TEXT,
                max_consecutive_auto_reply INTEGER,
                human_input_mode TEXT,
                code_execution_config TEXT,
                capabilities TEXT,
                dependencies TEXT
            )
        """)
            
            # Agents table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agents (
                    agent_id TEXT PRIMARY KEY,
                    agent_type TEXT NOT NULL,
                    name TEXT,
                    description TEXT,
                    specialization TEXT,
                    status TEXT,
                    capabilities TEXT,
                    configuration TEXT,
                    created_at TEXT,
                    last_active TEXT,
                    tasks_completed INTEGER DEFAULT 0,
                    success_rate REAL DEFAULT 0.0,
                    project_id TEXT,
                    FOREIGN KEY (project_id) REFERENCES projects (id)
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agent_registrations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id TEXT NOT NULL,
                    name TEXT,
                    agent_type TEXT,
                    project_id TEXT,
                    registered_at TEXT,
                    config TEXT
                )
            """)

            # Table pour les métriques finales des agents
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agent_final_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id TEXT UNIQUE NOT NULL,
                    metrics TEXT,
                    unregistered_at TEXT
                )
            """)
            
            # Tasks table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT,
                    task_type TEXT,
                    status TEXT,
                    priority TEXT,
                    project_id TEXT NOT NULL,
                    agent_id TEXT,
                    created_at TEXT,
                    started_at TEXT,
                    completed_at TEXT,
                    estimated_duration INTEGER,
                    actual_duration INTEGER,
                    dependencies TEXT,
                    requirements TEXT,
                    results TEXT,
                    error_message TEXT,
                    FOREIGN KEY (project_id) REFERENCES projects (id),
                    FOREIGN KEY (agent_id) REFERENCES agents (agent_id)
                )
            """)
            
            # Context table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS contexts (
                    context_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    context_type TEXT,
                    data TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    version INTEGER DEFAULT 1,
                    FOREIGN KEY (project_id) REFERENCES projects (id)
                )
            """)
            
            # Memory table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS memory (
                    memory_id TEXT PRIMARY KEY,
                    agent_id TEXT NOT NULL,
                    memory_type TEXT,
                    content TEXT,
                    importance REAL DEFAULT 0.5,
                    created_at TEXT,
                    accessed_at TEXT,
                    access_count INTEGER DEFAULT 0,
                    tags TEXT,
                    FOREIGN KEY (agent_id) REFERENCES agents (agent_id)
                )
            """)
            
            # Snapshots table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS snapshots (
                    snapshot_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    name TEXT,
                    description TEXT,
                    data TEXT,
                    created_at TEXT,
                    created_by TEXT,
                    size_bytes INTEGER DEFAULT 0,
                    FOREIGN KEY (project_id) REFERENCES projects (id)
                )
            """)
            
            # Performance metrics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    metric_id TEXT PRIMARY KEY,
                    metric_name TEXT NOT NULL,
                    value TEXT,
                    unit TEXT,
                    timestamp TEXT,
                    source TEXT,
                    metadata TEXT
                )
            """)
            
            # Create indexes for better performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_projects_status ON projects (status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_agents_status ON agents (status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_agents_project ON agents (project_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks (status)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_project ON tasks (project_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_tasks_agent ON tasks (agent_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_context_project ON context (project_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_memory_agent ON memory (agent_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_snapshots_project ON snapshots (project_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON performance_metrics (timestamp)")
            
            conn.commit()
            self.logger.info("Database initialized successfully")
    
    @contextmanager
    def get_connection(self):
        """Get database connection with automatic cleanup."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    

    def save_agent_configuration(self, config: AgentConfiguration) -> bool:
        """Saves an agent configuration to the database."""
        try:
            query = """
                INSERT OR REPLACE INTO agent_configurations
                (name, agent_type, specialization, system_message, llm_config,
                    max_consecutive_auto_reply, human_input_mode, code_execution_config,
                    capabilities, dependencies)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                config.name,
                config.agent_type.value,
                config.specialization,
                config.system_message,
                json.dumps(config.llm_config),
                config.max_consecutive_auto_reply,
                config.human_input_mode,
                json.dumps(config.code_execution_config),
                json.dumps(config.capabilities),
                json.dumps(config.dependencies)
            )
            self.execute_update(query, params)
            self.logger.info(f"Saved configuration for agent {config.name}")
            return True
        except Exception as e:
            self.logger.error(f"Error saving agent configuration: {e}")
            return False
    def save_agent_registration(self, registration_data: Dict[str, Any]) -> bool:
        """Saves an agent registration event to the database."""
        try:
            query = """
                INSERT INTO agent_registrations 
                (agent_id, name, agent_type, project_id, registered_at, config)
                VALUES (?, ?, ?, ?, ?, ?)
            """
            params = (
                registration_data.get("agent_id"),
                registration_data.get("name"),
                registration_data.get("agent_type"),
                registration_data.get("project_id"),
                registration_data.get("registered_at"),
                json.dumps(registration_data.get("config", {}))
            )
            self.execute_update(query, params)
            self.logger.info(f"Saved registration for agent {registration_data.get('agent_id')}")
            return True
        except Exception as e:
            self.logger.error(f"Error saving agent registration: {e}")
            return False

    def save_agent_metrics(self, agent_id: str, metrics: Dict[str, Any]) -> bool:
        """Saves final agent metrics upon unregistration."""
        try:
            query = """
                INSERT OR REPLACE INTO agent_final_metrics
                (agent_id, metrics, unregistered_at) VALUES (?, ?, ?)
            """
            params = (
                agent_id,
                json.dumps(metrics, default=str), # default=str pour gérer les datetime
                metrics.get("unregistered_at")
            )
            self.execute_update(query, params)
            self.logger.info(f"Saved final metrics for agent {agent_id}")
            return True
        except Exception as e:
            self.logger.error(f"Error saving agent metrics: {e}")
            return False
        
    def load_agent_configuration(self, agent_name: str) -> Optional[AgentConfiguration]:
        """Loads an agent configuration from the database."""
        try:
            query = "SELECT * FROM agent_configurations WHERE name = ?"
            rows = self.execute_query(query, (agent_name,))
            if not rows:
                return None

            row = rows[0]
            return AgentConfiguration(
                name=row['name'],
                agent_type=AgentType(row['agent_type']),
                specialization=row['specialization'],
                system_message=row['system_message'],
                llm_config=json.loads(row['llm_config'] or '{}'),
                max_consecutive_auto_reply=row['max_consecutive_auto_reply'],
                human_input_mode=row['human_input_mode'],
                code_execution_config=json.loads(row['code_execution_config'] or '{}'),
                capabilities=json.loads(row['capabilities'] or '[]'),
                dependencies=json.loads(row['dependencies'] or '[]')
            )
        except Exception as e:
            self.logger.error(f"Error loading agent configuration for {agent_name}: {e}")
            return None


    def execute_query(self, query: str, params: tuple = ()) -> List[sqlite3.Row]:
        """Execute a SELECT query and return results."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()
    
    def execute_update(self, query: str, params: tuple = ()) -> int:
        """Execute an INSERT/UPDATE/DELETE query and return affected rows."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            conn.commit()
            return cursor.rowcount
    
    def execute_many(self, query: str, params_list: List[tuple]) -> int:
        """Execute multiple queries with different parameters."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.executemany(query, params_list)
            conn.commit()
            return cursor.rowcount
    
    # Project operations
    def save_project(self, project: Project) -> bool:
        """Save or update a unified project object."""
        try:
            query = """
                INSERT OR REPLACE INTO projects 
                (id, name, description, project_type, status, created_at, updated_at,
                 tech_stack, requirements, user_inputs, current_phase, completion_percentage,
                 agents_involved, file_structure, dependencies, metadata, settings)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                project.id,
                project.name,
                project.description,
                project.project_type,
                project.status.value,  # Utilise .value pour l'énumération
                project.created_at.isoformat(),
                project.updated_at.isoformat(),
                json.dumps(project.tech_stack),
                json.dumps(project.requirements),
                json.dumps(project.user_inputs),
                project.current_phase,
                project.completion_percentage,
                json.dumps(project.agents_involved),
                json.dumps(project.file_structure),
                json.dumps(project.dependencies),
                json.dumps(project.metadata),
                json.dumps(project.settings)
            )
            
            self.execute_update(query, params)
            return True
        except Exception as e:
            self.logger.error(f"Error saving project: {e}")
            return False
    
   
  
    def get_project(self, project_id: str) -> Optional[Project]:
        """Get a project by ID."""
        try:
            query = "SELECT * FROM projects WHERE id = ?"
            rows = self.execute_query(query, (project_id,))
            
            if rows:
                row = dict(rows[0])
                
                # CORRECTION: Gérer les dates potentiellement nulles
                created_at_str = row.get('created_at')
                updated_at_str = row.get('updated_at')

                return Project(
                    id=row.get('id', ''),
                    name=row.get('name', 'Unnamed Project'),
                    description=row.get('description', ''),
                    project_type=row.get('project_type', 'general'),
                    status=ProjectStatus(row.get('status', 'created')),
                    created_at=datetime.fromisoformat(created_at_str) if created_at_str else datetime.now(),
                    updated_at=datetime.fromisoformat(updated_at_str) if updated_at_str else datetime.now(),
                    tech_stack=json.loads(row.get('tech_stack') or '[]'),
                    requirements=json.loads(row.get('requirements') or '{}'),
                    user_inputs=json.loads(row.get('user_inputs') or '{}'),
                    current_phase=row.get('current_phase', 'initialization'),
                    completion_percentage=row.get('completion_percentage', 0.0),
                    agents_involved=json.loads(row.get('agents_involved') or '[]'),
                    file_structure=json.loads(row.get('file_structure') or '{}'),
                    dependencies=json.loads(row.get('dependencies') or '[]'),
                    metadata=json.loads(row.get('metadata') or '{}'),
                    settings=json.loads(row.get('settings') or '{}')
                )
            return None
        except Exception as e:
            self.logger.error(f"Error getting project: {e}")
            return None
        
   
    def list_projects(self) -> List[Project]:
        """List all projects."""
        try:
            query = "SELECT * FROM projects ORDER BY updated_at DESC"
            rows = self.execute_query(query)
            
            projects = []
            for row_proxy in rows:
                row = dict(row_proxy)
                
                # CORRECTION: Gérer les dates potentiellement nulles
                created_at_str = row.get('created_at')
                updated_at_str = row.get('updated_at')
                
                project = Project(
                    id=row.get('id', ''),
                    name=row.get('name', 'Unnamed Project'),
                    description=row.get('description', ''),
                    project_type=row.get('project_type', 'general'),
                    status=ProjectStatus(row.get('status', 'created')),
                    created_at=datetime.fromisoformat(created_at_str) if created_at_str else datetime.now(),
                    updated_at=datetime.fromisoformat(updated_at_str) if updated_at_str else datetime.now(),
                    tech_stack=json.loads(row.get('tech_stack') or '[]'),
                    requirements=json.loads(row.get('requirements') or '{}'),
                    user_inputs=json.loads(row.get('user_inputs') or '{}'),
                    current_phase=row.get('current_phase', 'initialization'),
                    completion_percentage=row.get('completion_percentage', 0.0),
                    agents_involved=json.loads(row.get('agents_involved') or '[]'),
                    file_structure=json.loads(row.get('file_structure') or '{}'),
                    dependencies=json.loads(row.get('dependencies') or '[]'),
                    metadata=json.loads(row.get('metadata') or '{}'),
                    settings=json.loads(row.get('settings') or '{}')
                )
                projects.append(project)
            
            return projects
        except Exception as e:
            self.logger.error(f"Error listing projects: {e}")
            return []


    def compute_content_hash(self, content: str) -> str:
        """Calcule le hash SHA-256 du contenu d'un fichier."""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    def save_code_snapshot(self, project_id: str, snapshot: CodeSnapshot) -> bool:
        """
        Sauvegarde un snapshot de code dans la table 'context'.
        Utilise le chemin du fichier pour créer un ID de contexte unique.
        """
        try:
            # Créer un ID de contexte unique pour ce snapshot de fichier
            context_id = f"code_snapshot_{project_id}_{snapshot.file_path}"
            
            # Convertir le dataclass en dictionnaire pour le stockage JSON
            # et s'assurer que les enums/datetimes sont sérialisables
            snapshot_data = asdict(snapshot)
            snapshot_data['timestamp'] = snapshot.timestamp.isoformat()
            snapshot_data['component_type'] = snapshot.component_type.value

            query = """
                INSERT OR REPLACE INTO contexts
                (context_id, project_id, context_type, data, created_at, updated_at, version)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                context_id,
                project_id,
                'code_snapshot', # Type de contexte spécifique
                json.dumps(snapshot_data),
                snapshot.timestamp.isoformat(),
                datetime.now().isoformat(),
                snapshot.version
            )
            
            self.execute_update(query, params)
            self.logger.info(f"Snapshot de code sauvegardé pour {snapshot.file_path} dans le projet {project_id}")
            return True
        except Exception as e:
            self.logger.error(f"Erreur lors de la sauvegarde du snapshot de code pour {snapshot.file_path}: {e}")
            return False

    def delete_project(self, project_id: str) -> bool:
        """Delete a project and all related data."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Delete in order to respect foreign key constraints
                cursor.execute("DELETE FROM performance_metrics WHERE source = ?", (project_id,))
                cursor.execute("DELETE FROM snapshots WHERE project_id = ?", (project_id,))
                cursor.execute("DELETE FROM memory WHERE agent_id IN (SELECT agent_id FROM agents WHERE project_id = ?)", (project_id,))
                cursor.execute("DELETE FROM context WHERE project_id = ?", (project_id,))
                cursor.execute("DELETE FROM tasks WHERE project_id = ?", (project_id,))
                cursor.execute("DELETE FROM agents WHERE project_id = ?", (project_id,))
                cursor.execute("DELETE FROM projects WHERE id = ?", (project_id,))
                
                conn.commit()
                return True
        except Exception as e:
            self.logger.error(f"Error deleting project: {e}")
            return False
    
    # Agent operations
    def save_agent(self, agent: Agent) -> bool:
        """Save or update an agent."""
        try:
            query = """
                INSERT OR REPLACE INTO agents 
                (agent_id, agent_type, name, description, specialization, status, capabilities, 
                 configuration, created_at, last_active, tasks_completed, success_rate, project_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                agent.agent_id,
                agent.agent_type,
                agent.name,
                agent.description,
                agent.specialization,
                agent.status.value if hasattr(agent.status, 'value') else agent.status,
                json.dumps(agent.capabilities),
                json.dumps(agent.configuration),
                agent.created_at.isoformat(),
                agent.last_active.isoformat(),
                agent.tasks_completed,
                agent.success_rate,
                agent.project_id
            )
            
            self.execute_update(query, params)
            return True
        except Exception as e:
            self.logger.error(f"Error saving agent: {e}")
            return False
    
    def get_agent(self, agent_id: str) -> Optional[Agent]:
        """Get an agent by ID."""
        try:
            query = "SELECT * FROM agents WHERE agent_id = ?"
            rows = self.execute_query(query, (agent_id,))
            
            if rows:
                row = rows[0]
                return Agent(
                    agent_id=row['agent_id'],
                    agent_type=row['agent_type'],
                    name=row['name'] or '',
                    description=row['description'] or '',
                    specialization=row['specialization'],
                    status=row['status'],
                    capabilities=json.loads(row['capabilities'] or '[]'),
                    configuration=json.loads(row['configuration'] or '{}'),
                    created_at=datetime.fromisoformat(row['created_at']),
                    last_active=datetime.fromisoformat(row['last_active']),
                    tasks_completed=row['tasks_completed'],
                    success_rate=row['success_rate'],
                    project_id=row['project_id']
                )
            return None
        except Exception as e:
            self.logger.error(f"Error getting agent: {e}")
            return None
    
    def list_agents(self, project_id: Optional[str] = None) -> List[Agent]:
        """List agents, optionally filtered by project."""
        try:
            if project_id:
                query = "SELECT * FROM agents WHERE project_id = ? ORDER BY created_at DESC"
                params = (project_id,)
            else:
                query = "SELECT * FROM agents ORDER BY created_at DESC"
                params = ()
            
            rows = self.execute_query(query, params)
            
            agents = []
            for row in rows:
                agent = Agent(
                    agent_id=row['agent_id'],
                    agent_type=row['agent_type'],
                    name=row['name'] or '',
                    description=row['description'] or '',
                    specialization=row['specialization'],
                    status=row['status'],
                    capabilities=json.loads(row['capabilities'] or '[]'),
                    configuration=json.loads(row['configuration'] or '{}'),
                    created_at=datetime.fromisoformat(row['created_at']),
                    last_active=datetime.fromisoformat(row['last_active']),
                    tasks_completed=row['tasks_completed'],
                    success_rate=row['success_rate'],
                    project_id=row['project_id']
                )
                agents.append(agent)
            
            return agents
        except Exception as e:
            self.logger.error(f"Error listing agents: {e}")
            return []
    
    def delete_agent(self, agent_id: str) -> bool:
        """Delete an agent and related data."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Delete related data first
                cursor.execute("DELETE FROM memory WHERE agent_id = ?", (agent_id,))
                cursor.execute("UPDATE tasks SET agent_id = NULL WHERE agent_id = ?", (agent_id,))
                cursor.execute("DELETE FROM agents WHERE agent_id = ?", (agent_id,))
                
                conn.commit()
                return True
        except Exception as e:
            self.logger.error(f"Error deleting agent: {e}")
            return False
    
    # Task operations
    def save_task(self, task: Task) -> bool:
        """Save or update a task."""
        try:
            query = """
                INSERT OR REPLACE INTO tasks 
                (task_id, title, description, task_type, status, priority, project_id, agent_id,
                 created_at, started_at, completed_at, estimated_duration, actual_duration,
                 dependencies, requirements, results, error_message)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                task.task_id,
                task.title,
                task.description,
                task.task_type,
                task.status.value if hasattr(task.status, 'value') else task.status,
                task.priority.value if hasattr(task.priority, 'value') else task.priority,
                task.project_id,
                task.agent_id,
                task.created_at.isoformat(),
                task.started_at.isoformat() if task.started_at else None,
                task.completed_at.isoformat() if task.completed_at else None,
                task.estimated_duration,
                task.actual_duration,
                json.dumps(task.dependencies),
                json.dumps(task.requirements),
                json.dumps(task.results),
                task.error_message
            )
            
            self.execute_update(query, params)
            return True
        except Exception as e:
            self.logger.error(f"Error saving task: {e}")
            return False
    
    def get_task(self, task_id: str) -> Optional[Task]:
        """Get a task by ID."""
        try:
            query = "SELECT * FROM tasks WHERE task_id = ?"
            rows = self.execute_query(query, (task_id,))
            
            if rows:
                row = rows[0]
                return Task(
                    task_id=row['task_id'],
                    title=row['title'],
                    description=row['description'] or '',
                    task_type=row['task_type'],
                    status=row['status'],
                    priority=row['priority'],
                    project_id=row['project_id'],
                    agent_id=row['agent_id'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    started_at=datetime.fromisoformat(row['started_at']) if row['started_at'] else None,
                    completed_at=datetime.fromisoformat(row['completed_at']) if row['completed_at'] else None,
                    estimated_duration=row['estimated_duration'],
                    actual_duration=row['actual_duration'],
                    dependencies=json.loads(row['dependencies'] or '[]'),
                    requirements=json.loads(row['requirements'] or '{}'),
                    results=json.loads(row['results'] or '{}'),
                    error_message=row['error_message']
                )
            return None
        except Exception as e:
            self.logger.error(f"Error getting task: {e}")
            return None
    
    def list_tasks(self, project_id: Optional[str] = None, agent_id: Optional[str] = None) -> List[Task]:
        """List tasks, optionally filtered by project or agent."""
        try:
            conditions = []
            params = []
            
            if project_id:
                conditions.append("project_id = ?")
                params.append(project_id)
            
            if agent_id:
                conditions.append("agent_id = ?")
                params.append(agent_id)
            
            where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
            query = f"SELECT * FROM tasks{where_clause} ORDER BY created_at DESC"
            
            rows = self.execute_query(query, tuple(params))
            
            tasks = []
            for row in rows:
                task = Task(
                    task_id=row['task_id'],
                    title=row['title'],
                    description=row['description'] or '',
                    task_type=row['task_type'],
                    status=row['status'],
                    priority=row['priority'],
                    project_id=row['project_id'],
                    agent_id=row['agent_id'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    started_at=datetime.fromisoformat(row['started_at']) if row['started_at'] else None,
                    completed_at=datetime.fromisoformat(row['completed_at']) if row['completed_at'] else None,
                    estimated_duration=row['estimated_duration'],
                    actual_duration=row['actual_duration'],
                    dependencies=json.loads(row['dependencies'] or '[]'),
                    requirements=json.loads(row['requirements'] or '{}'),
                    results=json.loads(row['results'] or '{}'),
                    error_message=row['error_message']
                )
                tasks.append(task)
            
            return tasks
        except Exception as e:
            self.logger.error(f"Error listing tasks: {e}")
            return []
    
    # Context operations
    def save_context(self, context: Context) -> bool:
        """Save or update context."""
        try:
            query = """
                INSERT OR REPLACE INTO context 
                (context_id, project_id, context_type, data, created_at, updated_at, version)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                context.context_id,
                context.project_id,
                context.context_type,
                json.dumps(context.data),
                context.created_at.isoformat(),
                context.updated_at.isoformat(),
                context.version
            )
            
            self.execute_update(query, params)
            return True
        except Exception as e:
            self.logger.error(f"Error saving context: {e}")
            return False
    
    def get_context(self, context_id: str) -> Optional[Context]:
        """Get context by ID."""
        try:
            query = "SELECT * FROM context WHERE context_id = ?"
            rows = self.execute_query(query, (context_id,))
            
            if rows:
                row = rows[0]
                return Context(
                    context_id=row['context_id'],
                    project_id=row['project_id'],
                    context_type=row['context_type'],
                    data=json.loads(row['data'] or '{}'),
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at']),
                    version=row['version']
                )
            return None
        except Exception as e:
            self.logger.error(f"Error getting context: {e}")
            return None
    
    # Memory operations
    def save_memory(self, memory: Memory) -> bool:
        """Save or update memory."""
        try:
            query = """
                INSERT OR REPLACE INTO memory 
                (memory_id, agent_id, memory_type, content, importance, created_at, accessed_at, access_count, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                memory.memory_id,
                memory.agent_id,
                memory.memory_type,
                json.dumps(memory.content),
                memory.importance,
                memory.created_at.isoformat(),
                memory.accessed_at.isoformat(),
                memory.access_count,
                json.dumps(memory.tags)
            )
            
            self.execute_update(query, params)
            return True
        except Exception as e:
            self.logger.error(f"Error saving memory: {e}")
            return False
    
    def get_agent_memories(self, agent_id: str, limit: int = 100) -> List[Memory]:
        """Get memories for an agent."""
        try:
            query = """
                SELECT * FROM memory 
                WHERE agent_id = ? 
                ORDER BY importance DESC, accessed_at DESC 
                LIMIT ?
            """
            rows = self.execute_query(query, (agent_id, limit))
            
            memories = []
            for row in rows:
                memory = Memory(
                    memory_id=row['memory_id'],
                    agent_id=row['agent_id'],
                    memory_type=row['memory_type'],
                    content=json.loads(row['content'] or '{}'),
                    importance=row['importance'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    accessed_at=datetime.fromisoformat(row['accessed_at']),
                    access_count=row['access_count'],
                    tags=json.loads(row['tags'] or '[]')
                )
                memories.append(memory)
            
            return memories
        except Exception as e:
            self.logger.error(f"Error getting agent memories: {e}")
            return []
    
    # Performance metrics operations
    def save_metric(self, metric: PerformanceMetric) -> bool:
        """Save a performance metric."""
        try:
            query = """
                INSERT INTO performance_metrics 
                (metric_id, metric_name, value, unit, timestamp, source, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                metric.metric_id,
                metric.metric_name,
                str(metric.value),
                metric.unit,
                metric.timestamp.isoformat(),
                metric.source,
                json.dumps(metric.metadata)
            )
            
            self.execute_update(query, params)
            return True
        except Exception as e:
            self.logger.error(f"Error saving metric: {e}")
            return False
    
    def get_metrics(self, metric_name: Optional[str] = None, 
                   source: Optional[str] = None, 
                   limit: int = 1000) -> List[PerformanceMetric]:
        """Get performance metrics with optional filtering."""
        try:
            conditions = []
            params = []
            
            if metric_name:
                conditions.append("metric_name = ?")
                params.append(metric_name)
            
            if source:
                conditions.append("source = ?")
                params.append(source)
            
            where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
            query = f"SELECT * FROM performance_metrics{where_clause} ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            
            rows = self.execute_query(query, tuple(params))
            
            metrics = []
            for row in rows:
                metric = PerformanceMetric(
                    metric_id=row['metric_id'],
                    metric_name=row['metric_name'],
                    value=row['value'],
                    unit=row['unit'],
                    timestamp=datetime.fromisoformat(row['timestamp']),
                    source=row['source'],
                    metadata=json.loads(row['metadata'] or '{}')
                )
                metrics.append(metric)
            
            return metrics
        except Exception as e:
            self.logger.error(f"Error getting metrics: {e}")
            return []
    
    def cleanup_old_metrics(self, days_to_keep: int = 30) -> int:
        """Clean up old performance metrics."""
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            query = "DELETE FROM performance_metrics WHERE timestamp < ?"
            return self.execute_update(query, (cutoff_date.isoformat(),))
        except Exception as e:
            self.logger.error(f"Error cleaning up metrics: {e}")
            return 0
    
    def get_database_stats(self) -> Dict[str, int]:
        """Get database statistics."""
        try:
            stats = {}
            
            tables = ['projects', 'agents', 'tasks', 'context', 'memory', 'snapshots', 'performance_metrics']
            
            for table in tables:
                query = f"SELECT COUNT(*) as count FROM {table}"
                rows = self.execute_query(query)
                stats[table] = rows[0]['count'] if rows else 0
            
            return stats
        except Exception as e:
            self.logger.error(f"Error getting database stats: {e}")
            return {}
       

    
    
    

    
    

    