"""
Memory System - Gestion avancée de la mémoire contextuelle des agents
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import asdict
from sqlalchemy import text 

from persistence.database import DatabaseManager

logger = logging.getLogger(__name__)

class MemorySystem:
    """
    Système de mémoire avancé pour les agents avec capacités de recherche contextuelle,
    apprentissage et oubli adaptatif.
    """
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.memory_cache = {}
        self.context_weights = {
            'recency': 0.3,
            'frequency': 0.2,
            'relevance': 0.3,
            'success_rate': 0.2
        }
        # Ensure the table exists on initialization
        self._ensure_table_exists()
    
    def _ensure_table_exists(self):
        """Ensure the agent_memories table exists"""
        try:
            create_table_query = """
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
                )
            """
            
            with self.db_manager.session_scope() as session:
                from sqlalchemy import text
                session.execute(text(create_table_query))
                logger.info("Agent memories table ensured to exist")
                
        except Exception as e:
            logger.error(f"Error ensuring agent_memories table exists: {e}")
    
    def store_memory(self, project_id: str, agent_name: str, memory_type: str, 
                    content: Dict[str, Any], tags: Optional[List[str]] = None) -> bool:
        """
        Stocke une nouvelle entrée mémoire avec métadonnées enrichies.
        """
        try:
            # Ensure table exists before storing
            self._ensure_table_exists()
            
            # Ensure tags is a list of strings
            if tags is None:
                tags = []
            
            # Convert all tags to strings and ensure they're properly formatted
            safe_tags = []
            for tag in tags:
                if isinstance(tag, (str, int, float, bool)):
                    safe_tags.append(str(tag))
                else:
                    safe_tags.append(str(tag))
            
            memory_entry = {
                'project_id': str(project_id),
                'agent_name': str(agent_name),
                'memory_type': str(memory_type),
                'content': json.dumps(content) if isinstance(content, dict) else str(content),
                'tags': json.dumps(safe_tags),  # Store as JSON string
                'timestamp': datetime.now().isoformat(),
                'access_count': 0,
                'relevance_score': 1.0
            }
            
            # Use direct database insertion
            try:
                with self.db_manager.session_scope() as session:
                    from sqlalchemy import text
                    
                    # Insert the memory
                    insert_query = """
                        INSERT INTO agent_memories 
                        (project_id, agent_name, memory_type, content, tags, timestamp, access_count, relevance_score)
                        VALUES (:project_id, :agent_name, :memory_type, :content, :tags, :timestamp, :access_count, :relevance_score)
                    """
                    
                    session.execute(text(insert_query), memory_entry)
                
                logger.info(f"Memory stored for agent {agent_name} in project {project_id}")
                # Update cache
                cache_key = f"{project_id}:{agent_name}"
                if cache_key in self.memory_cache:
                    del self.memory_cache[cache_key]
                return True
                
            except Exception as db_error:
                logger.error(f"Database error storing memory: {db_error}")
                return False
                
        except Exception as e:
            logger.error(f"Error storing memory: {e}")
            return False
    
    def get_contextual_memory(self, project_id: str, agent_name: str, 
                            context: str, limit: int = 10) -> Dict[str, Any]:
        """
        Récupère la mémoire contextuelle la plus pertinente pour un agent.
        """
        try:
            # Ensure table exists before querying
            self._ensure_table_exists()
            
            cache_key = f"{project_id}:{agent_name}:{context}"
            
            if cache_key in self.memory_cache:
                cached_result = self.memory_cache[cache_key]
                if self._is_cache_valid(cached_result['timestamp']):
                    return cached_result['data']
            
            # Query recent memories using direct SQL
            try:
                with self.db_manager.session_scope() as session:
                    from sqlalchemy import text
                    
                    query = """
                        SELECT * FROM agent_memories 
                        WHERE project_id = :project_id AND agent_name = :agent_name
                        ORDER BY timestamp DESC, relevance_score DESC
                        LIMIT :limit
                    """
                    
                    params = {
                        'project_id': str(project_id),
                        'agent_name': str(agent_name),
                        'limit': limit
                    }
                    
                    result = session.execute(text(query), params)
                    memories = result.fetchall()
                    
            except Exception as db_error:
                logger.error(f"Database error retrieving memories: {db_error}")
                return {"actions": [], "learnings": [], "decisions": []}
            
            if not memories:
                return {"actions": [], "learnings": [], "decisions": []}
            
            # Process and categorize memories
            categorized_memories = self._categorize_memories(memories)
            
            # Cache the result
            self.memory_cache[cache_key] = {
                'data': categorized_memories,
                'timestamp': datetime.now()
            }
            
            return categorized_memories
            
        except Exception as e:
            logger.error(f"Error retrieving contextual memory: {e}")
            return {"actions": [], "learnings": [], "decisions": []}
    
    def _categorize_memories(self, memories: List[Any]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Catégorise les mémoires par type.
        """
        categorized = {
            "actions": [],
            "learnings": [],
            "decisions": []
        }
        
        for memory in memories:
            try:
                # Convert SQLAlchemy Row to dict
                if hasattr(memory, '_mapping'):
                    memory_dict = dict(memory._mapping)
                else:
                    memory_dict = dict(memory)
                
                memory_type = memory_dict.get('memory_type', 'unknown')
                content = memory_dict.get('content', '{}')
                
                # Parse content if it's JSON
                if isinstance(content, str):
                    try:
                        parsed_content = json.loads(content)
                    except json.JSONDecodeError:
                        parsed_content = {'raw_content': content}
                else:
                    parsed_content = content
                
                memory_item = {
                    'timestamp': memory_dict.get('timestamp'),
                    'content': parsed_content,
                    'relevance_score': memory_dict.get('relevance_score', 1.0)
                }
                
                if memory_type in ['task_completed', 'action', 'execution']:
                    categorized["actions"].append(memory_item)
                elif memory_type in ['learning', 'insight', 'pattern']:
                    categorized["learnings"].append(memory_item)
                elif memory_type in ['decision', 'choice', 'strategy']:
                    categorized["decisions"].append(memory_item)
                else:
                    # Default to actions for unknown types
                    categorized["actions"].append(memory_item)
                    
            except Exception as e:
                logger.warning(f"Error processing memory item: {e}")
                continue
        
        return categorized
    
    def _is_cache_valid(self, cache_timestamp: datetime, validity_minutes: int = 5) -> bool:
        """
        Vérifie si le cache est encore valide.
        """
        return datetime.now() - cache_timestamp < timedelta(minutes=validity_minutes)
    
    def update_memory_relevance(self, project_id: str, agent_name: str, 
                              memory_id: str, new_relevance: float):
        """
        Met à jour le score de pertinence d'une mémoire.
        """
        try:
            with self.db_manager.session_scope() as session:
                from sqlalchemy import text
                
                query = """
                    UPDATE agent_memories 
                    SET relevance_score = :relevance, access_count = access_count + 1
                    WHERE project_id = :project_id AND agent_name = :agent_name AND id = :memory_id
                """
                
                params = {
                    'relevance': float(new_relevance),
                    'project_id': str(project_id),
                    'agent_name': str(agent_name),
                    'memory_id': str(memory_id)
                }
                
                session.execute(text(query), params)
            
            # Clear cache for this agent
            cache_key_pattern = f"{project_id}:{agent_name}"
            keys_to_remove = [key for key in self.memory_cache.keys() if key.startswith(cache_key_pattern)]
            for key in keys_to_remove:
                del self.memory_cache[key]
                
        except Exception as e:
            logger.error(f"Error updating memory relevance: {e}")
    
    def cleanup_old_memories(self, days_threshold: int = 30):
        """
        Nettoie les anciennes mémoires peu pertinentes.
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days_threshold)
            
            with self.db_manager.session_scope() as session:
                from sqlalchemy import text
                
                query = """
                    DELETE FROM agent_memories 
                    WHERE timestamp < :cutoff_date AND relevance_score < 0.3
                """
                
                params = {'cutoff_date': cutoff_date.isoformat()}
                
                result = session.execute(text(query), params)
                
                if result.rowcount > 0:
                    logger.info(f"Cleaned up {result.rowcount} old memories older than {days_threshold} days")
                    # Clear all cache
                    self.memory_cache.clear()
            
        except Exception as e:
            logger.error(f"Error cleaning up old memories: {e}")
    
    def get_agent_learning_patterns(self, project_id: str, agent_name: str) -> Dict[str, Any]:
        """
        Analyse les patterns d'apprentissage d'un agent.
        """
        try:
            with self.db_manager.session_scope() as session:
                from sqlalchemy import text
                
                query = """
                    SELECT memory_type, COUNT(*) as count, AVG(relevance_score) as avg_relevance
                    FROM agent_memories 
                    WHERE project_id = :project_id AND agent_name = :agent_name
                    GROUP BY memory_type
                    ORDER BY count DESC
                """
                
                params = {
                    'project_id': str(project_id),
                    'agent_name': str(agent_name)
                }
                
                result = session.execute(text(query), params)
                patterns = result.fetchall()
            
            if not patterns:
                return {"patterns": [], "total_memories": 0}
            
            # Convert to list of dicts
            pattern_list = []
            total_memories = 0
            
            for pattern in patterns:
                if hasattr(pattern, '_mapping'):
                    pattern_dict = dict(pattern._mapping)
                else:
                    pattern_dict = dict(pattern)
                
                pattern_list.append(pattern_dict)
                total_memories += pattern_dict.get('count', 0)
            
            return {
                "patterns": pattern_list,
                "total_memories": total_memories,
                "most_common_type": pattern_list[0]['memory_type'] if pattern_list else None
            }
            
        except Exception as e:
            logger.error(f"Error analyzing learning patterns: {e}")
            return {"patterns": [], "total_memories": 0}
