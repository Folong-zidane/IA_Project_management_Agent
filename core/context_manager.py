"""
Gestionnaire de contexte dynamique - Maintient l'état global
"""
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from venv import logger

from persistence.database import DatabaseManager
from context.dependency_tracker import DependencyTracker
from core.diff_engine import DiffEngine
from context.file_context import FileContextManager
from context.project_context import ProjectContextManager
@dataclass
class ContextUpdate:
    """Représente une mise à jour de contexte"""
    timestamp: datetime
    update_type: str
    affected_files: List[str]
    changes: Dict[str, Any]
    impact_score: float


class ContextManager:
    """Gestionnaire de contexte dynamique"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.dependency_tracker = DependencyTracker()
        self.diff_engine = DiffEngine()
        
        # Cache des contextes actifs
        self.active_contexts: Dict[str, Dict[str, Any]] = {}
        self.context_history: Dict[str, List[ContextUpdate]] = {}
        
    def initialize_project_context(self, project_id: str, initial_data: Dict[str, Any]):
        """Initialise le contexte d'un projet"""
        
        context = {
            "project_id": project_id,
            "created_at": datetime.now().isoformat(),
            "last_update": datetime.now().isoformat(),
            "project_type": initial_data.get("project_type"),
            "tech_stack": initial_data.get("tech_stack", []),
            "requirements": initial_data.get("requirements", {}),
            "user_inputs": initial_data.get("user_inputs", {}),
            "files": {},
            "dependencies": {},
            "architecture": {},
            "current_phase": "initialization",
            "decisions": [],
            "patterns": [],
            "constraints": []
        }
        
        self.active_contexts[project_id] = context
        self.context_history[project_id] = []
        
        # Sauvegarder en base
        self._save_context(project_id, context)
        
   # Fichier: core/context_manager.py

    def update_context(self, project_id: str, update_type: str, changes: Dict[str, Any]) -> bool:
        """Met à jour le contexte d'un projet"""
        
        if project_id not in self.active_contexts:
            return False
        
        context = self.active_contexts[project_id]
        old_context = context.copy()
        
        affected_files = []
        
        if update_type == "file_added":
            file_path = changes.get("file_path")
            # CORRECTION: Vérifier si file_path n'est pas None
            if not file_path:
                logger.warning("Tentative d'ajout de fichier sans 'file_path' dans les changements.")
                return False
                
            file_content = changes.get("content", "")
            context["files"][file_path] = {
                "content": file_content,
                "hash": self.diff_engine.calculate_hash(file_content),
                "created_at": datetime.now().isoformat(),
                "dependencies": changes.get("dependencies", [])
            }
            affected_files.append(file_path)
            
            # Mettre à jour les dépendances
            self.dependency_tracker.add_file(file_path, changes.get("dependencies", []))
            
        elif update_type == "file_modified":
            file_path = changes.get("file_path")
            # CORRECTION: Vérifier si file_path n'est pas None
            if not file_path:
                logger.warning("Tentative de modification de fichier sans 'file_path' dans les changements.")
                return False

            new_content = changes.get("content", "")
            
            if file_path in context["files"]:
                old_content = context["files"][file_path]["content"]
                diff_result = self.diff_engine.compute_diff(old_content, new_content)
                
                context["files"][file_path].update({
                    "content": new_content,
                    "hash": self.diff_engine.calculate_hash(new_content),
                    "modified_at": datetime.now().isoformat(),
                    "last_diff": asdict(diff_result) # S'assurer que c'est sérialisable
                })
                
                affected_files.append(file_path)
                
                # Analyser l'impact sur les dépendances
                dependents = self.dependency_tracker.get_dependents(file_path)
                affected_files.extend(dependents)
                
        elif update_type == "architecture_update":
            context["architecture"].update(changes.get("architecture", {}))
            
        elif update_type == "decision_made":
            decision = {
                "timestamp": datetime.now().isoformat(),
                "description": changes.get("description"),
                "rationale": changes.get("rationale"),
                "impact": changes.get("impact", [])
            }
            context["decisions"].append(decision)
            
        elif update_type == "phase_change":
            context["current_phase"] = changes.get("new_phase")
            
        # Calculer le score d'impact
        impact_score = self._calculate_impact_score(old_context, context, affected_files)
        
        # Mettre à jour le timestamp
        context["last_update"] = datetime.now().isoformat()
        
        # Enregistrer la mise à jour
        update = ContextUpdate(
            timestamp=datetime.now(),
            update_type=update_type,
            affected_files=affected_files,
            changes=changes,
            impact_score=impact_score
        )
        
        self.context_history[project_id].append(update)
        
        # Sauvegarder
        self._save_context(project_id, context)
        
        return True
    
    def get_context(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Récupère le contexte d'un projet"""
        
        if project_id in self.active_contexts:
            return self.active_contexts[project_id]
        
        # Charger depuis la base
        context = self._load_context(project_id)
        if context:
            self.active_contexts[project_id] = context
            
        return context
    
    def get_file_context(self, project_id: str, file_path: str) -> Optional[Dict[str, Any]]:
        """Récupère le contexte spécifique d'un fichier"""
        
        context = self.get_context(project_id)
        if not context:
            return None
        
        file_info = context.get("files", {}).get(file_path)
        if not file_info:
            return None
        
        # Enrichir avec les dépendances
        dependencies = self.dependency_tracker.get_dependencies(file_path)
        dependents = self.dependency_tracker.get_dependents(file_path)
        
        return {
            "file_info": file_info,
            "dependencies": dependencies,
            "dependents": dependents,
            "related_decisions": self._get_related_decisions(context, file_path)
        }
    
    def get_context_for_agent(self, project_id: str, agent_type: str) -> Dict[str, Any]:
        """Récupère le contexte adapté pour un type d'agent"""
        
        full_context = self.get_context(project_id)
        if not full_context:
            return {}
        
        # Filtrer selon le type d'agent
        if agent_type == "developer":
            return {
                "files": full_context.get("files", {}),
                "dependencies": full_context.get("dependencies", {}),
                "current_phase": full_context.get("current_phase"),
                "tech_stack": full_context.get("tech_stack", []),
                "patterns": full_context.get("patterns", []),
                "recent_changes": self._get_recent_changes(project_id, 5)
            }
        elif agent_type == "architect":
            return {
                "architecture": full_context.get("architecture", {}),
                "requirements": full_context.get("requirements", {}),
                "decisions": full_context.get("decisions", []),
                "constraints": full_context.get("constraints", []),
                "tech_stack": full_context.get("tech_stack", [])
            }
        elif agent_type == "tester":
            return {
                "files": {k: v for k, v in full_context.get("files", {}).items() 
                         if k.endswith(('.test.js', '.spec.py', '_test.py'))},
                "requirements": full_context.get("requirements", {}),
                "current_phase": full_context.get("current_phase")
            }
        else:
            # Contexte général
            return {
                "project_type": full_context.get("project_type"),
                "current_phase": full_context.get("current_phase"),
                "tech_stack": full_context.get("tech_stack", []),
                "files_count": len(full_context.get("files", {}))
            }
    
    def clear_context(self, project_id: str):
        """Nettoie le contexte d'un projet"""
        
        if project_id in self.active_contexts:
            del self.active_contexts[project_id]
        if project_id in self.context_history:
            del self.context_history[project_id]
    
    def get_context_summary(self, project_id: str) -> Dict[str, Any]:
        """Récupère un résumé du contexte"""
        
        context = self.get_context(project_id)
        if not context:
            return {}
        
        return {
            "project_type": context.get("project_type"),
            "current_phase": context.get("current_phase"),
            "files_count": len(context.get("files", {})),
            "dependencies_count": len(context.get("dependencies", {})),
            "decisions_count": len(context.get("decisions", [])),
            "last_update": context.get("last_update"),
            "tech_stack": context.get("tech_stack", [])
        }
    
    def _calculate_impact_score(self, old_context: Dict, new_context: Dict, affected_files: List[str]) -> float:
        """Calcule le score d'impact d'une modification"""
        
        # Score basé sur le nombre de fichiers affectés
        file_impact = len(affected_files) * 0.1
        
        # Score basé sur les changements architecturaux
        arch_changes = len(new_context.get("architecture", {})) - len(old_context.get("architecture", {}))
        arch_impact = abs(arch_changes) * 0.2
        
        # Score basé sur les nouvelles décisions
        decision_changes = len(new_context.get("decisions", [])) - len(old_context.get("decisions", []))
        decision_impact = decision_changes * 0.3
        
        return min(file_impact + arch_impact + decision_impact, 1.0)
    
    def _get_recent_changes(self, project_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Récupère les changements récents"""
        
        if project_id not in self.context_history:
            return []
        
        recent_updates = self.context_history[project_id][-limit:]
        return [
            {
                "timestamp": update.timestamp.isoformat(),
                "type": update.update_type,
                "affected_files": update.affected_files,
                "impact_score": update.impact_score
            }
            for update in recent_updates
        ]
    
    def _get_related_decisions(self, context: Dict[str, Any], file_path: str) -> List[Dict[str, Any]]:
        """Récupère les décisions liées à un fichier"""
        
        decisions = context.get("decisions", [])
        related = []
        
        for decision in decisions:
            if file_path in decision.get("impact", []):
                related.append(decision)
        
        return related
    
    def _save_context(self, project_id: str, context: Dict[str, Any]):
        """Sauvegarde le contexte en base"""
        
        self.db_manager.save_project_context(project_id, context)
    
    def _load_context(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Charge le contexte depuis la base"""
        
        return self.db_manager.load_project_context(project_id)
