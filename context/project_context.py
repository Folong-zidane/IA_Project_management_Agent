"""
Gestionnaire de contexte global du projet.

Ce module gère l'état global du projet, les phases de développement,
les décisions architecturales et la dette technique.
"""

import os
import json
import logging
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path

logger = logging.getLogger(__name__)

class ProjectPhase(Enum):
    """Phases du projet"""
    INITIALIZATION = "initialization"
    PLANNING = "planning"
    DEVELOPMENT = "development"
    TESTING = "testing"
    DEPLOYMENT = "deployment"
    MAINTENANCE = "maintenance"
    ARCHIVED = "archived"

class DecisionStatus(Enum):
    """Statut des décisions architecturales"""
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    SUPERSEDED = "superseded"

@dataclass
class ArchitecturalDecision:
    """Décision architecturale"""
    id: str
    title: str
    description: str
    rationale: str
    alternatives: List[str]
    consequences: List[str]
    status: DecisionStatus
    author: str
    created_at: datetime
    updated_at: datetime
    tags: List[str]
    related_files: List[str]

@dataclass
class TechnicalDebt:
    """Dette technique"""
    id: str
    title: str
    description: str
    severity: str  # low, medium, high, critical
    estimated_effort: int  # en heures
    affected_files: List[str]
    created_at: datetime
    assigned_to: Optional[str]
    due_date: Optional[datetime]
    tags: List[str]

@dataclass
class ProjectMetrics:
    """Métriques du projet"""
    total_files: int
    total_lines: int
    code_lines: int
    comment_lines: int
    blank_lines: int
    complexity_score: float
    test_coverage: float
    technical_debt_hours: int
    last_updated: datetime

