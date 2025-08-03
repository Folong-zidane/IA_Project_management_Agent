"""
Registre des agents actifs avec gestion du cycle de vie
"""
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, TYPE_CHECKING
import threading
from collections import defaultdict
from dataclasses import asdict

import uuid
# --- DÉBUT DE LA CORRECTION : Garde d'importation ---
if TYPE_CHECKING:
    from agents.base_agent import BaseAgent
# --- FIN DE LA CORRECTION ---
from core.context_manager import ContextManager
from core.models import AgentStatus, AgentConfiguration
from core.models import AgentStatus
from persistence.database import DatabaseManager

if TYPE_CHECKING:
    # Importer les classes d'agents spécialisés est plus sûr que BaseAgent
    # car cela donne à Pylance une meilleure compréhension des objets réels.
    from agents.specialized_agents import BaseSpecializedAgent as AgentObject
else:
    # À l'exécution, nous utilisons un alias générique pour éviter les problèmes.
    AgentObject = object

class AgentRegistry:
    """Registre des agents avec gestion du cycle de vie"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager: DatabaseManager = db_manager
        
        # Le reste des attributs est correct
        self.active_agents: Dict[str, Dict[str, AgentObject]] = defaultdict(dict)
        self.agents_by_type: Dict[str, Dict[str, List[AgentObject]]] = defaultdict(lambda: defaultdict(list))
        
        self.agent_metrics: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.RLock()
        self.max_idle_time = timedelta(hours=2)
        self.cleanup_interval = timedelta(minutes=30)
        self.last_cleanup = datetime.now()
        
    def register_agent(self, agent: AgentObject) -> bool:
        """Enregistre un agent dans le registre"""
        with self.lock:
            project_id = agent.project_id
            agent_id = agent.agent_id
            if not project_id or not agent_id:
                print("❌ Erreur: L'agent doit avoir un project_id et un agent_id pour être enregistré.")
                return False
            
            if agent_id in self.active_agents.get(project_id, {}):
                return False
            
            self.active_agents[project_id][agent_id] = agent
            self.agents_by_type[project_id][agent.agent_type].append(agent)

            self.agent_metrics[agent_id] = {
                "registered_at": datetime.now(),
                "last_activity": datetime.now(),
                "tasks_assigned": 0,
                "tasks_completed": 0,
                "avg_response_time": 0.0,
                "status_changes": []
            }
            
            self._save_agent_registration(agent)
            
            print(f"✅ Agent {agent.name} ({agent.agent_type}) enregistré pour le projet {project_id}")
            return True
    
    def unregister_agent(self, project_id: str, agent_id: str) -> bool:
        """Désenregistre un agent"""
        
        with self.lock:
            if project_id not in self.active_agents or agent_id not in self.active_agents[project_id]:
                return False
            
            agent = self.active_agents[project_id][agent_id]
            
            # Retirer des index
            del self.active_agents[project_id][agent_id]
            
            if agent.agent_type in self.agents_by_type[project_id]:
                self.agents_by_type[project_id][agent.agent_type] = [
                    a for a in self.agents_by_type[project_id][agent.agent_type] 
                    if a.agent_id != agent_id
                ]
            
            # Nettoyer les métriques
            if agent_id in self.agent_metrics:
                final_metrics = self.agent_metrics[agent_id]
                final_metrics["unregistered_at"] = datetime.now()
                self._save_agent_metrics(agent_id, final_metrics)
                del self.agent_metrics[agent_id]
            
            print(f"🗑️ Agent {agent.name} désenregistré")
            return True
    
    # --- CORRECTION DE TYPE HINT ---
    def get_agent(self, project_id: str, agent_id: str) -> Optional['AgentObject']:
        """Récupère un agent par son ID"""
        with self.lock:
            return self.active_agents.get(project_id, {}).get(agent_id)
    
    # --- CORRECTION DE TYPE HINT ---
    def get_agent_by_name(self, project_id: str, name: str) -> Optional['AgentObject']:
        """Récupère un agent par son nom"""
        with self.lock:
            for agent in self.active_agents.get(project_id, {}).values():
                if agent.name == name:
                    return agent
            return None
    
    # --- CORRECTION DE TYPE HINT ---
    def get_agents_by_type(self, project_id: str, agent_type: str) -> List['AgentObject']:
        """Récupère tous les agents d'un type donné"""
        with self.lock:
            return self.agents_by_type[project_id][agent_type].copy()
    
    # --- CORRECTION DE TYPE HINT ---
    def get_project_agents(self, project_id: str) -> List['AgentObject']:
        """Récupère tous les agents d'un projet"""
        with self.lock:
            return list(self.active_agents.get(project_id, {}).values())
    
    # --- CORRECTION DE TYPE HINT ---
    def get_available_agents(self, project_id: str, agent_type: str = " ") -> List['AgentObject']:
        """Récupère les agents disponibles (non occupés)"""
        with self.lock:
            available = []
            agents_to_check = (self.agents_by_type[project_id][agent_type] if agent_type 
                             else self.get_project_agents(project_id))
            for agent in agents_to_check:
                if agent.status == AgentStatus.IDLE:
                    available.append(agent)
            return available
    
    def assign_task(self, project_id: str, agent_id: str, task: str) -> bool:
        """Assigne une tâche à un agent"""
        
        with self.lock:
            agent = self.get_agent(project_id, agent_id)
            if not agent or agent.status != AgentStatus.IDLE:
                return False
            
            # Mettre à jour les métriques
            if agent_id in self.agent_metrics:
                self.agent_metrics[agent_id]["tasks_assigned"] += 1
                self.agent_metrics[agent_id]["last_activity"] = datetime.now()
            
            return True
    
    def update_agent_status(self, project_id: str, agent_id: str, 
                          new_status: AgentStatus, details: str = "") -> None:
        """Met à jour le statut d'un agent"""
        
        with self.lock:
            agent = self.get_agent(project_id, agent_id)
            if not agent:
                return
            
            old_status = agent.status
            agent.status = new_status
            agent.last_active = datetime.now()
            
            # Enregistrer le changement
            if agent_id in self.agent_metrics:
                self.agent_metrics[agent_id]["status_changes"].append({
                    "timestamp": datetime.now().isoformat(),
                    "from": old_status.value,
                    "to": new_status.value,
                    "details": details
                })
                
                # Mettre à jour les tâches complétées
                if new_status == AgentStatus.IDLE and old_status == AgentStatus.WORKING:
                    self.agent_metrics[agent_id]["tasks_completed"] += 1
    
    def get_agent_load_balance(self, project_id: str) -> Dict[str, Any]:
        """Analyse la répartition de charge des agents"""
        
        with self.lock:
            agents = self.get_project_agents(project_id)
            
            if not agents:
                return {"total": 0, "by_status": {}, "by_type": {}}
            
            by_status = defaultdict(int)
            by_type = defaultdict(int)
            
            for agent in agents:
                by_status[agent.status.value] += 1
                by_type[agent.agent_type] += 1
            
            # Calculer les métriques de charge
            working_agents = by_status.get("working", 0)
            total_agents = len(agents)
            load_percentage = (working_agents / total_agents) * 100 if total_agents > 0 else 0
            
            return {
                "total": total_agents,
                "by_status": dict(by_status),
                "by_type": dict(by_type),
                "load_percentage": load_percentage,
                "available_capacity": total_agents - working_agents
            }
    
    def get_agent_performance_report(self, project_id: str) -> Dict[str, Any]:
        """Génère un rapport de performance des agents"""
        
        with self.lock:
            agents = self.get_project_agents(project_id)
            
            report = {
                "total_agents": len(agents),
                "performance_by_agent": {},
                "performance_by_type": defaultdict(list),
                "summary": {
                    "avg_response_time": 0.0,
                    "total_tasks_completed": 0,
                    "success_rate": 0.0
                }
            }
            
            total_response_time = 0.0
            total_tasks = 0
            successful_tasks = 0
            
            for agent in agents:
                agent_id = agent.agent_id
                metrics = self.agent_metrics.get(agent_id, {})
                perf_metrics = agent.performance_metrics
                
                agent_report = {
                    "name": agent.name,
                    "type": agent.agent_type,
                    "status": agent.status.value if agent.status else "unknown",
                    "tasks_completed": perf_metrics.get("tasks_completed", 0),
                    "tasks_failed": perf_metrics.get("tasks_failed", 0),
                    "avg_response_time": perf_metrics.get("avg_response_time", 0.0),
                    "uptime": self._calculate_uptime(metrics.get("registered_at"))
                }
                
                report["performance_by_agent"][agent_id] = agent_report
                report["performance_by_type"][agent.agent_type].append(agent_report)
                
                # Agrégation pour le résumé
                completed = perf_metrics.get("tasks_completed", 0)
                failed = perf_metrics.get("tasks_failed", 0)
                total_tasks += completed + failed
                successful_tasks += completed
                total_response_time += perf_metrics.get("avg_response_time", 0.0)
            
            # Calculer les moyennes
            if agents:
                report["summary"]["avg_response_time"] = total_response_time / len(agents)
            
            report["summary"]["total_tasks_completed"] = successful_tasks
            
            if total_tasks > 0:
                report["summary"]["success_rate"] = successful_tasks / total_tasks
            
            return report
    
    def cleanup_idle_agents(self) -> int:
        """Nettoie les agents inactifs"""
        
        with self.lock:
            now = datetime.now()
            
            if now - self.last_cleanup < self.cleanup_interval:
                return 0
            
            self.last_cleanup = now
            
            agents_to_remove = []
            
            # Identifier les agents inactifs
            for project_id, project_agents in self.active_agents.items():
                for agent_id, agent in project_agents.items():
                    if (agent.status == AgentStatus.IDLE and
                        now - agent.last_active > self.max_idle_time):
                        agents_to_remove.append((project_id, agent_id))
            
            # Supprimer les agents inactifs
            removed_count = 0
            for project_id, agent_id in agents_to_remove:
                if self.unregister_agent(project_id, agent_id):
                    removed_count += 1
            
            if removed_count > 0:
                print(f"🧹 {removed_count} agents inactifs supprimés")
            
            return removed_count
    
    def get_registry_statistics(self) -> Dict[str, Any]:
        """Récupère les statistiques du registre"""
        
        with self.lock:
            total_agents = sum(len(agents) for agents in self.active_agents.values())
            
            stats = {
                "total_agents": total_agents,
                "projects_with_agents": len(self.active_agents),
                "agents_by_project": {
                    project_id: len(agents) 
                    for project_id, agents in self.active_agents.items()
                },
                "agents_by_type": {},
                "last_cleanup": self.last_cleanup.isoformat() if self.last_cleanup else None
            }
            
            # Compter par type global
            for project_agents_by_type in self.agents_by_type.values():
                for agent_type, agents in project_agents_by_type.items():
                    if agent_type not in stats["agents_by_type"]:
                        stats["agents_by_type"][agent_type] = 0
                    stats["agents_by_type"][agent_type] += len(agents)
            
            return stats
    
    def _calculate_uptime(self, registered_at: Optional[datetime]) -> str:
        """Calcule le temps d'activité d'un agent"""
        
        if not registered_at:
            return "Unknown"
        
        uptime = datetime.now() - registered_at
        
        days = uptime.days
        hours, remainder = divmod(uptime.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        
        if days > 0:
            return f"{days}d {hours}h {minutes}m"
        elif hours > 0:
            return f"{hours}h {minutes}m"
        else:
            return f"{minutes}m"
    
    def _save_agent_registration(self, agent: AgentObject):
        """Sauvegarde l'enregistrement d'un agent de manière robuste."""
        
        # --- DÉBUT DE LA CORRECTION ---
        
        # 1. Convertir le dataclass de configuration en un dictionnaire simple.
        #    Cette étape est cruciale car json.dumps ne peut pas sérialiser l'objet directement.
        config_dict = asdict(agent.config)
        
        # 2. S'assurer que les énumérations sont converties en leur valeur de chaîne de caractères.
        config_dict['agent_type'] = agent.config.agent_type.value
        
        # 3. Construire le dictionnaire de données final en utilisant le dictionnaire converti.
        registration_data = {
            "agent_id": agent.agent_id,
            "name": agent.name,
            "agent_type": agent.agent_type,
            "project_id": agent.project_id,
            "registered_at": datetime.now(),
            "config": config_dict  # <-- UTILISER LE DICTIONNAIRE CORRIGÉ
        }
        
        # 4. Passer le dictionnaire propre à la base de données.
        self.db_manager.save_agent_registration(registration_data)
        
    def _save_agent_metrics(self, agent_id: str, metrics: Dict[str, Any]):
        """Sauvegarde les métriques d'un agent"""
        
        self.db_manager.save_agent_metrics(agent_id, metrics)


        # Ajoutez ces deux méthodes à la classe AgentRegistry

    def has_agent_type(self, project_id: str, agent_type: str) -> bool:
        """Vérifie si un agent d'un type donné existe pour un projet."""
        with self.lock:
            return any(
                agent.agent_type == agent_type
                for agent in self.active_agents.get(project_id, {}).values()
            )

    def deactivate_project_agents(self, project_id: str):
        """Met tous les agents d'un projet en statut OFFLINE."""
        with self.lock:
            agents = self.get_project_agents(project_id)
            for agent in agents:
                self.update_agent_status(project_id, agent.agent_id, AgentStatus.OFFLINE)
    
    # --- CORRECTION DE TYPE HINT ---
    def list_agents(self, project_id: Optional[str] = None, role: Optional[str] = None) -> List['BaseAgent']:
        """
        Liste les agents. Si project_id est fourni, filtre pour ce projet.
        Sinon, retourne tous les agents actifs.
        Si role est fourni, filtre par ce rôle.
        """
        with self.lock:
            if project_id:
                agents_list = list(self.active_agents.get(project_id, {}).values())
            else:
                all_agents = []
                for project_agents in self.active_agents.values():
                    all_agents.extend(project_agents.values())
                agents_list = all_agents
            
            if role:
                agents_list = [agent for agent in agents_list if agent.role == role]
                
            return agents_list