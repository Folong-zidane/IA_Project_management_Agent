import os
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional, TYPE_CHECKING
from pathlib import Path
from dataclasses import asdict
import logging

from persistence.database import DatabaseManager
from persistence.models import Project, ProjectStatus,Context
from context.project_context import ProjectContextManager
from context.snapshot_manager import SnapshotManager
from monitoring.performance_monitor import PerformanceMonitor
from context.project_context import ProjectPhase 

# Garde d'importation pour éviter les imports circulaires
if TYPE_CHECKING:
    from agents.factory import AgentFactory
    from agents.registry import AgentRegistry
    from agents.base_agent import BaseAgent
    from context.file_context import FileContextManager
    from agents.specialized_agents import BaseSpecializedAgent
    from pathlib import Path
logger = logging.getLogger(__name__)

class ProjectManager:
    """Gestionnaire principal des projets"""
    
    def __init__(self, 
                 db_manager: DatabaseManager,
                 agent_factory: 'AgentFactory',
                 agent_registry: 'AgentRegistry',
                 project_context: ProjectContextManager,
                 snapshot_manager: SnapshotManager,
                 performance_monitor: PerformanceMonitor,
                 file_context_manager: Optional['FileContextManager'] = None,
                 config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.db_manager = db_manager
        self.agent_factory = agent_factory
        self.agent_registry = agent_registry
        self.project_context = project_context
        self.snapshot_manager = snapshot_manager
        self.performance_monitor = performance_monitor
        self.file_context_manager = file_context_manager
        
        self.active_projects: Dict[str, Dict[str, Any]] = {}
        self.logger = logging.getLogger(__name__)

    def create_project(self, name: str, description: str, project_type: str,
                   tech_stack: List[str], requirements: Optional[Dict[str, Any]] = None,
                   user_inputs: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        Crée un nouveau projet, son contexte initial et ses agents dans une seule transaction atomique.
        """
        project_id = str(uuid.uuid4())
        project_dict_for_cache = {}  # Variable pour stocker le dictionnaire en toute sécurité

        try:
            # --- DÉBUT DE LA TRANSACTION UNIQUE ---
            with self.db_manager.session_scope() as session:
                # 1. Créer et ajouter l'objet Projet à la session
                project_obj = Project(
                    id=project_id, name=name, description=description, project_type=project_type,
                    status=ProjectStatus.CREATED, created_at=datetime.now(), updated_at=datetime.now(),
                    tech_stack=tech_stack, requirements=requirements or {}, user_inputs=user_inputs or {},
                    current_phase=ProjectPhase.INITIALIZATION.value
                )
                session.add(project_obj)

                # 2. Créer les agents initiaux (en mémoire pour l'instant)
                initial_agent_types = self._determine_initial_agents(project_type, tech_stack)
                created_agents: List['BaseSpecializedAgent'] = []
                agent_names = []
                for agent_type_str in initial_agent_types:
                    agent = self.agent_factory.create_agent(agent_type=agent_type_str, project_id=project_id)
                    created_agents.append(agent)
                    agent_names.append(agent.name)

                # 3. Mettre à jour la liste des agents dans l'objet Projet
                project_obj.agents_involved = agent_names
                
                # 4. Créer et ajouter l'objet Contexte initial
                # Cet appel à to_dict() fonctionne car project_obj est "vivant" dans la session
                initial_context_data = {
                    'metadata': project_obj.to_dict(),
                    'phase': ProjectPhase.INITIALIZATION.value,
                    'architecture': {'patterns': [], 'components': {}, 'decisions': [], 'constraints': []},
                    'quality': {'standards': [], 'tools': [], 'metrics_targets': {}},
                    'timeline': {'milestones': [], 'phases_history': [{'phase': ProjectPhase.INITIALIZATION.value, 'started_at': datetime.now().isoformat()}]}
                }
                context_obj = Context(
                    id=f"project_main_{project_id}", project_id=project_id,
                    context_type="project_main", name=name, data=initial_context_data,
                    created_at=datetime.now(), updated_at=datetime.now()
                )
                session.add(context_obj)
                
                # --- MODIFICATION CLÉ ---
                # 5. Avant de fermer la session, on prépare le dictionnaire pour le cache.
                # On s'assure que toutes les modifications (comme agents_involved) sont bien prises en compte
                session.flush() # S'assure que les objets sont synchronisés avec la session
                project_dict_for_cache = project_obj.to_dict()

            # --- FIN DE LA TRANSACTION UNIQUE, LA SESSION EST MAINTENANT FERMÉE ---

            # 6. Enregistrer les agents maintenant que la transaction a réussi
            for agent in created_agents:
                self.agent_registry.register_agent(agent)

            # 7. Créer le répertoire physique et le snapshot initial
            project_path = f"./projects/{name}"
            Path(project_path).mkdir(parents=True, exist_ok=True)
            self.snapshot_manager.create_snapshot(
                project_path=project_path,
                project_id=project_id,
                description="Initial Snapshot"
            )

            # 8. Mettre à jour le cache local en utilisant le dictionnaire préparé
            self.active_projects[project_id] = project_dict_for_cache

            print(f"✅ Projet '{name}' créé avec l'ID: {project_id}")
            return project_id

        except Exception as e:
            print(f"❌ Échec de la création du projet : {e}")
            import traceback
            traceback.print_exc()
            return None
        
    def delete_project(self, project_id: str) -> bool:
        """Supprime un projet."""
        try:
            # Supprimer de la base de données
            with self.db_manager.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project:
                    session.delete(project)
            
            # Supprimer du cache local
            if project_id in self.active_projects:
                del self.active_projects[project_id]
            
            # Nettoyer le contexte
            self.project_context.clear_context(project_id)
            
            print(f"✅ Projet {project_id} supprimé")
            return True
            
        except Exception as e:
            print(f"❌ Erreur lors de la suppression du projet: {e}")
            return False

    def pause_project(self, project_id: str) -> bool:
        """Met en pause un projet"""
        try:
            project_dict = self.get_project(project_id)
            if not project_dict:
                return False
            
            # Mettre à jour le statut
            with self.db_manager.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project:
                    project.status = ProjectStatus.PAUSED
                    project.updated_at = datetime.now()
            
            # Nettoyer le cache
            self.project_context.clear_context(project_id)
            if project_id in self.active_projects:
                del self.active_projects[project_id]
            
            print(f"⏸️ Projet '{project_dict['name']}' mis en pause")
            return True
            
        except Exception as e:
            print(f"❌ Erreur lors de la mise en pause: {e}")
            return False
    
    def resume_project(self, project_id: str) -> bool:
        """Reprend un projet en pause"""
        try:
            project_dict = self.load_project(project_id)
            if not project_dict:
                return False
            
            # Mettre à jour le statut
            with self.db_manager.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project:
                    project.status = ProjectStatus.ACTIVE
                    project.updated_at = datetime.now()
            
            print(f"▶️ Projet '{project_dict['name']}' repris")
            return True
            
        except Exception as e:
            print(f"❌ Erreur lors de la reprise: {e}")
            return False
    
    def execute_task(self, project_id: str, task_description: str) -> Dict[str, Any]:
        """Exécute une tâche sur un projet avec timeout et gestion d'erreur améliorée"""
        project_dict = self.get_project(project_id)
        if not project_dict:
            return {"error": "Projet non trouvé"}
        
        task_id = str(uuid.uuid4())
        operation_id = self.performance_monitor.start_operation(f"task_{task_id}")
        
        print(f"🚀 Démarrage de l'exécution de la tâche: {task_description}")
        
        try:
            project_type_str = project_dict.get('project_type', 'general')
            required_agents = self._determine_required_agents(task_description, project_type_str)
            
            print(f"📋 Agents requis: {required_agents}")
            
            # Créer les agents manquants
            for agent_type in required_agents:
                if not self.agent_registry.get_agents_by_type(project_id, agent_type):
                    print(f"🤖 Création d'un agent {agent_type}...")
                    agent = self.agent_factory.create_agent(agent_type=agent_type, project_id=project_id)
                    self.agent_registry.register_agent(agent)
                    if agent.agent_id not in project_dict.get('agents_involved', []):
                        project_dict.setdefault('agents_involved', []).append(agent.agent_id)
            
            # Exécuter avec feedback
            result = self._execute_task_with_agents_improved(project_id, task_description, required_agents)
            
            # Mettre à jour le projet
            with self.db_manager.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project:
                    project.updated_at = datetime.now()
                    if result.get('completion_delta'):
                        current_completion = project.completion_percentage or 0
                        project.completion_percentage = min(100.0, current_completion + result['completion_delta'])
            
            self.performance_monitor.end_operation(operation_id, success=True)
            print(f"✅ Tâche terminée avec succès")
            return result
            
        except Exception as e:
            self.performance_monitor.end_operation(operation_id, success=False, error_message=str(e))
            print(f"❌ Erreur lors de l'exécution: {str(e)}")
            return {"error": str(e)}

    def _execute_task_with_agents_improved(self, project_id: str, task_description: str, agent_types: List[str]) -> Dict[str, Any]:
        """Exécute une tâche avec les agents spécifiés et gère leurs résultats."""
        agents: List['BaseSpecializedAgent'] = []
        
        # Récupérer les agents disponibles
        for agent_type in agent_types:
            available_agents = self.agent_registry.get_agents_by_type(project_id, agent_type)
            if available_agents:
                agents.append(available_agents[0])
                print(f"👤 Agent {available_agents[0].name} assigné")
        
        if not agents: 
            return {"error": "Aucun agent disponible pour cette tâche"}
        
        results = []
        total_agents = len(agents)
        
        for i, agent in enumerate(agents, 1):
            try:
                print(f"🔄 Agent {agent.name} ({i}/{total_agents}) en cours...")
                
                # Récupérer le contexte pour cet agent
                context = self.project_context.get_context_for_agent(project_id, agent.agent_type)
                
                # Exécuter la tâche avec l'agent
                result = agent.execute_task(task_description, context=context)
                
                # --- LOGIQUE DE CRÉATION DE FICHIERS ---
                # Après l'exécution de l'agent, vérifiez s'il a généré des fichiers
                if result.get("success") and "files_generated" in result:
                    self.logger.info(f"L'agent {agent.name} a généré {len(result['files_generated'])} fichiers. Création physique en cours...")
                    project_dict = self.get_project(project_id) # Utilise self.get_project
                    if project_dict:
                        project_name = project_dict.get('name')
                        project_base_path = Path(f"./projects/{project_name}")
                        
                        for file_path, content in result["files_generated"].items():
                            try:
                                full_path = project_base_path / file_path
                                full_path.parent.mkdir(parents=True, exist_ok=True)
                                with open(full_path, 'w', encoding='utf-8') as f:
                                    f.write(content)
                                self.logger.info(f"Fichier créé : {full_path}")
                            except Exception as e:
                                self.logger.error(f"Impossible de créer le fichier {file_path}: {e}")
                
                results.append({
                    "agent": agent.name,
                    "agent_type": agent.agent_type,
                    "result": result,
                    "success": result.get("success", True)
                })
                
                print(f"✅ Agent {agent.name} terminé")
                
            except Exception as e:
                print(f"❌ Agent {agent.name} a échoué: {str(e)}")
                results.append({
                    "agent": agent.name, "agent_type": agent.agent_type,
                    "error": str(e), "success": False
                })
        
        # ... (le reste de la méthode pour calculer le résultat global)
        successful_agents = sum(1 for r in results if r.get("success", False))
        success_rate = successful_agents / total_agents if total_agents > 0 else 0
        
        return {
            "task": task_description,
            "agents_results": results,
            "completion_delta": 5.0 * success_rate,
            "status": "completed" if success_rate > 0.5 else "partial",
            "success_rate": success_rate,
            "total_agents": total_agents,
            "successful_agents": successful_agents
        }

    def load_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Charge un projet existant depuis la base de données."""
        if project_id in self.active_projects:
            return self.active_projects[project_id]
        
        # Charger depuis la base de données
        project_dict = self.db_manager.get_project(project_id)
        if not project_dict:
            return None
        
        # Charger le contexte
        self.project_context.load_context(project_id)
        
        # Vérifier les snapshots
        latest_snapshot = self.snapshot_manager.get_latest_snapshot(project_id)
        if latest_snapshot:
            print(f"📸 Snapshot {latest_snapshot['id']} trouvé.")
        
        self.active_projects[project_id] = project_dict
        print(f"📂 Projet '{project_dict['name']}' chargé")
        return project_dict

    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Récupère un projet par son ID."""
        if project_id in self.active_projects:
            return self.active_projects[project_id]
        return self.db_manager.get_project(project_id)

    def list_projects(self) -> List[Dict[str, Any]]:
        """Liste tous les projets."""
        return self.db_manager.list_projects()
    
    def get_project_status(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Récupère le statut détaillé d'un projet"""
        project_dict = self.get_project(project_id)
        if not project_dict:
            return None
        
        # Récupérer les agents actifs
        active_agents = self.agent_registry.list_agents(project_id)
        
        # Récupérer le contexte
        context = self.project_context.get_context(project_id)
        context_summary = self._summarize_context(context)
        
        return {
            "project": project_dict,
            "active_agents": len(active_agents),
            "agents_details": [{"name": agent.name, "type": agent.agent_type} for agent in active_agents],
            "context_summary": context_summary,
            "last_activity": project_dict.get('updated_at', 'Unknown')
        }
    
    def update_project_metadata(self, project_id: str, metadata: Dict[str, Any]) -> bool:
        """Met à jour les métadonnées d'un projet"""
        try:
            with self.db_manager.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project:
                    current_metadata = project.project_metadata or {}
                    current_metadata.update(metadata)
                    project.project_metadata = current_metadata
                    project.updated_at = datetime.now()
                    return True
            return False
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour des métadonnées: {e}")
            return False

    def update_project_phase(self, project_id: str, new_phase: str) -> bool:
        """Met à jour la phase actuelle du projet"""
        try:
            with self.db_manager.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project:
                    project.current_phase = new_phase
                    project.updated_at = datetime.now()
                    print(f"📋 Phase du projet mise à jour: {new_phase}")
                    return True
            return False
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour de la phase: {e}")
            return False

    def add_project_dependency(self, project_id: str, dependency: Dict[str, Any]) -> bool:
        """Ajoute une dépendance au projet"""
        try:
            with self.db_manager.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project:
                    current_deps = project.dependencies or []
                    current_deps.append(dependency)
                    project.dependencies = current_deps
                    project.updated_at = datetime.now()
                    return True
            return False
        except Exception as e:
            logger.error(f"Erreur lors de l'ajout de dépendance: {e}")
            return False

    def update_file_structure(self, project_id: str, file_structure: Dict[str, Any]) -> bool:
        """Met à jour la structure de fichiers du projet"""
        try:
            with self.db_manager.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project:
                    project.file_structure = file_structure
                    project.updated_at = datetime.now()
                    return True
            return False
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour de la structure: {e}")
            return False

    def get_project_metrics(self, project_id: str) -> Dict[str, Any]:
        """Récupère les métriques du projet"""
        project_dict = self.get_project(project_id)
        if not project_dict:
            return {}

        # Calculer les métriques
        agents = self.agent_registry.list_agents(project_id)
        context = self.project_context.get_context(project_id)
        
        return {
            "completion_percentage": project_dict.get('completion_percentage', 0),
            "total_agents": len(agents),
            "active_agents": len([a for a in agents if hasattr(a, 'is_active') and a.is_active]),
            "files_count": len(context.get('files', {}) if context else {}),
            "dependencies_count": len(project_dict.get('dependencies', [])),
            "current_phase": project_dict.get('current_phase', 'Unknown'),
            "created_at": project_dict.get('created_at'),
            "last_updated": project_dict.get('updated_at'),
            "tech_stack": project_dict.get('tech_stack', [])
        }

    def archive_project(self, project_id: str) -> bool:
        """Archive un projet (le marque comme archivé sans le supprimer)"""
        try:
            with self.db_manager.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project:
                    project.status = ProjectStatus.ARCHIVED
                    project.updated_at = datetime.now()
                    
                    # Nettoyer le cache
                    if project_id in self.active_projects:
                        del self.active_projects[project_id]
                    
                    print(f"📦 Projet {project.name} archivé")
                    return True
            return False
        except Exception as e:
            logger.error(f"Erreur lors de l'archivage: {e}")
            return False

    def restore_project(self, project_id: str) -> bool:
        """Restaure un projet archivé"""
        try:
            with self.db_manager.session_scope() as session:
                project = session.query(Project).filter(Project.id == project_id).first()
                if project and project.status == ProjectStatus.ARCHIVED:
                    project.status = ProjectStatus.ACTIVE
                    project.updated_at = datetime.now()
                    print(f"🔄 Projet {project.name} restauré")
                    return True
            return False
        except Exception as e:
            logger.error(f"Erreur lors de la restauration: {e}")
            return False
    
    def _determine_initial_agents(self, project_type: str, tech_stack: List[str]) -> List[str]:
        """Détermine les agents initiaux nécessaires"""
        agents = {"coordinator"}
        
        if project_type in ["web_application", "web_app", "mobile_app", "api_service"]:
            agents.update(["architect", "developer", "tester"])
        elif project_type == "data_pipeline":
            agents.update(["architect", "analyzer"])
        elif project_type == "api":
            agents.update(["architect", "developer"])
        elif project_type == "desktop_app":
            agents.update(["architect", "developer"])
        
        # Ajouter des agents selon la stack technique
        if any(tech.lower() in ["react", "vue", "angular", "frontend"] for tech in tech_stack):
            agents.add("developer")
        if any(tech.lower() in ["python", "java", "node", "backend"] for tech in tech_stack):
            agents.add("developer")
        if any(tech.lower() in ["database", "sql", "mongodb"] for tech in tech_stack):
            agents.add("architect")
        
        return list(agents)
    
    def _determine_required_agents(self, task_description: str, project_type: str) -> List[str]:
        """Détermine les agents nécessaires pour une tâche"""
        task_lower = task_description.lower()
        agents = set()
        
        # Analyse des mots-clés dans la description
        if any(word in task_lower for word in ["api", "endpoint", "backend", "database", "server"]):
            agents.update(["architect", "developer"])
        elif any(word in task_lower for word in ["ui", "interface", "frontend", "design", "component"]):
            agents.update(["developer"])
        elif any(word in task_lower for word in ["test", "validation", "qa", "quality"]):
            agents.add("tester")
        elif any(word in task_lower for word in ["review", "analyze", "check", "audit"]):
            agents.add("reviewer")
        elif any(word in task_lower for word in ["structure", "architecture", "design", "pattern"]):
            agents.update(["architect", "developer"])
        elif any(word in task_lower for word in ["deploy", "deployment", "production"]):
            agents.update(["architect", "developer"])
        elif any(word in task_lower for word in ["documentation", "doc", "readme"]):
            agents.add("reviewer")
        else:
            # Tâche générale - utiliser coordinateur et développeur
            agents.update(["coordinator", "developer"])
        
        return list(agents)
    
    def _summarize_context(self, context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Résume le contexte pour l'affichage"""
        if not context: 
            return {
                "files_count": 0,
                "dependencies_count": 0,
                "last_update": "Never",
                "current_phase": "Unknown"
            }
        
        return {
            "files_count": len(context.get("files", {})),
            "dependencies_count": len(context.get("dependencies", {})),
            "last_update": context.get("last_update", "Unknown"),
            "current_phase": context.get("current_phase", "Unknown")
        }
    
    def _analyze_project_files(self, project_id: str, project_path: str):
        """Analyse tous les fichiers d'un projet"""
        if not self.file_context_manager:
            logger.warning("FileContextManager non disponible pour l'analyse des fichiers")
            return
            
        try:
            code_extensions = {
                '.js', '.jsx', '.ts', '.tsx', '.vue', '.py', '.java', '.kt', 
                '.swift', '.dart', '.c', '.cpp', '.cc', '.cxx', '.h', '.hpp', 
                '.cs', '.php', '.rb', '.go', '.rs', '.scala', '.r', '.R', 
                '.m', '.pl', '.sh', '.bash', '.zsh', '.fish', '.ps1', '.bat', 
                '.cmd', '.sql', '.html', '.htm', '.css', '.scss', '.sass', 
                '.less', '.styl', '.xml', '.xsl', '.xslt', '.json', '.yaml', '.yml'
            }
            
            analyzed_files = 0
            
            for root, dirs, files in os.walk(project_path):
                # Ignorer certains répertoires
                dirs[:] = [d for d in dirs if d not in [
                    '.git', 'node_modules', '__pycache__', '.venv', 'venv', 
                    'env', '.env', 'dist', 'build', 'target', '.idea', '.vscode'
                ]]
                
                for file in files:
                    file_path = os.path.join(root, file)
                    file_ext = os.path.splitext(file)[1].lower()
                    
                    # Analyser seulement les fichiers de code
                    if file_ext in code_extensions:
                        try:
                            self.file_context_manager.analyze_file(file_path, project_id)
                            analyzed_files += 1
                        except Exception as file_error:
                            logger.warning(f"Erreur lors de l'analyse du fichier {file_path}: {file_error}")
            
            logger.info(f"Analyse terminée: {analyzed_files} fichiers analysés pour le projet {project_id}")
                        
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse des fichiers du projet: {e}")

    def cleanup_inactive_projects(self, days_threshold: int = 30) -> int:
        """Nettoie les projets inactifs depuis X jours"""
        try:
            from datetime import timedelta
            threshold_date = datetime.now() - timedelta(days=days_threshold)
            
            with self.db_manager.session_scope() as session:
                inactive_projects = session.query(Project).filter(
                    Project.updated_at < threshold_date,
                    Project.status != ProjectStatus.ARCHIVED
                ).all()
                
                cleaned_count = 0
                for project in inactive_projects:
                    # Nettoyer le cache
                    if project.id in self.active_projects:
                        del self.active_projects[project.id]
                    
                    # Nettoyer le contexte
                    self.project_context.clear_context(project.id)
                    cleaned_count += 1
                
                logger.info(f"Nettoyage terminé: {cleaned_count} projets inactifs nettoyés")
                return cleaned_count
                
        except Exception as e:
            logger.error(f"Erreur lors du nettoyage: {e}")
            return 0

    def export_project_data(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Exporte toutes les données d'un projet"""
        try:
            project_dict = self.get_project(project_id)
            if not project_dict:
                return None
            
            # Récupérer les données complètes
            agents = self.agent_registry.list_agents(project_id)
            context = self.project_context.get_context(project_id)
            snapshots = self.snapshot_manager.list_snapshots(project_id)
            
            export_data = {
                "project": project_dict,
                "agents": [{"name": a.name, "type": a.agent_type, "id": a.agent_id} for a in agents],
                "context": context,
                "snapshots": snapshots,
                "metrics": self.get_project_metrics(project_id),
                "exported_at": datetime.now().isoformat()
            }
            
            return export_data
            
        except Exception as e:
            logger.error(f"Erreur lors de l'export: {e}")
            return None