class ProjectContextManager:
    """Gestionnaire de contexte de projet"""
    
    def __init__(self, storage_path: str = "data/context"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.contexts: Dict[str, Dict[str, Any]] = {}
        self.decisions: Dict[str, List[ArchitecturalDecision]] = {}
        self.technical_debt: Dict[str, List[TechnicalDebt]] = {}
        self.metrics: Dict[str, ProjectMetrics] = {}
        
    
    
    def update_project_phase(self, project_id: str, new_phase: ProjectPhase) -> bool:
        """Met à jour la phase du projet"""
        try:
            if project_id not in self.contexts:
                logger.error(f"Projet {project_id} non trouvé")
                return False
            
            context = self.contexts[project_id]
            old_phase = context['phase']
            
            for phase_info in context['timeline']['phases_history']:
                if phase_info['phase'] == old_phase and not phase_info['completed_at']:
                    phase_info['completed_at'] = datetime.now().isoformat()
                    break
            
            context['phase'] = new_phase.value
            context['timeline']['phases_history'].append({'phase': new_phase.value, 'started_at': datetime.now().isoformat(), 'completed_at': None})
            context['metadata']['updated_at'] = datetime.now().isoformat()
            self._save_context(project_id)
            logger.info(f"Phase du projet {project_id} mise à jour: {old_phase} -> {new_phase.value}")
            return True
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour de phase: {e}")
            return False
    
    def add_architectural_decision(self, project_id: str, decision: ArchitecturalDecision) -> bool:
        """Ajoute une décision architecturale"""
        try:
            if project_id not in self.decisions: self.decisions[project_id] = []
            self.decisions[project_id].append(decision)
            
            if project_id in self.contexts:
                self.contexts[project_id]['architecture']['decisions'].append({'id': decision.id, 'title': decision.title, 'status': decision.status.value, 'created_at': decision.created_at.isoformat()})
                self.contexts[project_id]['metadata']['updated_at'] = datetime.now().isoformat()
            
            self._save_context(project_id)
            logger.info(f"Décision architecturale ajoutée au projet {project_id}: {decision.title}")
            return True
        except Exception as e:
            logger.error(f"Erreur lors de l'ajout de décision: {e}")
            return False
    
    def add_technical_debt(self, project_id: str, debt: TechnicalDebt) -> bool:
        """Ajoute une dette technique"""
        try:
            if project_id not in self.technical_debt: self.technical_debt[project_id] = []
            self.technical_debt[project_id].append(debt)
            
            if project_id in self.metrics:
                total_debt = sum(d.estimated_effort for d in self.technical_debt[project_id])
                self.metrics[project_id].technical_debt_hours = total_debt
            
            self._save_context(project_id)
            logger.info(f"Dette technique ajoutée au projet {project_id}: {debt.title}")
            return True
        except Exception as e:
            logger.error(f"Erreur lors de l'ajout de dette technique: {e}")
            return False
    
    def update_metrics(self, project_id: str, metrics: ProjectMetrics) -> bool:
        """Met à jour les métriques du projet"""
        try:
            self.metrics[project_id] = metrics
            if project_id in self.contexts:
                self.contexts[project_id]['metadata']['updated_at'] = datetime.now().isoformat()
            self._save_context(project_id)
            logger.info(f"Métriques mises à jour pour le projet {project_id}")
            return True
        except Exception as e:
            logger.error(f"Erreur lors de la mise à jour des métriques: {e}")
            return False
    
    def get_project_context(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Récupère le contexte complet d'un projet"""
        if project_id not in self.contexts:
            self._load_context(project_id)
        return self.contexts.get(project_id)
    
    def get_context_summary(self, project_id: str) -> Dict[str, Any]:
        """Récupère un résumé du contexte"""
        context = self.get_project_context(project_id)
        if not context: return {}
        
        metadata = context.get('metadata', {})
        decisions = self.decisions.get(project_id, [])
        debt = self.technical_debt.get(project_id, [])
        metrics = self.metrics.get(project_id)
        
        return {
            'project_info': {'name': metadata.get('name'), 'type': metadata.get('project_type'), 'phase': context.get('phase'), 'tech_stack': metadata.get('tech_stack', []), 'created_at': metadata.get('created_at'), 'updated_at': metadata.get('updated_at')},
            'architecture_summary': {'total_decisions': len(decisions), 'active_decisions': len([d for d in decisions if d.status == DecisionStatus.ACCEPTED]), 'patterns': context.get('architecture', {}).get('patterns', [])},
            'quality_summary': {'technical_debt_items': len(debt), 'critical_debt': len([d for d in debt if d.severity == 'critical']), 'total_debt_hours': sum(d.estimated_effort for d in debt), 'test_coverage': metrics.test_coverage if metrics else 0.0}
        }
    
    # CORRECTION: Mise à jour du type hint et de la logique de la méthode
    def search_context(self, project_id: str, query: str, context_types: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Recherche dans le contexte du projet"""
        results = []
        context = self.get_project_context(project_id)
        if not context: return results
        
        query_lower = query.lower()
        
        if not context_types or 'decisions' in context_types:
            for decision in self.decisions.get(project_id, []):
                score = self._calculate_relevance_score(query_lower, decision.title, decision.description)
                if score > 0.3:
                    results.append({'type': 'architectural_decision', 'title': decision.title, 'description': decision.description, 'relevance_score': score, 'data': asdict(decision)})
        
        if not context_types or 'debt' in context_types:
            for debt in self.technical_debt.get(project_id, []):
                score = self._calculate_relevance_score(query_lower, debt.title, debt.description)
                if score > 0.3:
                    results.append({'type': 'technical_debt', 'title': debt.title, 'description': debt.description, 'relevance_score': score, 'data': asdict(debt)})
        
        results.sort(key=lambda x: x['relevance_score'], reverse=True)
        return results
    
    def export_context(self, project_id: str, export_path: str) -> bool:
        """Exporte le contexte du projet"""
        try:
            context = self.get_project_context(project_id)
            if not context: return False
            
            export_data = {
                'context': context,
                'decisions': [self._serialize_decision(d) for d in self.decisions.get(project_id, [])],
                'technical_debt': [self._serialize_debt(d) for d in self.technical_debt.get(project_id, [])],
                'metrics': self._serialize_metrics(self.metrics[project_id]) if project_id in self.metrics else None,
                'exported_at': datetime.now().isoformat()
            }
            with open(export_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            logger.info(f"Contexte du projet {project_id} exporté vers {export_path}")
            return True
        except Exception as e:
            logger.error(f"Erreur lors de l'export: {e}")
            return False
    
    def import_context(self, project_id: str, import_path: str) -> bool:
        """Importe le contexte d'un projet"""
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            self.contexts[project_id] = import_data['context']
            
            self.decisions[project_id] = [ArchitecturalDecision(**d_data, status=DecisionStatus(d_data['status']), created_at=datetime.fromisoformat(d_data['created_at']), updated_at=datetime.fromisoformat(d_data['updated_at'])) for d_data in import_data.get('decisions', [])]
            self.technical_debt[project_id] = [TechnicalDebt(**d_data, created_at=datetime.fromisoformat(d_data['created_at']), due_date=datetime.fromisoformat(d_data['due_date']) if d_data.get('due_date') else None) for d_data in import_data.get('technical_debt', [])]
            
            if import_data.get('metrics'):
                self.metrics[project_id] = ProjectMetrics(**import_data['metrics'], last_updated=datetime.fromisoformat(import_data['metrics']['last_updated']))
            
            self._save_context(project_id)
            logger.info(f"Contexte du projet {project_id} importé depuis {import_path}")
            return True
        except Exception as e:
            logger.error(f"Erreur lors de l'import: {e}")
            return False
    
    def _calculate_relevance_score(self, query: str, title: str, description: str) -> float:
        """Calcule le score de pertinence pour une recherche"""
        score = 0.0
        if query in title.lower(): score += 0.6
        if query in description.lower(): score += 0.4
        for word in query.split():
            if len(word) > 2:
                if word in title.lower(): score += 0.2
                if word in description.lower(): score += 0.1
        return min(score, 1.0)
    
    def _serialize_decision(self, decision: ArchitecturalDecision) -> Dict[str, Any]:
        """Sérialise une décision architecturale"""
        d = asdict(decision)
        d['status'] = decision.status.value
        d['created_at'] = decision.created_at.isoformat()
        d['updated_at'] = decision.updated_at.isoformat()
        return d
    
    def _serialize_debt(self, debt: TechnicalDebt) -> Dict[str, Any]:
        """Sérialise une dette technique"""
        d = asdict(debt)
        d['created_at'] = debt.created_at.isoformat()
        d['due_date'] = debt.due_date.isoformat() if debt.due_date else None
        return d
    
    def _serialize_metrics(self, metrics: ProjectMetrics) -> Dict[str, Any]:
        """Sérialise les métriques"""
        m = asdict(metrics)
        m['last_updated'] = metrics.last_updated.isoformat()
        return m
    
    def _save_context(self, project_id: str):
        """Sauvegarde le contexte d'un projet"""
        try:
            project_dir = self.storage_path / project_id
            project_dir.mkdir(exist_ok=True)
            with open(project_dir / "context.json", 'w', encoding='utf-8') as f:
                json.dump(self.contexts.get(project_id, {}), f, indent=2, ensure_ascii=False)
            with open(project_dir / "decisions.json", 'w', encoding='utf-8') as f:
                json.dump([self._serialize_decision(d) for d in self.decisions.get(project_id, [])], f, indent=2, ensure_ascii=False)
            with open(project_dir / "technical_debt.json", 'w', encoding='utf-8') as f:
                json.dump([self._serialize_debt(d) for d in self.technical_debt.get(project_id, [])], f, indent=2, ensure_ascii=False)
            if project_id in self.metrics:
                with open(project_dir / "metrics.json", 'w', encoding='utf-8') as f:
                    json.dump(self._serialize_metrics(self.metrics[project_id]), f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde du contexte {project_id}: {e}")
    
    def _load_context(self, project_id: str):
        """Charge le contexte d'un projet depuis le stockage"""
        try:
            project_dir = self.storage_path / project_id
            if not project_dir.exists(): return
            
            if (p := project_dir / "context.json").exists():
                with open(p, 'r', encoding='utf-8') as f: self.contexts[project_id] = json.load(f)
            if (p := project_dir / "decisions.json").exists():
                with open(p, 'r', encoding='utf-8') as f:
                    self.decisions[project_id] = [ArchitecturalDecision(**d, status=DecisionStatus(d['status']), created_at=datetime.fromisoformat(d['created_at']), updated_at=datetime.fromisoformat(d['updated_at'])) for d in json.load(f)]
            if (p := project_dir / "technical_debt.json").exists():
                with open(p, 'r', encoding='utf-8') as f:
                    self.technical_debt[project_id] = [TechnicalDebt(**d, created_at=datetime.fromisoformat(d['created_at']), due_date=datetime.fromisoformat(d['due_date']) if d.get('due_date') else None) for d in json.load(f)]
            if (p := project_dir / "metrics.json").exists():
                with open(p, 'r', encoding='utf-8') as f:
                    m_data = json.load(f)
                    self.metrics[project_id] = ProjectMetrics(**m_data, last_updated=datetime.fromisoformat(m_data['last_updated']))
        except Exception as e:
            logger.error(f"Erreur lors du chargement du contexte {project_id}: {e}")

    def clear_context(self, project_id: str):
        """Nettoie le contexte d'un projet de la mémoire."""
        if project_id in self.contexts:
            del self.contexts[project_id]
        if project_id in self.decisions:
            del self.decisions[project_id]
        if project_id in self.technical_debt:
            del self.technical_debt[project_id]
        if project_id in self.metrics:
            del self.metrics[project_id]
        logger.info(f"Contexte en mémoire nettoyé pour le projet {project_id}")

    def restore_context(self, project_id: str, context_data: Dict[str, Any]):
        """Restaure le contexte à partir de données (ex: snapshot)."""
        if 'context' in context_data:
            self.contexts[project_id] = context_data['context']
        # Ajouter une logique similaire pour decisions, technical_debt, etc.
        logger.info(f"Contexte restauré pour le projet {project_id}")


    def get_context_for_agent(self, project_id: str, agent_type: str) -> Dict[str, Any]:
        """Récupère le contexte adapté pour un type d'agent."""
        
        full_context = self.get_project_context(project_id)
        if not full_context:
            return {}
        
        # Filtrer selon le type d'agent
        if agent_type == "developer":
            return {
                "files": full_context.get("files", {}),
                "dependencies": full_context.get("dependencies", {}),
                "current_phase": full_context.get("current_phase"),
                "tech_stack": full_context.get("metadata", {}).get("tech_stack", []),
                "patterns": full_context.get("architecture", {}).get("patterns", []),
            }
        elif agent_type == "architect":
            return {
                "architecture": full_context.get("architecture", {}),
                "requirements": full_context.get("metadata", {}).get("requirements", {}),
                "decisions": self.decisions.get(project_id, []),
                "constraints": full_context.get("architecture", {}).get("constraints", []),
                "tech_stack": full_context.get("metadata", {}).get("tech_stack", [])
            }
        elif agent_type == "tester":
            return {
                "files": {k: v for k, v in full_context.get("files", {}).items() 
                         if k.endswith(('.test.js', '.spec.py', '_test.py'))},
                "requirements": full_context.get("metadata", {}).get("requirements", {}),
                "current_phase": full_context.get("phase")
            }
        else:
            # Contexte général pour les autres agents
            metadata = full_context.get('metadata', {})
            return {
                "project_type": metadata.get("project_type"),
                "current_phase": full_context.get("phase"),
                "tech_stack": metadata.get("tech_stack", []),
                "files_count": len(full_context.get("files", {}))
            }