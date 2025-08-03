"""
Database configuration and connection management.
"""
from __future__ import annotations
from dataclasses import asdict
import hashlib
import os
import json
import logging
import shutil
from typing import Any, Dict, Generator, Optional, List
from contextlib import contextmanager
from datetime import datetime, timedelta
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session

from sqlalchemy.pool import StaticPool
from typing import Any, Dict, Generator, Optional, List, Union
from .models import Base, Project, Agent, Task, Context, Memory, Snapshot, Performance, ProjectStatus

logger = logging.getLogger(__name__)

_db_manager: Optional[DatabaseManager] = None

class DatabaseManager:
    """Manages database connections and sessions using SQLAlchemy ORM."""
    
    def __init__(self, database_url: Optional[str] = None):
        """Initialize database manager."""
        self.logger = logging.getLogger(__name__)
        self.database_url = database_url or self._get_database_url()
        self.engine = self._create_engine()
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
        self._setup_database()
    
    def _get_database_url(self) -> str:
        """Get database URL from environment or default to SQLite."""
        return os.getenv('DATABASE_URL', 'sqlite:///./multiagent_system.db')
    
    def _create_engine(self):
        """Create database engine with appropriate configuration."""
        if self.database_url.startswith('sqlite'):
            engine = create_engine(
                self.database_url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
                echo=os.getenv('DEBUG_SQL', 'false').lower() == 'true'
            )
            @event.listens_for(engine, "connect")
            def set_sqlite_pragma(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()
        else: # PostgreSQL or other
            engine = create_engine(
                self.database_url,
                pool_size=10,
                max_overflow=20,
                pool_pre_ping=True,
                echo=os.getenv('DEBUG_SQL', 'false').lower() == 'true'
            )
        return engine

    def _setup_database(self):
        """Create database tables if they don't exist."""
        try:
            Base.metadata.create_all(bind=self.engine)
            
            # Create additional tables that might not be in models
            with self.engine.connect() as connection:
                # Agent registrations table
                connection.execute(text("""
                    CREATE TABLE IF NOT EXISTS agent_registrations (
                        id SERIAL PRIMARY KEY,
                        agent_id TEXT NOT NULL,
                        name TEXT,
                        agent_type TEXT,
                        project_id TEXT,
                        registered_at TIMESTAMP,
                        config JSONB
                    );
                """))
                
                # Agent memories table for the memory system
                connection.execute(text("""
                    CREATE TABLE IF NOT EXISTS agent_memories (
                        id SERIAL PRIMARY KEY,
                        project_id TEXT NOT NULL,
                        agent_name TEXT NOT NULL,
                        memory_type TEXT NOT NULL,
                        content TEXT,
                        tags TEXT,
                        timestamp TEXT,
                        access_count INTEGER DEFAULT 0,
                        relevance_score REAL DEFAULT 1.0,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """))
                
                # Agent configurations table
                connection.execute(text("""
                    CREATE TABLE IF NOT EXISTS agent_configurations (
                        id SERIAL PRIMARY KEY,
                        name TEXT UNIQUE NOT NULL,
                        agent_type TEXT,
                        specialization TEXT,
                        system_message TEXT,
                        llm_config TEXT,
                        max_consecutive_auto_reply INTEGER,
                        human_input_mode TEXT,
                        code_execution_config TEXT,
                        capabilities TEXT,
                        dependencies TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """))
                
                # Agent final metrics table
                connection.execute(text("""
                    CREATE TABLE IF NOT EXISTS agent_final_metrics (
                        id SERIAL PRIMARY KEY,
                        agent_id TEXT NOT NULL,
                        metrics TEXT,
                        unregistered_at TIMESTAMP,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """))
                
                connection.commit()
                
            self.logger.info("Database tables checked/created successfully")
        except Exception as e:
            self.logger.error(f"Error creating database tables: {e}")
            raise
    
    def compute_content_hash(self, content: str) -> str:
        """Calcule le hash SHA-256 du contenu d'un fichier."""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    @contextmanager
    def session_scope(self) -> Generator[Session, None, None]:
        """Provide a transactional scope around a series of operations."""
        session = self.SessionLocal()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            logger.error("Database session rolled back due to an exception.", exc_info=True)
            raise
        finally:
            session.close()

    # --- Project Operations (ORM-based) ---

    def save_project(self, project_obj: Project) -> bool:
        """Save or update a Project ORM object."""
        try:
            with self.session_scope() as session:
                session.merge(project_obj)
            self.logger.info(f"Project '{project_obj.name}' saved successfully.")
            return True
        except Exception as e:
            self.logger.error(f"Error saving project: {e}", exc_info=True)
            return False
        
    def get_project(self, project_id: str) -> Optional[Project]:
        """Get a project by ID. Returns a SQLAlchemy Project model object."""
        try:
            with self.session_scope() as session:
                return session.query(Project).filter(Project.id == project_id).first()
        except Exception as e:
            logger.error(f"Error getting project {project_id}: {e}")
            return None

    def list_projects(self) -> List[Project]:
        """List all projects. Returns a list of SQLAlchemy Project model objects."""
        try:
            with self.session_scope() as session:
                return session.query(Project).order_by(Project.updated_at.desc()).all()
        except Exception as e:
            logger.error(f"Error listing projects: {e}")
            return []

    def delete_project(self, project_id: str) -> bool:
        """Delete a project by its ID."""
        try:
            with self.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project:
                    session.delete(project)
                    logger.info(f"Project {project_id} deleted successfully.")
                    return True
                logger.warning(f"Project {project_id} not found for deletion.")
                return False
        except Exception as e:
            logger.error(f"Error deleting project {project_id}: {e}")
            return False

    def save_agent(self, agent_data: Dict[str, Any]) -> bool:
        """Save or update an agent from a dictionary."""
        try:
            agent_obj = Agent(**agent_data)
            with self.session_scope() as session:
                session.merge(agent_obj)
            logger.info(f"Agent '{agent_data.get('name')}' saved successfully.")
            return True
        except Exception as e:
            logger.error(f"Error saving agent: {e}")
            return False

    def get_agent(self, agent_id: int) -> Optional[Agent]:
        """Get an agent by its integer ID."""
        try:
            with self.session_scope() as session:
                return session.query(Agent).filter(Agent.id == agent_id).first()
        except Exception as e:
            logger.error(f"Error getting agent {agent_id}: {e}")
            return None

    def list_agents(self, project_id: Optional[str] = None) -> List[Agent]:
        """List agents, optionally filtered by project ID."""
        try:
            with self.session_scope() as session:
                query = session.query(Agent)
                if project_id:
                    query = query.filter(Agent.project_id == project_id)
                return query.order_by(Agent.created_at.desc()).all()
        except Exception as e:
            logger.error(f"Error listing agents: {e}")
            return []
    
    def save_agent_registration(self, registration_data: Dict[str, Any]) -> bool:
        """Saves an agent registration event using raw SQL for simplicity."""
        try:
            # This is a simple insert, so raw SQL is acceptable.
            with self.engine.connect() as connection:
                stmt = text("""
                    INSERT INTO agent_registrations 
                    (agent_id, name, agent_type, project_id, registered_at, config)
                    VALUES (:agent_id, :name, :agent_type, :project_id, :registered_at, :config)
                """)
                connection.execute(stmt, {
                    "agent_id": registration_data.get("agent_id"),
                    "name": registration_data.get("name"),
                    "agent_type": registration_data.get("agent_type"),
                    "project_id": registration_data.get("project_id"),
                    "registered_at": registration_data.get("registered_at"),#.isoformat(),
                    "config": json.dumps(registration_data.get("config", {}))
                })
                connection.commit()
            return True
        except Exception as e:
            logger.error(f"Error saving agent registration: {e}")
            return False

    def close(self):
        """Close database connections."""
        if self.engine:
            self.engine.dispose()
            logger.info("Database connections closed.")

    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()
    
    def execute_query(self, query: str, params: Optional[Dict[str, Any]] = None) -> List[dict]:
        """Execute a SELECT query and return results as a list of dictionaries."""
        if params is None:
            params = {}
        
        with self.session_scope() as session:
            result = session.execute(text(query), params)
            return [dict(row._mapping) for row in result]

    def execute_update(self, query: str, params: Optional[Dict[str, Any]] = None) -> int:
        """Execute an INSERT/UPDATE/DELETE query and return affected rows."""
        if params is None:
            params = {}
            
        with self.session_scope() as session:
            result = session.execute(text(query), params)
            session.commit() # Assurez-vous que le commit est bien là
            return result.rowcountt  # type: ignore
            
    def reset_database(self):
        """Reset database by dropping and recreating all tables."""
        try:
            with self.session_scope():
                Base.metadata.drop_all(bind=self.engine)
                Base.metadata.create_all(bind=self.engine)
            logger.info("Database reset successfully")
        except Exception as e:
            logger.error(f"Error resetting database: {e}")
            raise
    
    def backup_database(self, backup_path: str):
        """Create a backup of the database."""
        if self.database_url.startswith('sqlite'):
            db_path = self.database_url.replace('sqlite:///', '')
            shutil.copy2(db_path, backup_path)
            logger.info(f"Database backed up to {backup_path}")
        else:
            logger.warning("Backup not implemented for non-SQLite databases")
    
    def get_database_info(self) -> dict:
        """Get database information and statistics."""
        with self.session_scope() as session:
            info = {
                'database_url': self.database_url.split('@')[-1] if '@' in self.database_url else self.database_url,
                'engine_info': str(self.engine.url),
                'tables': []
            }
            
            for table in Base.metadata.tables.values():
                try:
                    query = text(f"SELECT COUNT(*) FROM {table.name}")
                    count = session.execute(query).scalar()
                    info['tables'].append({
                        'name': table.name,
                        'count': count,
                        'columns': [col.name for col in table.columns]
                    })
                except Exception as e:
                    logger.warning(f"Could not get info for table {table.name}: {e}")
            
            return info

    def save_memory_entry(self, memory_data: Dict[str, Any]) -> bool:
        """
        Sauvegarde une entrée de mémoire à partir d'un dictionnaire.
        """
        try:
            agent_name = memory_data['agent_name']
            project_id = memory_data['project_id']
            agent_query = "SELECT agent_id FROM agents WHERE name = :name AND project_id = :project_id"
            agent_rows = self.execute_query(agent_query, {'name': agent_name, 'project_id': project_id})

            if not agent_rows:
                self.logger.error(f"Agent '{agent_name}' non trouvé pour le projet '{project_id}'.")
                return False
            
            agent_id = agent_rows[0]['agent_id']

            query = """
                INSERT OR REPLACE INTO memory 
                (memory_id, agent_id, memory_type, content, importance, 
                 created_at, accessed_at, access_count, tags)
                VALUES (:memory_id, :agent_id, :memory_type, :content, :importance, 
                        :created_at, :accessed_at, :access_count, :tags)
            """
            params = {
                'memory_id': memory_data['id'],
                'agent_id': agent_id,
                'memory_type': memory_data['memory_type'],
                'content': json.dumps(memory_data['content']),
                'importance': memory_data['relevance_score'],
                'created_at': memory_data['created_at'],
                'accessed_at': memory_data['last_accessed'],
                'access_count': memory_data['access_count'],
                'tags': json.dumps(memory_data['tags'])
            }
            self.execute_update(query, params)
            return True
        except Exception as e:
            self.logger.error(f"Erreur lors de la sauvegarde de l'entrée mémoire: {e}")
            return False

    def save_code_snapshot(self, project_id: str, snapshot_data: Dict[str, Any]) -> bool:
        """
        Sauvegarde un snapshot de code à partir d'un dictionnaire.
        """
        try:
            file_path = snapshot_data['file_path']
            context_id = f"code_snapshot_{project_id}_{file_path}"

            query = """
                INSERT OR REPLACE INTO context
                (context_id, project_id, context_type, data, created_at, updated_at, version)
                VALUES (:context_id, :project_id, :context_type, :data, :created_at, :updated_at, :version)
            """
            params = {
                'context_id': context_id,
                'project_id': project_id,
                'context_type': 'code_snapshot',
                'data': json.dumps(snapshot_data),
                'created_at': snapshot_data['timestamp'],
                'updated_at': datetime.now().isoformat(),
                'version': snapshot_data['version']
            }
            self.execute_update(query, params)
            self.logger.info(f"Snapshot de code sauvegardé pour {file_path}")
            return True
        except Exception as e:
            self.logger.error(f"Erreur lors de la sauvegarde du snapshot de code pour {file_path}: {e}")
            return False

    def save_agent_configuration(self, config_data: Dict[str, Any]) -> bool:
        """Saves an agent configuration from a dictionary."""
        try:
            query = """
                INSERT OR REPLACE INTO agent_configurations
                (name, agent_type, specialization, system_message, llm_config,
                 max_consecutive_auto_reply, human_input_mode, code_execution_config,
                 capabilities, dependencies)
                VALUES (:name, :agent_type, :specialization, :system_message, :llm_config,
                        :max_consecutive_auto_reply, :human_input_mode, :code_execution_config,
                        :capabilities, :dependencies)
            """
            params = {
                'name': config_data['name'],
                'agent_type': config_data['agent_type'],
                'specialization': config_data['specialization'],
                'system_message': config_data['system_message'],
                'llm_config': json.dumps(config_data['llm_config']),
                'max_consecutive_auto_reply': config_data['max_consecutive_auto_reply'],
                'human_input_mode': config_data['human_input_mode'],
                'code_execution_config': json.dumps(config_data['code_execution_config']),
                'capabilities': json.dumps(config_data['capabilities']),
                'dependencies': json.dumps(config_data['dependencies'])
            }
            self.execute_update(query, params)
            self.logger.info(f"Configuration sauvegardée pour l'agent {config_data['name']}")
            return True
        except Exception as e:
            self.logger.error(f"Erreur lors de la sauvegarde de la config agent pour {config_data.get('name', 'UNKNOWN')}: {e}")
            return False

    def search_memories(self, project_id: str, agent_name: Optional[str], 
                        memory_type: Optional[str], tags: Optional[List[str]], 
                        limit: int) -> List[Dict[str, Any]]:
        """Recherche des mémoires en base de données et retourne une liste de dictionnaires."""
        try:
            params = {'project_id': project_id}
            conditions = ["project_id = :project_id"]

            if agent_name:
                agent_id_rows = self.execute_query("SELECT agent_id FROM agents WHERE name = :name", {'name': agent_name})
                if agent_id_rows:
                    agent_id = agent_id_rows[0]['agent_id']
                    conditions.append("agent_id = :agent_id")
                    params['agent_id'] = agent_id
                else:
                    return []

            if memory_type:
                conditions.append("memory_type = :memory_type")
                params['memory_type'] = memory_type

            if tags:
                for i, tag in enumerate(tags):
                    tag_param = f'tag_{i}'
                    conditions.append(f"tags LIKE :{tag_param}")
                    params[tag_param] = f'%"{tag}"%'

            where_clause = " AND ".join(conditions)
            query = f"""
                SELECT * FROM memory 
                WHERE {where_clause} 
                ORDER BY importance DESC, accessed_at DESC 
                LIMIT :limit
            """
            params['limit'] = str(limit)
            
            rows = self.execute_query(query, params)
            return [dict(row) for row in rows]
        except Exception as e:
            self.logger.error(f"Erreur lors de la recherche de mémoires: {e}")
            return []
        
    def update_memory_relevance(self, memory_id: str, new_relevance: float) -> bool:
        """Met à jour le score de pertinence d'une mémoire."""
        try:
            query = "UPDATE memory SET importance = :relevance WHERE memory_id = :memory_id"
            self.execute_update(query, {'relevance': new_relevance, 'memory_id': memory_id})
            return True
        except Exception as e:
            self.logger.error(f"Erreur lors de la mise à jour de la pertinence: {e}")
            return False
        
    def mark_memory_obsolete(self, memory_id: str) -> bool:
        """Marque une mémoire comme obsolète (par exemple en baissant sa pertinence)."""
        try:
            query = "UPDATE memory SET importance = 0.0 WHERE memory_id = :memory_id"
            self.execute_update(query, {'memory_id': memory_id})
            return True
        except Exception as e:
            self.logger.error(f"Erreur lors du marquage de la mémoire comme obsolète: {e}")
            return False
    
    def get_memory_stats(self, project_id: str) -> Dict[str, Any]:
        """Récupère les statistiques de mémoire pour un projet."""
        try:
            total_query = "SELECT COUNT(*) as total FROM memory WHERE project_id = :project_id"
            total_result = self.execute_query(total_query, {'project_id': project_id})
            total = total_result[0]['total'] if total_result else 0
            
            types_query = "SELECT memory_type, COUNT(*) as count FROM memory WHERE project_id = :project_id GROUP BY memory_type"
            types_rows = self.execute_query(types_query, {'project_id': project_id})
            types_dist = {row['memory_type']: row['count'] for row in types_rows}
            
            avg_rel_query = "SELECT AVG(importance) as avg_relevance FROM memory WHERE project_id = :project_id"
            avg_result = self.execute_query(avg_rel_query, {'project_id': project_id})
            avg_relevance = avg_result[0]['avg_relevance'] if avg_result and avg_result[0]['avg_relevance'] else 0.0

            return {
                "total": total,
                "types": types_dist,
                "avg_relevance": avg_relevance,
                "last_cleanup": None
            }
        except Exception as e:
            self.logger.error(f"Erreur lors de la récupération des stats mémoire: {e}")
            return {}
    
    def cleanup_old_memories(self, project_id: str, cutoff_date: datetime) -> int:
        """Supprime les anciennes mémoires pour un projet."""
        try:
            query = "DELETE FROM memory WHERE project_id = :project_id AND last_accessed < :cutoff_date"
            return self.execute_update(query, {'project_id': project_id, 'cutoff_date': cutoff_date.isoformat()})
        except Exception as e:
            self.logger.error(f"Erreur lors du nettoyage des anciennes mémoires: {e}")
            return 0    

    def save_project_context(self, project_id: str, context_data: Dict[str, Any]) -> bool:
        """Saves a project's context to the 'contexts' table using PostgreSQL syntax."""
        try:
            context_id = f"project_main_{project_id}"
            context_type = "project_main"
            version = context_data.get('version', 1)
            created_at = context_data.get('created_at', datetime.now().isoformat())
            updated_at = datetime.now().isoformat()

            query = """
                INSERT INTO contexts 
                (id, project_id, context_type, data, created_at, updated_at, "version")
                VALUES (:id, :project_id, :context_type, :data, :created_at, :updated_at, :version)
                ON CONFLICT (id) DO UPDATE SET
                    data = EXCLUDED.data,
                    updated_at = EXCLUDED.updated_at,
                    "version" = EXCLUDED.version;
            """
            # Note: "version" est entre guillemets car c'est un mot-clé SQL.

            params = {
                'id': context_id,
                'project_id': project_id,
                'context_type': context_type,
                'data': json.dumps(context_data),
                'created_at': created_at,
                'updated_at': updated_at,
                'version': version
            }
            
            self.execute_update(query, params)
            self.logger.info(f"Main context saved for project {project_id}")
            return True
        except Exception as e:
            self.logger.error(f"Error saving project context: {e}")
            return False

    def load_project_context(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Loads a project's main context from the 'contexts' table."""
        try:
            context_id = f"project_main_{project_id}"
            query = "SELECT data FROM contexts WHERE id = :context_id"
            rows = self.execute_query(query, {'context_id': context_id})
            
            if rows:
                # SQLAlchemy a déjà converti la colonne JSON en dictionnaire.
                # On retourne donc directement la valeur.
                return rows[0]['data']
            
            self.logger.warning(f"No main context found for project {project_id}")
            return None
        except Exception as e:
            # Log plus détaillé pour le débogage
            self.logger.error(f"Error loading project context for {project_id}: {e}", exc_info=True)
            return None
        
    def save_agent_metrics(self, agent_id: str, metrics: Dict[str, Any]) -> bool:
        """Saves final agent metrics upon unregistration."""
        try:
            query = """
                INSERT OR REPLACE INTO agent_final_metrics
                (agent_id, metrics, unregistered_at) VALUES (:agent_id, :metrics, :unregistered_at)
            """
            params = {
                'agent_id': agent_id,
                'metrics': json.dumps(metrics, default=str),
                'unregistered_at': metrics.get("unregistered_at")
            }
            self.execute_update(query, params)
            self.logger.info(f"Saved final metrics for agent {agent_id}")
            return True
        except Exception as e:
            self.logger.error(f"Error saving agent metrics: {e}")
            return False
     
    def delete_agent(self, agent_id: str) -> bool:
        """Delete an agent and related data."""
        try:
            with self.session_scope() as session:
                agent = session.query(Agent).filter(Agent.id == agent_id).first()
                if agent:
                    session.delete(agent)
                    return True
                return False
        except Exception as e:
            self.logger.error(f"Error deleting agent: {e}")
            return False   
   
    def save_task(self, task_obj: Task) -> bool:
        """Save or update a Task ORM object."""
        try:
            with self.session_scope() as session:
                session.merge(task_obj)
            self.logger.info(f"Task '{task_obj.title}' (ID: {task_obj.id}) saved successfully.")
            return True
        except Exception as e:
            self.logger.error(f"Error saving task {task_obj.id}: {e}", exc_info=True)
            return False

    def get_task(self, task_id: str) -> Optional[Task]:
        """Get a task by its string ID."""
        try:
            with self.session_scope() as session:
                return session.query(Task).filter(Task.id == task_id).first()
        except Exception as e:
            self.logger.error(f"Error getting task {task_id}: {e}", exc_info=True)
            return None
    
    def load_project(self, project_id: str) -> Optional[Project]:
        """Alias pour get_project."""
        return self.get_project(project_id)
        
    def load_agent_configuration(self, agent_name: str) -> Optional[Dict[str, Any]]:
        """Loads an agent configuration from the database and returns it as a dictionary."""
        try:
            query = "SELECT * FROM agent_configurations WHERE name = :name"
            rows = self.execute_query(query, {'name': agent_name})
            if not rows:
                return None

            return dict(rows[0])
        except Exception as e:
            self.logger.error(f"Error loading agent configuration for {agent_name}: {e}")
            return None
 
def get_database_manager() -> DatabaseManager:
    """Get or create the global database manager instance."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager

@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Context manager for database sessions from the global manager."""
    db_manager = get_database_manager()
    with db_manager.session_scope() as session:
        yield session

def init_database(database_url: Optional[str] = None) -> DatabaseManager:
    """Initialize the global database manager with an optional custom URL."""
    global _db_manager
    _db_manager = DatabaseManager(database_url)
    return _db_manager
