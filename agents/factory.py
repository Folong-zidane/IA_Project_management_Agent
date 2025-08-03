"""
Factory pour créer et configurer les agents
"""
from dataclasses import dataclass
import os
import uuid
from typing import Dict, List, Any, Optional, TYPE_CHECKING

# --- DÉBUT DE LA CORRECTION : Garde d'importation ---
if TYPE_CHECKING:
    from agents.base_agent import BaseAgent
# --- FIN DE LA CORRECTION ---

from agents.specialized import (
    DeveloperAgent, ArchitectAgent, AnalyzerAgent,
    CoordinatorAgent, TesterAgent, ReviewerAgent
)
from core.context_manager import ContextManager
from persistence.database import DatabaseManager
from agents.prompt_manager import ModularPromptManager
from core.contextual_memory_manager import ContextualMemoryManager
from agents.specialized_agents import BaseSpecializedAgent

from core.models import AgentConfiguration, AgentType

@dataclass
class AgentTemplate:
    """Template de configuration d'agent"""
    name: str
    agent_type: str
    system_message: str
    capabilities: List[str]
    llm_config: Dict[str, Any]
    specialization: str = ""
    max_auto_reply: int = 3


class AgentFactory:
    """Factory pour créer des agents configurés"""
    
    def __init__(self, db_manager: DatabaseManager, memory_manager: ContextualMemoryManager, 
                 prompt_manager: ModularPromptManager, config: Dict[str, Any]):
        self.db_manager = db_manager
        self.memory_manager = memory_manager
        self.prompt_manager = prompt_manager
        self.config = config

        self.agent_classes = {
            "developer": DeveloperAgent,
            "architect": ArchitectAgent,
            "analyzer": AnalyzerAgent,
            "coordinator": CoordinatorAgent,
            "tester": TesterAgent,
            "reviewer": ReviewerAgent
        }
        
        if "llm_config" not in self.config:
            self.config["llm_config"] = {
                "config_list": [{"model": "gpt-4", "api_key": os.environ.get("OPENAI_API_KEY")}]
            }
        
        # Templates par défaut
        self.default_templates = self._load_default_templates()
        
    def create_agent(
        self, 
        agent_type: str, 
        project_id: str, 
        name: Optional[str] = None,
        specialization: str = "",
        custom_config: Optional[Dict[str, Any]] = None
    ) -> BaseSpecializedAgent:
        """Crée un agent du type spécifié"""
        
        agent_class = self.agent_classes.get(agent_type)
        if not agent_class:
            raise ValueError(f"Type d'agent non supporté: {agent_type}")
        
        if not name:
            name = f"{agent_type}_{specialization or 'gen'}_{uuid.uuid4().hex[:6]}"

        # CORRECTION : Créer un objet de configuration complet
        agent_config_obj = self._get_or_create_agent_config(
            name, AgentType(agent_type), specialization, custom_config
        )

        # CORRECTION : Appeler le constructeur de l'agent avec les bons arguments
        agent_instance = agent_class(
            name=name,
            config=agent_config_obj,
            db_manager=self.db_manager,
            memory_manager=self.memory_manager,
            prompt_manager=self.prompt_manager,
            project_id=project_id
        )
        
        return agent_instance


    
    def create_project_team(self, project_type: str, project_id: str,
                          tech_stack: List[str]) -> List['BaseAgent']: # <--- CORRECTION ICI
        """Crée une équipe d'agents pour un projet"""
        
        team_composition = self._determine_team_composition(project_type, tech_stack)
        agents = []
        
        for agent_spec in team_composition:
            agent = self.create_agent(
                agent_type=agent_spec["type"],
                project_id=project_id,
                name=agent_spec.get("name"),
                specialization=agent_spec.get("specialization", ""),
                custom_config=agent_spec.get("config", {})
            )
            agents.append(agent)
        
        return agents


    def _load_default_templates(self) -> Dict[str, AgentTemplate]:
        """Charge les templates par défaut"""
        
        return {
            "developer": AgentTemplate(
                name="Developer",
                agent_type="developer",
                system_message="""Tu es un développeur expert. Tes responsabilités:
                - Écrire du code de haute qualité
                - Implémenter les fonctionnalités demandées
                - Respecter les bonnes pratiques
                - Collaborer efficacement avec l'équipe""",
                capabilities=["code_generation", "debugging", "testing", "refactoring"],
                llm_config=self.config.get("llm_config", {}),
                specialization="fullstack"
            ),
            
            "architect": AgentTemplate(
                name="Architect",
                agent_type="architect",
                system_message="""Tu es un architecte logiciel expert. Tes responsabilités:
                - Concevoir l'architecture du système
                - Définir les patterns techniques
                - Assurer la scalabilité
                - Guider les décisions techniques""",
                capabilities=["system_design", "pattern_recommendation", "scalability_planning"],
                llm_config=self.config.get("llm_config", {}),
                specialization="system_architecture"
            ),
            
            "analyzer": AgentTemplate(
                name="Analyzer",
                agent_type="analyzer",
                system_message="""Tu es un analyste de code expert. Tes responsabilités:
                - Analyser la qualité du code
                - Identifier les problèmes de performance
                - Détecter les vulnérabilités
                - Proposer des améliorations""",
                capabilities=["code_analysis", "performance_analysis", "security_analysis"],
                llm_config=self.config.get("llm_config", {}),
                specialization="quality_analysis"
            ),
            
            "coordinator": AgentTemplate(
                name="Coordinator",
                agent_type="coordinator",
                system_message="""Tu es un coordinateur de projet expert. Tes responsabilités:
                - Orchestrer le travail de l'équipe
                - Planifier et prioriser les tâches
                - Résoudre les conflits
                - Suivre l'avancement""",
                capabilities=["task_coordination", "resource_management", "progress_tracking"],
                llm_config=self.config.get("llm_config", {}),
                specialization="project_management"
            ),
            
            "tester": AgentTemplate(
                name="Tester",
                agent_type="tester",
                system_message="""Tu es un expert en tests. Tes responsabilités:
                - Concevoir des stratégies de test
                - Écrire des tests automatisés
                - Identifier et reporter les bugs
                - Assurer la qualité du produit""",
                capabilities=["test_generation", "test_execution", "quality_assurance"],
                llm_config=self.config.get("llm_config", {}),
                specialization="automated_testing"
            ),
            
            "reviewer": AgentTemplate(
                name="Reviewer",
                agent_type="reviewer",
                system_message="""Tu es un expert en revue de code. Tes responsabilités:
                - Réviser le code pour la qualité
                - Identifier les problèmes potentiels
                - Proposer des améliorations
                - Maintenir les standards""",
                capabilities=["code_review", "quality_assessment", "best_practices"],
                llm_config=self.config.get("llm_config", {}),
                specialization="code_quality"
            )
        }
    
    def _get_agent_template(self, agent_type: str, specialization: str) -> AgentTemplate:
        """Récupère le template d'un agent"""
        
        base_template = self.default_templates.get(agent_type)
        if not base_template:
            raise ValueError(f"Template non trouvé pour: {agent_type}")
        
        # Adapter selon la spécialisation
        if specialization:
            # Créer une copie du template pour éviter de modifier l'original
            template = AgentTemplate(
                name=base_template.name,
                agent_type=base_template.agent_type,
                system_message=base_template.system_message + f"\nSpécialisation: {specialization}",
                capabilities=base_template.capabilities.copy(),
                llm_config=base_template.llm_config.copy(),
                specialization=specialization,
                max_auto_reply=base_template.max_auto_reply
            )
            
            # Ajouter des capacités spécifiques
            if specialization == "frontend" and agent_type == "developer":
                template.capabilities.extend(["ui_development", "responsive_design"])
            elif specialization == "backend" and agent_type == "developer":
                template.capabilities.extend(["api_development", "database_design"])
            
            return template
        
        return base_template
    
    def _build_agent_config(self, template: AgentTemplate, 
                          custom_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Construit la configuration finale d'un agent"""
        
        config = {
            "system_message": template.system_message,
            "capabilities": template.capabilities,
            "llm_config": template.llm_config.copy(),
            "max_auto_reply": template.max_auto_reply,
            "specialization": template.specialization
        }
        
        # Appliquer la configuration personnalisée
        if custom_config:
            config.update(custom_config)
        
        return config
    
    def _determine_team_composition(self, project_type: str, 
                                  tech_stack: List[str]) -> List[Dict[str, Any]]:
        """Détermine la composition de l'équipe selon le projet"""
        
        base_team = [
            {"type": "coordinator", "name": "ProjectCoordinator"}
        ]
        
        if project_type == "web_application":
            base_team.extend([
                {"type": "architect", "name": "SystemArchitect"},
                {"type": "developer", "name": "BackendDev", "specialization": "backend"},
                {"type": "developer", "name": "FrontendDev", "specialization": "frontend"},
                {"type": "tester", "name": "QATester"},
                {"type": "reviewer", "name": "CodeReviewer"}
            ])
        
        elif project_type == "mobile_app":
            base_team.extend([
                {"type": "architect", "name": "MobileArchitect"},
                {"type": "developer", "name": "MobileDev", "specialization": "mobile"},
                {"type": "tester", "name": "MobileTester", "specialization": "mobile"},
                {"type": "reviewer", "name": "MobileReviewer"}
            ])
        
        elif project_type == "api_service":
            base_team.extend([
                {"type": "architect", "name": "APIArchitect"},
                {"type": "developer", "name": "APIDeveloper", "specialization": "api"},
                {"type": "tester", "name": "APITester", "specialization": "api"},
                {"type": "analyzer", "name": "SecurityAnalyzer", "specialization": "security"}
            ])
        
        elif project_type == "data_pipeline":
            base_team.extend([
                {"type": "architect", "name": "DataArchitect", "specialization": "data"},
                {"type": "developer", "name": "DataEngineer", "specialization": "data"},
                {"type": "analyzer", "name": "DataAnalyzer", "specialization": "data"},
                {"type": "tester", "name": "DataTester", "specialization": "data"}
            ])
        
        else:
            # Configuration générique
            base_team.extend([
                {"type": "architect", "name": "GeneralArchitect"},
                {"type": "developer", "name": "GeneralDeveloper"},
                {"type": "tester", "name": "GeneralTester"}
            ])
        
        return base_team
    
    def _get_or_create_agent_config(self, name: str, agent_type: AgentType, 
                               specialization: str, custom_config: Optional[Dict]) -> AgentConfiguration:
        """
        Crée un objet de configuration structuré pour l'agent.
        """
        llm_config = self.config.get("llm_config", {})
        if custom_config and custom_config.get("llm_config"):
            llm_config.update(custom_config["llm_config"])

        # CORRECTION : Utiliser le template approprié pour le system_message
        template = self._get_agent_template(agent_type.value, specialization)
        
        return AgentConfiguration(
            name=name,
            agent_type=agent_type,
            specialization=specialization,
            system_message=template.system_message,
            llm_config=llm_config,
            max_consecutive_auto_reply=10,
            human_input_mode="NEVER",
            code_execution_config={"use_docker": False},
            capabilities=template.capabilities,
            dependencies=[]
        )

    def _get_agent_capabilities(self, agent_type: AgentType, specialization: str) -> List[str]:
        """Définit les capacités de base d'un agent."""
        base_capabilities = {
            AgentType.DEVELOPER: ["code_writing", "debugging", "testing"],
            AgentType.ARCHITECT: ["system_design", "pattern_recognition"],
            AgentType.ANALYZER: ["code_analysis", "quality_metrics"],
            AgentType.COORDINATOR: ["task_planning", "progress_tracking"],
            AgentType.TESTER: ["test_design", "test_automation"],
            AgentType.REVIEWER: ["code_review", "standard_enforcement"]
        }
        return base_capabilities.get(agent_type, [])