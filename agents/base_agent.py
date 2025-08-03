"""
Agent de base avec capacités contextuelles
"""
import uuid
import json
from datetime import datetime
from typing import TYPE_CHECKING, Dict, List, Any, Optional
if TYPE_CHECKING:
    from prompts.modular_prompts import ModularPromptSystem

from dataclasses import dataclass, asdict

import autogen
from autogen import ConversableAgent
from core.context_manager import ContextManager
from prompts.base_prompts import AgentRole

if TYPE_CHECKING:
    from prompts.modular_prompts import ModularPromptSystem

from prompts.base_prompts import BasePromptManager,AgentRole
from core.models import AgentStatus



@dataclass
class AgentState:
    """État d'un agent"""
    agent_id: str
    name: str
    agent_type: str
    status: AgentStatus
    current_task: Optional[str]
    context: Dict[str, Any]
    memory: Dict[str, Any]
    performance_metrics: Dict[str, Any]
    created_at: datetime
    last_active: datetime


class BaseAgent:
    """Agent de base avec capacités contextuelles"""
    
    def __init__(self, name: str, agent_type: str, project_id: str, 
                 config: Dict[str, Any], context_manager: ContextManager):
        self.agent_id = str(uuid.uuid4())
        self.name = name
        self.agent_type = agent_type
        self.project_id = project_id
        self.config = config
        self.context_manager = context_manager
        
        self.status = AgentStatus.IDLE
        self.current_task = None
        self.context = {}
        self.memory = {}
        self.performance_metrics = {
            "tasks_completed": 0, "tasks_failed": 0,
            "avg_response_time": 0.0, "total_tokens_used": 0
        }
        
        self.created_at = datetime.now()
        self.last_active = datetime.now()
        
        # --- DÉBUT DE LA CORRECTION : Import local ---
        from prompts.modular_prompts import ModularPromptSystem
        base_prompt_manager = BasePromptManager()
        self.prompt_system: 'ModularPromptSystem' = ModularPromptSystem(base_manager=base_prompt_manager)
        # --- FIN DE LA CORRECTION ---

        self.autogen_agent = self._create_autogen_agent()
        self.action_history: List[Dict[str, Any]] = []
        
        
    def _create_autogen_agent(self) -> ConversableAgent:
        """Crée l'agent AutoGen sous-jacent"""
        
        system_message = self._build_system_message()
        
        return ConversableAgent(
            name=self.name,
            system_message=system_message,
            llm_config=self.config.get("llm_config", {}),
            human_input_mode="NEVER",
            max_consecutive_auto_reply=self.config.get("max_auto_reply", 3)
        )
    
   # Fichier: agents/base_agent.py

    def execute_task(self, task_description: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Exécute une tâche avec contexte"""
        
        start_time = datetime.now()
        self.status = AgentStatus.WORKING
        self.current_task = task_description
        self.last_active = start_time
        
        try:
            # Récupérer le contexte du projet
            project_context = self.context_manager.get_context_for_agent(
                self.project_id, self.agent_type
            )
            
            # Fusionner avec le contexte fourni
            if context:
                project_context.update(context)
            
            # Construire le prompt contextuel
            # CORRECTION: Ajouter project_id comme premier argument
            contextual_prompt = self.prompt_system.build_role_specific_prompt(
                project_id=self.project_id,
                role=AgentRole(self.agent_type),
                context=project_context,
                task_type="development", # ou un autre type pertinent
                task_description=task_description,
                requirements=task_description, # Simplification
                agent_memory=self.memory
            )
            
            # Exécuter avec AutoGen
            response = self.autogen_agent.generate_reply(
                messages=[{"role": "user", "content": contextual_prompt}]
            )
            
            # Traiter la réponse
            result = self._process_response(response, task_description, project_context)
            
            # Mettre à jour les métriques
            end_time = datetime.now()
            response_time = (end_time - start_time).total_seconds()
            self._update_performance_metrics(True, response_time)
            
            # Sauvegarder l'action
            self._save_action(task_description, result, True)
            
            # Mettre à jour la mémoire
            self._update_memory(task_description, result, project_context)
            
            self.status = AgentStatus.IDLE
            self.current_task = None
            
            return result
            
        except Exception as e:
            # Gérer l'erreur
            end_time = datetime.now()
            response_time = (end_time - start_time).total_seconds()
            self._update_performance_metrics(False, response_time)
            
            error_result = {
                "success": False,
                "error": str(e),
                "task": task_description,
                "timestamp": end_time.isoformat()
            }
            
            self._save_action(task_description, error_result, False)
            
            self.status = AgentStatus.ERROR
            self.current_task = None
            
            return error_result
        

    def get_capabilities(self) -> List[str]:
        """Retourne les capacités de l'agent"""
        
        base_capabilities = [
            "task_execution",
            "context_awareness",
            "memory_management",
            "collaborative_work"
        ]
        
        # Capacités spécifiques selon le type
        type_capabilities = {
            "developer": ["code_generation", "code_review", "debugging", "testing"],
            "architect": ["system_design", "architecture_review", "pattern_recommendation"],
            "analyzer": ["code_analysis", "performance_analysis", "security_analysis"],
            "coordinator": ["task_coordination", "resource_management", "progress_tracking"],
            "tester": ["test_generation", "test_execution", "quality_assurance"],
            "reviewer": ["code_review", "documentation_review", "quality_check"]
        }
        
        specific_capabilities = type_capabilities.get(self.agent_type, [])
        
        return base_capabilities + specific_capabilities
    
    def update_context(self, new_context: Dict[str, Any]):
        """Met à jour le contexte de l'agent"""
        
        self.context.update(new_context)
        self.last_active = datetime.now()
        
        # Reconstruire le message système si nécessaire
        if self._should_rebuild_system_message(new_context):
            new_system_message = self._build_system_message()
            # Correction: utiliser la méthode correcte pour mettre à jour le système
            self.autogen_agent.system_message = new_system_message
    
    def get_state(self) -> AgentState:
        """Récupère l'état complet de l'agent"""
        
        return AgentState(
            agent_id=self.agent_id,
            name=self.name,
            agent_type=self.agent_type,
            status=self.status,
            current_task=self.current_task,
            context=self.context.copy(),
            memory=self.memory.copy(),
            performance_metrics=self.performance_metrics.copy(),
            created_at=self.created_at,
            last_active=self.last_active
        )
    
    def restore_state(self, state: AgentState):
        """Restaure l'état de l'agent"""
        
        self.status = state.status
        self.current_task = state.current_task
        self.context = state.context
        self.memory = state.memory
        self.performance_metrics = state.performance_metrics
        self.last_active = state.last_active
        
        # Reconstruire l'agent AutoGen
        self.autogen_agent = self._create_autogen_agent()
    
    def get_memory_summary(self) -> Dict[str, Any]:
        """Récupère un résumé de la mémoire de l'agent"""
        
        return {
            "total_actions": len(self.action_history),
            "successful_tasks": self.performance_metrics["tasks_completed"],
            "failed_tasks": self.performance_metrics["tasks_failed"],
            "avg_response_time": self.performance_metrics["avg_response_time"],
            "memory_entries": len(self.memory),
            "last_active": self.last_active.isoformat(),
            "current_status": self.status.value
        }
    
    def _build_system_message(self) -> str:
        """Construit le message système pour l'agent."""
        
        # 1. Récupérer le contexte du projet pour cet agent
        project_context = self.context_manager.get_context_for_agent(
            self.project_id, self.agent_type
        )
        
        # 2. Récupérer le template de prompt système approprié
        # Le nom du template est basé sur le type d'agent, ex: "developer_system"
        try:
            agent_role_enum = AgentRole(self.agent_type)
            template_name = f"{agent_role_enum.value}_system"
            system_template = self.prompt_system.base_manager.get_template(template_name)
        except ValueError:
            system_template = None # Le type d'agent n'existe pas dans l'enum

        # Si aucun template spécifique n'est trouvé, utiliser un message par défaut
        if not system_template:
            return f"You are a helpful assistant with the role: {self.agent_type}."

        # 3. Préparer le dictionnaire de contexte pour remplir le template
        # Le template attend des clés spécifiques comme 'project_context', 'current_task', etc.
        # Nous fournissons des valeurs par défaut pour celles qui ne sont pas immédiatement disponibles.
        render_context = {
            'project_context': json.dumps(project_context, indent=2, ensure_ascii=False),
            'current_task': "Awaiting new task...",
            # Les placeholders suivants sont pour les templates qui pourraient en avoir besoin.
            'architecture_focus': "Overall system health",
            'analysis_scope': "General code quality",
            'team_status': "Operational",
            'testing_scope': "All components",
            'review_focus': "Code quality and standards"
        }
        
        # 4. "Rendre" le template avec le contexte pour obtenir le message final
        system_prompt = system_template.render(render_context)
        
        return system_prompt
    
    def _process_response(self, response: str, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Traite la réponse de l'agent"""
        
        # Analyser la réponse pour extraire les informations structurées
        result = {
            "success": True,
            "response": response,
            "task": task,
            "timestamp": datetime.now().isoformat(),
            "agent": self.name,
            "agent_type": self.agent_type
        }
        
        # Extraire les actions spécifiques selon le type d'agent
        if self.agent_type == "developer":
            result.update(self._extract_code_from_response(response))
        elif self.agent_type == "architect":
            result.update(self._extract_architecture_from_response(response))
        elif self.agent_type == "tester":
            result.update(self._extract_tests_from_response(response))
        
        return result
    
    def _extract_code_from_response(self, response: str) -> Dict[str, Any]:
        """Extrait le code de la réponse d'un développeur"""
        
        import re
        
        # Chercher les blocs de code
        code_blocks = re.findall(r'```(\w+)?\n(.*?)\n```', response, re.DOTALL)
        
        extracted = {
            "code_blocks": [],
            "files_created": [],
            "modifications": []
        }
        
        for language, code in code_blocks:
            extracted["code_blocks"].append({
                "language": language or "text",
                "code": code.strip()
            })
        
        return extracted
    
    def _extract_architecture_from_response(self, response: str) -> Dict[str, Any]:
        """Extrait les éléments d'architecture de la réponse"""
        
        return {
            "architecture_elements": [],
            "design_decisions": [],
            "patterns_recommended": []
        }
    
    def _extract_tests_from_response(self, response: str) -> Dict[str, Any]:
        """Extrait les tests de la réponse"""
        
        return {
            "test_cases": [],
            "test_files": [],
            "coverage_recommendations": []
        }
    
    def _update_performance_metrics(self, success: bool, response_time: float):
        """Met à jour les métriques de performance"""
        
        if success:
            self.performance_metrics["tasks_completed"] += 1
        else:
            self.performance_metrics["tasks_failed"] += 1
        
        # Mettre à jour le temps de réponse moyen
        total_tasks = (self.performance_metrics["tasks_completed"] + 
                      self.performance_metrics["tasks_failed"])
        
        if total_tasks > 0:  # Correction: éviter la division par zéro
            current_avg = self.performance_metrics["avg_response_time"]
            self.performance_metrics["avg_response_time"] = (
                (current_avg * (total_tasks - 1) + response_time) / total_tasks
            )
    
    def _save_action(self, task: str, result: Dict[str, Any], success: bool):
        """Sauvegarde une action dans l'historique"""
        
        action = {
            "timestamp": datetime.now().isoformat(),
            "task": task,
            "result": result,
            "success": success,
            "agent_type": self.agent_type
        }
        
        self.action_history.append(action)
        
        # Limiter la taille de l'historique
        if len(self.action_history) > 100:
            self.action_history = self.action_history[-100:]
    
    def _update_memory(self, task: str, result: Dict[str, Any], context: Dict[str, Any]):
        """Met à jour la mémoire de l'agent"""
        
        # Extraire les éléments importants à retenir
        memory_key = f"task_{datetime.now().timestamp()}"
        
        memory_entry = {
            "task": task,
            "result_summary": self._summarize_result(result),
            "context_snapshot": self._extract_relevant_context(context),
            "lessons_learned": self._extract_lessons(result),
            "timestamp": datetime.now().isoformat()
        }
        
        self.memory[memory_key] = memory_entry
        
        # Limiter la taille de la mémoire
        if len(self.memory) > 50:
            # Garder les plus récentes
            sorted_keys = sorted(self.memory.keys(), 
                               key=lambda k: self.memory[k]["timestamp"], 
                               reverse=True)
            
            new_memory = {}
            for key in sorted_keys[:50]:
                new_memory[key] = self.memory[key]
            
            self.memory = new_memory
    
    def _summarize_result(self, result: Dict[str, Any]) -> str:
        """Résume un résultat pour la mémoire"""
        
        if result.get("success"):
            return f"Tâche réussie: {result.get('task', 'Unknown')}"
        else:
            return f"Tâche échouée: {result.get('error', 'Unknown error')}"
    
    def _extract_relevant_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Extrait le contexte pertinent pour la mémoire"""
        
        # Garder seulement les éléments importants
        relevant = {}
        
        important_keys = ["current_phase", "tech_stack", "recent_changes", "constraints"]
        
        for key in important_keys:
            if key in context:
                relevant[key] = context[key]
        
        return relevant
    
    def _extract_lessons(self, result: Dict[str, Any]) -> List[str]:
        """Extrait les leçons apprises d'un résultat"""
        
        lessons = []
        
        if not result.get("success"):
            error = result.get("error", "")
            if "timeout" in error.lower():
                lessons.append("Prévoir plus de temps pour les tâches complexes")
            elif "syntax" in error.lower():
                lessons.append("Vérifier la syntaxe avant l'exécution")
        
        return lessons
    
    def _should_rebuild_system_message(self, new_context: Dict[str, Any]) -> bool:
        """Détermine si le message système doit être reconstruit"""
        
        # Reconstruire si des éléments importants ont changé
        important_changes = [
            "current_phase",
            "tech_stack", 
            "architecture",
            "constraints"
        ]
        
        for key in important_changes:
            if key in new_context:
                return True
        
        return False
    
    def to_dict(self) -> Dict[str, Any]:
        """Sérialise l'état de l'agent en un dictionnaire."""
        state = self.get_state()
        state_dict = asdict(state)
        # Convertir les types non-sérialisables en JSON
        state_dict['status'] = state.status.value
        state_dict['created_at'] = state.created_at.isoformat()
        state_dict['last_active'] = state.last_active.isoformat()
        return state_dict
