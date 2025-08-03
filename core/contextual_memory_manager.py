# Fichier: core/contextual_memory_manager.py
# CODE COMPLET ET CORRIGÉ

"""
Contextual Memory Manager - Façade
A unified interface to manage agent memory, project context, and snapshots.
This class orchestrates the lower-level managers.
"""
from datetime import datetime
import logging
import os
import re
from typing import Dict, List, Any, Optional
from venv import logger
# --- CORRECTION: Imports ajoutés et réorganisés ---
from persistence.database import DatabaseManager
from core.memory_system import MemorySystem
from agents.registry import AgentRegistry # Ajout pour accéder aux détails de l'agent
from context.project_context import ProjectContextManager
from context.file_context import FileContextManager
from context.dependency_tracker import DependencyTracker
from context.snapshot_manager import SnapshotManager

from persistence.database import DatabaseManager
from core.memory_system import MemorySystem
from agents.registry import AgentRegistry 


logger = logging.getLogger(__name__)

class ContextualMemoryManager:
    """
    Acts as a high-level facade to manage the complete state and memory
    for agents and projects.
    """
    
    # --- CORRECTION: Injection de toutes les dépendances ---
    def __init__(self, 
                 db_manager: DatabaseManager,
                 memory_system: MemorySystem,
                 agent_registry: AgentRegistry,
                 project_context_manager: ProjectContextManager,
                 file_context_manager: FileContextManager,
                 dependency_tracker: Optional[DependencyTracker] = None,
                 snapshot_manager: Optional[SnapshotManager] = None):
        """
        Initializes the manager with all required lower-level handlers.
        """
        self.db_manager = db_manager
        self.memory_system = memory_system
        self.agent_registry = agent_registry
        self.project_context_manager = project_context_manager
        self.file_context_manager = file_context_manager
        self.dependency_tracker = dependency_tracker
        self.snapshot_manager = snapshot_manager
        logger.info("✅ ContextualMemoryManager initialized with all sub-managers.")
        self.logger =logging.getLogger(__name__)
        self.context_cache = {}  # Cache pour les contextes des agents
    def get_context(self, agent_name: str, project_id: str) -> Dict[str, Any]:
        """
        Récupère le contexte complet pour un agent dans un projet.
        """
        try:
            cache_key = f"{project_id}:{agent_name}"
            
            # Check cache first
            if cache_key in self.context_cache:
                cached_context = self.context_cache[cache_key]
                if self._is_cache_valid(cached_context.get('timestamp')):
                    return cached_context['data']
            
            # Get agent memory from memory system
            agent_memory = self.memory_system.get_contextual_memory(
                project_id, agent_name, "general", limit=20
            )
            
            # Get agent configuration
            agent_config = self._get_agent_config(agent_name)
            
            # Get project context
            project_context = self.get_project_context(project_id)
            
            # Build comprehensive context
            context = {
                'agent_name': agent_name,
                'project_id': project_id,
                'agent_memory': agent_memory,
                'agent_config': agent_config,
                'project_context': project_context,
                'agent_state': {
                    'current_focus': self._determine_current_focus(agent_memory),
                    'last_activity': datetime.now().isoformat(),
                    'performance_metrics': self._calculate_performance_metrics(agent_memory)
                },
                'relevant_files': self._get_relevant_files(project_id, agent_name),
                'interdependencies': self._get_interdependencies(project_id, agent_name),
                'timestamp': datetime.now().isoformat()
            }
            
            # Cache the context
            self.context_cache[cache_key] = {
                'data': context,
                'timestamp': datetime.now()
            }
            
            return context
            
        except Exception as e:
            self.logger.error(f"Critical error in get_context for agent {agent_name}: {e}")
            return self._get_default_context(agent_name, project_id)
        
    def get_project_context(self, project_id: str) -> Dict[str, Any]:
        """
        Récupère le contexte global du projet.
        """
        try:
            # Try to load from database first
            project_context = self.db_manager.load_project_context(project_id)
            
            if project_context:
                return project_context
            
            # If not found, try to get project metadata
            project = self.db_manager.get_project(project_id)
            
            if project:
                # Convert SQLAlchemy model to dict
                project_dict = {
                    'id': project.id,
                    'name': project.name,
                    'description': project.description or 'No description available',
                    'project_type': project.project_type or 'unknown',
                    'status': project.status or 'active',
                    'tech_stack': project.tech_stack or [],
                    'created_at': project.created_at.isoformat() if project.created_at else datetime.now().isoformat(),
                    'updated_at': project.updated_at.isoformat() if project.updated_at else datetime.now().isoformat(),
                    'completion_percentage': getattr(project, 'completion_percentage', 0.0),
                    'current_phase': getattr(project, 'current_phase', 'development'),
                    'file_structure': getattr(project, 'file_structure', {}),
                    'agents_involved': getattr(project, 'agents_involved', [])
                }
                
                return {
                    'project_metadata': project_dict,
                    'file_snapshots': {},
                    'recent_changes': [],
                    'dependencies': []
                }
            
            # Return default context if nothing found
            return self._get_default_project_context(project_id)
            
        except Exception as e:
            self.logger.error(f"Error getting project context for {project_id}: {e}")
            return self._get_default_project_context(project_id)
    
    def get_relevant_context_for_task(self, project_id: str, task_description: str, 
                                    agent_name: str) -> Dict[str, Any]:
        """
        Récupère le contexte pertinent pour une tâche spécifique.
        """
        try:
            # Get base context
            base_context = self.get_context(agent_name, project_id)
            
            # Get task-specific memory
            task_memory = self.memory_system.get_contextual_memory(
                project_id, agent_name, task_description, limit=10
            )
            
            # Enhance context with task-specific information
            task_context = {
                **base_context,
                'task_description': task_description,
                'task_memory': task_memory,
                'relevant_files': self._get_files_for_task(project_id, task_description),
                'similar_tasks': self._get_similar_tasks(project_id, task_description)
            }
            
            return task_context
            
        except Exception as e:
            self.logger.error(f"Error getting relevant context for task: {e}")
            return self.get_context(agent_name, project_id)
    
    def update_context(self, agent_name: str, project_id: str, context_update: Dict[str, Any]):
        """
        Met à jour le contexte d'un agent.
        """
        try:
            # Store the update as a memory
            self.memory_system.store_memory(
                project_id=project_id,
                agent_name=agent_name,
                memory_type=context_update.get('action', 'context_update'),
                content=context_update,
                tags=['context_update', 'agent_activity']
            )
            
            # Clear cache to force refresh
            cache_key = f"{project_id}:{agent_name}"
            if cache_key in self.context_cache:
                del self.context_cache[cache_key]
            
            self.logger.info(f"Context updated for agent {agent_name} in project {project_id}")
            
        except Exception as e:
            self.logger.error(f"Error updating context: {e}")
    
    def update_agent_performance(self, agent_name: str, project_id: str, 
                               task_result: Dict[str, Any]):
        """
        Met à jour les métriques de performance d'un agent.
        """
        try:
            performance_update = {
                'agent_name': agent_name,
                'project_id': project_id,
                'execution_time': task_result.get('execution_time', 0),
                'success': task_result.get('success', True),
                'timestamp': datetime.now().isoformat()
            }
            
            # Store as memory
            self.memory_system.store_memory(
                project_id=project_id,
                agent_name=agent_name,
                memory_type='performance_metric',
                content=performance_update,
                tags=['performance', 'metrics']
            )
            
        except Exception as e:
            self.logger.error(f"Error updating agent performance: {e}")
    
    def _get_agent_config(self, agent_name: str) -> Dict[str, Any]:
        """
        Récupère la configuration d'un agent.
        """
        try:
            # Try to load from database
            config = self.db_manager.load_agent_configuration(agent_name)
            
            if config:
                return config
            
            # Return default config
            return self._get_default_agent_config(agent_name)
            
        except Exception as e:
            self.logger.error(f"Error getting agent config for {agent_name}: {e}")
            return self._get_default_agent_config(agent_name)
    
    def _determine_current_focus(self, agent_memory: Dict[str, Any]) -> str:
        """
        Détermine le focus actuel de l'agent basé sur sa mémoire.
        """
        try:
            recent_actions = agent_memory.get('actions', [])
            
            if recent_actions:
                latest_action = recent_actions[0]
                content = latest_action.get('content', {})
                
                if isinstance(content, dict):
                    return content.get('focus', content.get('task', 'General development'))
                else:
                    return str(content)
            
            return 'Awaiting new tasks'
            
        except Exception as e:
            self.logger.error(f"Error determining current focus: {e}")
            return 'Unknown focus'
    
    def _calculate_performance_metrics(self, agent_memory: Dict[str, Any]) -> Dict[str, float]:
        """
        Calcule les métriques de performance basées sur la mémoire.
        """
        try:
            actions = agent_memory.get('actions', [])
            
            if not actions:
                return {
                    'total_tasks': 0.0,
                    'success_rate': 1.0,
                    'avg_execution_time': 0.0
                }
            
            total_tasks = len(actions)
            successful_tasks = sum(1 for action in actions 
                                 if action.get('content', {}).get('success', True))
            
            success_rate = successful_tasks / total_tasks if total_tasks > 0 else 1.0
            
            # Calculate average execution time if available
            execution_times = []
            for action in actions:
                content = action.get('content', {})
                if isinstance(content, dict) and 'execution_time' in content:
                    execution_times.append(content['execution_time'])
            
            avg_execution_time = sum(execution_times) / len(execution_times) if execution_times else 0.0
            
            return {
                'total_tasks': float(total_tasks),
                'success_rate': success_rate,
                'avg_execution_time': avg_execution_time
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating performance metrics: {e}")
            return {
                'total_tasks': 0.0,
                'success_rate': 1.0,
                'avg_execution_time': 0.0
            }
    
    def _get_relevant_files(self, project_id: str, agent_name: str) -> List[str]:
        """
        Récupère les fichiers pertinents pour un agent.
        """
        try:
            # This would typically query the project structure
            # For now, return empty list
            return []
            
        except Exception as e:
            self.logger.error(f"Error getting relevant files: {e}")
            return []
    
    def _get_interdependencies(self, project_id: str, agent_name: str) -> List[Dict[str, Any]]:
        """
        Récupère les interdépendances de l'agent.
        """
        try:
            # This would typically analyze agent interactions
            # For now, return empty list
            return []
            
        except Exception as e:
            self.logger.error(f"Error getting interdependencies: {e}")
            return []
    
    def _get_files_for_task(self, project_id: str, task_description: str) -> List[str]:
        """
        Récupère les fichiers pertinents pour une tâche.
        """
        try:
            # This would analyze the task and return relevant files
            return []
            
        except Exception as e:
            self.logger.error(f"Error getting files for task: {e}")
            return []
    
    def _get_similar_tasks(self, project_id: str, task_description: str) -> List[Dict[str, Any]]:
        """
        Récupère les tâches similaires.
        """
        try:
            # This would find similar tasks in the project history
            return []
            
        except Exception as e:
            self.logger.error(f"Error getting similar tasks: {e}")
            return []
    
    def _is_cache_valid(self, timestamp: Optional[str], validity_minutes: int = 5) -> bool:
        """
        Vérifie si le cache est encore valide.
        """
        if not timestamp:
            return False
        
        try:
            cache_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            return datetime.now() - cache_time < timedelta(minutes=validity_minutes)
        except:
            return False
    
    def _get_default_context(self, agent_name: str, project_id: str) -> Dict[str, Any]:
        """
        Retourne un contexte par défaut en cas d'erreur.
        """
        return {
            'agent_name': agent_name,
            'project_id': project_id,
            'agent_memory': {"actions": [], "learnings": [], "decisions": []},
            'agent_config': self._get_default_agent_config(agent_name),
            'project_context': self._get_default_project_context(project_id),
            'agent_state': {
                'current_focus': 'Initializing',
                'last_activity': datetime.now().isoformat(),
                'performance_metrics': {
                    'total_tasks': 0.0,
                    'success_rate': 1.0,
                    'avg_execution_time': 0.0
                }
            },
            'relevant_files': [],
            'interdependencies': [],
            'timestamp': datetime.now().isoformat()
        }
    
    def _get_default_project_context(self, project_id: str) -> Dict[str, Any]:
        """
        Retourne un contexte de projet par défaut.
        """
        return {
            'project_metadata': {
                'id': project_id,
                'name': f'Project_{project_id[:8]}',
                'description': 'No description available',
                'project_type': 'unknown',
                'status': 'active',
                'tech_stack': [],
                'created_at': datetime.now().isoformat(),
                'updated_at': datetime.now().isoformat(),
                'completion_percentage': 0.0,
                'current_phase': 'development',
                'file_structure': {},
                'agents_involved': []
            },
            'file_snapshots': {},
            'recent_changes': [],
            'dependencies': []
        }
    
    def _get_default_agent_config(self, agent_name: str) -> Dict[str, Any]:
        """
        Retourne une configuration d'agent par défaut.
        """
        # Extract agent type from name if possible
        agent_type = 'developer'  # default
        if 'architect' in agent_name.lower():
            agent_type = 'architect'
        elif 'tester' in agent_name.lower():
            agent_type = 'tester'
        elif 'coordinator' in agent_name.lower():
            agent_type = 'coordinator'
        elif 'reviewer' in agent_name.lower():
            agent_type = 'reviewer'
        
        return {
            'name': agent_name,
            'agent_type': agent_type,
            'specialization': agent_type.title(),
            'capabilities': ['analysis', 'development', 'testing'],
            'system_message': f"You are a {agent_type} agent named {agent_name}.",
            'llm_config': {'model': 'gpt-4', 'temperature': 0.7},
            'max_consecutive_auto_reply': 10,
            'human_input_mode': 'NEVER',
            'code_execution_config': False
        }


    
    def get_enriched_context(
        self,
        agent_name: str,
        project_id: str,
        task_description: str,
        base_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get enriched context with synchronized parameters"""
        
        # Copier le contexte de base pour éviter les mutations
        enriched_context = base_context.copy()
        
        # Ajouter les informations du projet
        project_info = self.project_context_manager.get_context(project_id)
        if project_info:
            enriched_context['project_info'] = project_info
        
        # Récupérer les mémoires pertinentes avec les bons paramètres
        relevant_memories = self.memory_system.search_memories(
            project_id=project_id,
            agent_name=agent_name,
            query=task_description,
            memory_type=None,  # Tous les types
            limit=10
        )
        
        # Ajouter les mémoires au contexte
        enriched_context['relevant_memories'] = relevant_memories
        
        # Ajouter les fichiers pertinents
        relevant_files = self._get_relevant_files(project_id, task_description)
        enriched_context['relevant_files'] = relevant_files
        
        # Ajouter les dépendances
        if self.dependency_tracker:
            dependencies = self.dependency_tracker.get_dependencies(project_id)
            enriched_context['dependencies'] = dependencies
        
        # Ajouter les métriques de l'agent
        agent_memory = self._get_agent_memory(agent_name, project_id)
        if agent_memory:
            enriched_context['agent_memory'] = agent_memory
        
        return enriched_context


    

    
   
    
    
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extrait les mots-clés d'un texte"""
        # Mots à ignorer
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were'}
        
        # Extraire les mots
        words = re.findall(r'\b\w+\b', text.lower())
        
        # Filtrer les mots-clés
        keywords = []
        for word in words:
            if len(word) > 3 and word not in stop_words:
                keywords.append(word)
        
        # Ajouter des patterns spécifiques (classes, fonctions, etc.)
        class_pattern = r'\b([A-Z][a-zA-Z]+)\b'
        classes = re.findall(class_pattern, text)
        keywords.extend([c.lower() for c in classes])
        
        return list(set(keywords))[:10]  # Limiter à 10 mots-clés uniques

    def _get_recently_modified_files(self, project_id: str) -> List[str]:
        """Récupère les fichiers récemment modifiés"""
        recent_files = []
        
        try:
            # Récupérer depuis la mémoire les fichiers modifiés récemment
            recent_memories = self.memory_system.search_memories(
                project_id=project_id,
                memory_type="file_modification",
                limit=10
            )
            
            for memory in recent_memories:
                if 'file_path' in memory.get('content', {}):
                    recent_files.append(memory['content']['file_path'])
                    
        except Exception as e:
            self.logger.error(f"Erreur lors de la récupération des fichiers récents: {e}")
        
        return recent_files
    def save_task_result(self, agent_name: str, project_id: str, task_description: str, 
                    result: Dict[str, Any], execution_time: float):
        """Sauvegarde le résultat d'une tâche avec contexte fichier"""
        try:
            # Créer une entrée mémoire enrichie
            memory_entry = {
                'id': f"{agent_name}_{project_id}_{datetime.now().timestamp()}",
                'agent_name': agent_name,
                'project_id': project_id,
                'memory_type': 'task_result',
                'content': {
                    'task_description': task_description,
                    'result': result,
                    'execution_time': execution_time,
                    'timestamp': datetime.now().isoformat()
                },
                'relevance_score': self._calculate_relevance_score(result),
                'created_at': datetime.now().isoformat(),
                'last_accessed': datetime.now().isoformat(),
                'access_count': 1,
                'tags': self._extract_tags_from_result(result)
            }
            
            # Sauvegarder les modifications de fichiers si présentes
            if 'file_modifications' in result:
                for modification in result['file_modifications']:
                    self._save_file_modification_memory(agent_name, project_id, modification)
            
            # Sauvegarder en base de données
            self.db_manager.save_memory_entry(memory_entry)
            
            # Mettre à jour la mémoire de l'agent
            self._update_agent_memory(agent_name, project_id, task_description, result)
            
            # Mettre à jour les snapshots si nécessaire
            if self._should_create_snapshot(result):
                self.snapshot_manager.create_snapshot(
                    project_path=f"./projects/{project_id}",
                    project_id=project_id,
                    description=f"After task: {task_description[:50]}..."
                )
            
        except Exception as e:
            self.logger.error(f"Erreur lors de la sauvegarde du résultat: {e}")

    def _save_file_modification_memory(self, agent_name: str, project_id: str, modification: Dict[str, Any]):
        """Sauvegarde une modification de fichier en mémoire"""
        file_memory = {
            'id': f"file_mod_{project_id}_{modification['file_path']}_{datetime.now().timestamp()}",
            'agent_name': agent_name,
            'project_id': project_id,
            'memory_type': 'file_modification',
            'content': modification,
            'relevance_score': 0.8,  # Les modifications de fichiers sont importantes
            'created_at': datetime.now().isoformat(),
            'last_accessed': datetime.now().isoformat(),
            'access_count': 1,
            'tags': ['file_modification', modification.get('type', 'unknown')]
        }
        
        self.db_manager.save_memory_entry(file_memory)
        
        # Mettre à jour le contexte du fichier si disponible
        if self.file_context_manager and modification.get('file_path'):
            self.file_context_manager.track_file_changes(
                modification['file_path'],
                author=agent_name,
                commit_id=modification.get('commit_id', '')
            )

    def _calculate_relevance_score(self, result: Dict[str, Any]) -> float:
        """Calcule le score de pertinence d'un résultat"""
        score = 0.5  # Score de base
        
        # Augmenter le score pour les résultats importants
        if result.get('success', False):
            score += 0.2
        
        if result.get('critical_issues', 0) > 0:
            score += 0.3
        
        if result.get('files_generated', {}):
            score += 0.1 * min(len(result['files_generated']), 3)
        
        if result.get('task_type') in ['architecture_design', 'security_review']:
            score += 0.2
        
        return min(score, 1.0)

    def _extract_tags_from_result(self, result: Dict[str, Any]) -> List[str]:
        """Extrait des tags pertinents d'un résultat"""
        tags = []
        
        # Tags basés sur le type de tâche
        task_type = result.get('task_type', '')
        if task_type:
            tags.append(task_type)
        
        # Tags basés sur le langage
        language = result.get('language', '')
        if language:
            tags.append(language)
        
        # Tags basés sur les fichiers
        for file_path in result.get('files_generated', {}).keys():
            ext = os.path.splitext(file_path)[1]
            if ext:
                tags.append(f"file{ext}")
        
        # Tags basés sur les problèmes
        if result.get('critical_issues', 0) > 0:
            tags.append('critical')
        
        if result.get('security_vulnerabilities'):
            tags.append('security')
        
        return list(set(tags))

    def _should_create_snapshot(self, result: Dict[str, Any]) -> bool:
        """Détermine si un snapshot doit être créé"""
        # Créer un snapshot pour les changements importants
        if result.get('files_generated') and len(result['files_generated']) > 3:
            return True
        
        if result.get('task_type') in ['architecture_design', 'major_refactoring']:
            return True
        
        if result.get('critical_changes', False):
            return True
        
        return False

    def _update_agent_memory(self, agent_name: str, project_id: str, task_description: str, result: Dict[str, Any]):
        """Met à jour la mémoire spécifique de l'agent"""
        agent_key = f"{agent_name}_{project_id}"
        
        if agent_key not in self.agent_memories:
            self.agent_memories[agent_key] = AgentMemory(
                agent_name=agent_name,
                project_id=project_id,
                specialization=result.get('task_type', 'general'),
                performance_metrics={
                    'total_tasks': 0,
                    'successful_tasks': 0,
                    'failed_tasks': 0,
                    'avg_execution_time': 0.0,
                    'success_rate': 1.0
                }
            )
        
        memory = self.agent_memories[agent_key]
        
        # Mettre à jour les métriques
        memory.performance_metrics['total_tasks'] += 1
        if result.get('success', False):
            memory.performance_metrics['successful_tasks'] += 1
        else:
            memory.performance_metrics['failed_tasks'] += 1
        
        # Mettre à jour le taux de succès
        total = memory.performance_metrics['total_tasks']
        memory.performance_metrics['success_rate'] = memory.performance_metrics['successful_tasks'] / total
        
        # Mettre à jour le focus actuel
        memory.current_focus = task_description
        memory.last_updated = datetime.now()
        
        # Ajouter à l'historique des tâches
        memory.task_history.append({
            'task': task_description,
            'result_summary': self._summarize_result(result),
            'timestamp': datetime.now().isoformat()
        })
        
        # Garder seulement les 50 dernières tâches
        if len(memory.task_history) > 50:
            memory.task_history = memory.task_history[-50:]

    def _summarize_result(self, result: Dict[str, Any]) -> str:
        """Crée un résumé concis d'un résultat"""
        summary_parts = []
        
        if result.get('task_type'):
            summary_parts.append(f"Type: {result['task_type']}")
        
        if result.get('files_generated'):
            summary_parts.append(f"Files created: {len(result['files_generated'])}")
        
        if result.get('issues_found'):
            summary_parts.append(f"Issues: {result['issues_found']}")
        
        if result.get('success') is False:
            summary_parts.append("Status: Failed")
        
        return " | ".join(summary_parts) if summary_parts else "Task completed"