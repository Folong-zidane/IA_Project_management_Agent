from dataclasses import asdict
import json
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional, Type
import autogen

from agents.specialized_agents import BaseSpecializedAgent


from .prompt_manager import ModularPromptManager
from persistence.database import DatabaseManager
from persistence.models import Project, Agent, Task  # Utiliser les modèles de persistance
from core.contextual_memory_manager import ContextualMemoryManager 
from core.models import AgentConfiguration, AgentType, ProjectMetadata, ComponentType, CodeSnapshot
from agents.specialized import (
    DeveloperAgent, ArchitectAgent, AnalyzerAgent, 
    CoordinatorAgent, TesterAgent, ReviewerAgent
)

class DynamicAgentFactory:
    """Factory pour créer et gérer des agents dynamiquement"""
    
    def __init__(self, db_manager: DatabaseManager, memory_manager: ContextualMemoryManager, prompt_manager: ModularPromptManager, config: Dict[str, Any]):
        self.db_manager = db_manager
        self.memory_manager = memory_manager
        self.prompt_manager = prompt_manager
        self.config = config
    # --- FIN DE LA CORRECTION (1) ---

        self.agent_classes = {
            "developer": DeveloperAgent,
            "architect": ArchitectAgent,
            "analyzer": AnalyzerAgent,
            "coordinator": CoordinatorAgent,
            "tester": TesterAgent,
            "reviewer": ReviewerAgent
        }
        
        # S'assurer qu'une configuration LLM de base existe
        if "llm_config" not in self.config or not self.config.get("llm_config"):
            self.config["llm_config"] = {
                "config_list": [{"model": "gpt-4"}],
                "temperature": 0.7,
            }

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
            name = f"{agent_type}_{uuid.uuid4().hex[:8]}"

        # --- DÉBUT DE LA CORRECTION (2) : Créer une configuration AgentConfiguration complète ---
        # Cette partie était manquante et est cruciale.
        agent_config_obj = AgentConfiguration(
            name=name,
            agent_type=AgentType(agent_type),
            specialization=specialization,
            system_message=f"You are an expert {agent_type} specializing in {specialization}.",
            llm_config=self.config.get("llm_config", {}),
            max_consecutive_auto_reply=10,
            human_input_mode="NEVER",
            code_execution_config={"use_docker": False},
            capabilities=[],
            dependencies=[]
        )
        # --- FIN DE LA CORRECTION (2) ---

        # --- DÉBUT DE LA CORRECTION (3) : Passer les bons arguments au constructeur de l'agent ---
        agent_instance = agent_class(
            name=name,
            config=agent_config_obj,
            db_manager=self.db_manager,
            memory_manager=self.memory_manager,
            prompt_manager=self.prompt_manager,
            project_id=project_id
        )
        # --- FIN DE LA CORRECTION (3) ---
        
        return agent_instance
    
    
    def _generate_agent_name(self, agent_type: AgentType, specialization: str) -> str:
        """Génère un nom unique pour l'agent"""
        base_name = agent_type.value.capitalize()
        if specialization:
            base_name += f"_{specialization.replace(' ', '_')}"
        
        # Ajouter un identifiant unique
        unique_id = str(uuid.uuid4())[:8]
        return f"{base_name}_{unique_id}"
    
    
        
    def _generate_system_message(self, agent_type: AgentType, specialization: str) -> str:
        """Génère le message système pour l'agent"""
        
        base_messages = {
            AgentType.DEVELOPER: f"""Tu es un développeur {specialization} expert. 
            Tes responsabilités incluent:
            - Écrire du code de haute qualité
            - Implémenter les fonctionnalités demandées
            - Respecter les bonnes pratiques de développement
            - Collaborer efficacement avec l'équipe
            - Documenter ton code
            
            Tu dois toujours fournir du code fonctionnel, testé et bien documenté.""",
            
            AgentType.ARCHITECT: f"""Tu es un architecte logiciel expert spécialisé en {specialization}.
            Tes responsabilités incluent:
            - Concevoir l'architecture globale du système
            - Définir les patterns et standards techniques
            - Assurer la scalabilité et la maintenabilité
            - Guider les décisions techniques de l'équipe
            - Identifier et résoudre les problèmes architecturaux
            
            Tu dois toujours privilégier les solutions robustes et évolutives.""",
            
            AgentType.ANALYZER: f"""Tu es un analyste de code expert spécialisé en {specialization}.
            Tes responsabilités incluent:
            - Analyser la qualité du code
            - Identifier les problèmes de performance
            - Détecter les vulnérabilités de sécurité
            - Proposer des améliorations
            - Générer des rapports d'analyse détaillés
            
            Tu dois fournir des analyses précises et des recommandations actionables.""",
            
            AgentType.COORDINATOR: f"""Tu es un coordinateur de projet expert.
            Tes responsabilités incluent:
            - Orchestrer le travail de l'équipe d'agents
            - Planifier et prioriser les tâches
            - Résoudre les conflits et blocages
            - Assurer la communication entre agents
            - Suivre l'avancement du projet
            
            Tu dois maintenir une vision globale et faciliter la collaboration.""",
            
            AgentType.TESTER: f"""Tu es un expert en tests spécialisé en {specialization}.
            Tes responsabilités incluent:
            - Concevoir des stratégies de test complètes
            - Écrire des tests automatisés
            - Effectuer des tests manuels quand nécessaire
            - Identifier et reporter les bugs
            - Assurer la qualité du produit final
            
            Tu dois garantir une couverture de test optimale.""",
            
            AgentType.REVIEWER: f"""Tu es un expert en revue de code spécialisé en {specialization}.
            Tes responsabilités incluent:
            - Réviser le code pour la qualité et les standards
            - Identifier les problèmes potentiels
            - Proposer des améliorations
            - Assurer la cohérence du code base
            - Mentorer l'équipe sur les bonnes pratiques
            
            Tu dois maintenir des standards élevés de qualité."""
        }
        
        return base_messages.get(agent_type, "Tu es un agent expert dans ton domaine.")
    
    def _deserialize_field(self, data: Optional[str], default_value: Union[List, Dict]) -> Union[List, Dict]:
        """Aide à désérialiser en toute sécurité un champ JSON depuis la base de données."""
        if isinstance(data, str):
            try:
                return json.loads(data)
            except json.JSONDecodeError:
                return default_value
        return default_value

    def _get_or_create_agent_config(self, agent_name: str, agent_type: AgentType,
                                  specialization: str, custom_config: Optional[Dict]) -> AgentConfiguration:
        """Récupère ou crée une configuration d'agent de manière robuste."""
        
        # Essayer de charger la configuration depuis la base de données
        config_dict = self.db_manager.load_agent_configuration(agent_name)
        
        if config_dict:
            try:
                # Reconstruire l'objet AgentConfiguration à partir du dictionnaire de la BDD
                return AgentConfiguration(
                    name=config_dict['name'],
                    agent_type=AgentType(config_dict['agent_type']),
                    specialization=config_dict['specialization'],
                    system_message=config_dict['system_message'],
                    llm_config=self._deserialize_field(config_dict.get('llm_config'), default_value={}),
                    max_consecutive_auto_reply=config_dict.get('max_consecutive_auto_reply', 10),
                    human_input_mode=config_dict.get('human_input_mode', "NEVER"),
                    code_execution_config=self._deserialize_field(config_dict.get('code_execution_config'), default_value={}),
                    capabilities=self._deserialize_field(config_dict.get('capabilities'), default_value=[]),
                    dependencies=self._deserialize_field(config_dict.get('dependencies'), default_value=[])
                )
            except (KeyError, TypeError, ValueError) as e:
                print(f"Avertissement: Impossible de charger la config pour {agent_name}, une nouvelle sera créée. Erreur: {e}")

        # Si la configuration n'existe pas ou si le chargement a échoué, en créer une nouvelle.
        print(f"Aucune configuration valide trouvée pour {agent_name}. Création d'une nouvelle configuration.")
        config = AgentConfiguration(
            name=agent_name,
            agent_type=agent_type,
            specialization=specialization,
            system_message=self._generate_system_message(agent_type, specialization),
            llm_config=custom_config.get('llm_config', self.default_llm_config) if custom_config else self.default_llm_config,
            max_consecutive_auto_reply=custom_config.get('max_consecutive_auto_reply', 10) if custom_config else 10,
            human_input_mode=custom_config.get('human_input_mode', "NEVER") if custom_config else "NEVER",
            code_execution_config=custom_config.get('code_execution_config', {"use_docker": False}) if custom_config else {"use_docker": False},
            capabilities=self._get_agent_capabilities(agent_type, specialization),
            dependencies=self._get_agent_dependencies(agent_type)
        )
        
        # Préparer le dictionnaire pour la sauvegarde en base de données
        config_to_save = asdict(config)
        config_to_save['agent_type'] = config.agent_type.value # Convertir l'Enum en sa valeur string
        
        # Sauvegarder la nouvelle configuration
        self.db_manager.save_agent_configuration(config_to_save)
        
        return config


    def _get_agent_capabilities(self, agent_type: AgentType, specialization: str) -> List[str]:
        """Définit les capacités d'un agent selon son type"""
        
        base_capabilities = {
            AgentType.DEVELOPER: [
                "code_writing", "debugging", "refactoring", "documentation",
                "version_control", "testing", "problem_solving"
            ],
            AgentType.ARCHITECT: [
                "system_design", "pattern_recognition", "scalability_planning",
                "technology_selection", "documentation", "mentoring"
            ],
            AgentType.ANALYZER: [
                "code_analysis", "performance_analysis", "security_analysis",
                "quality_metrics", "reporting", "recommendation_generation"
            ],
            AgentType.COORDINATOR: [
                "task_planning", "resource_allocation", "conflict_resolution",
                "progress_tracking", "communication", "decision_making"
            ],
            AgentType.TESTER: [
                "test_design", "test_automation", "manual_testing",
                "bug_reporting", "quality_assurance", "test_documentation"
            ],
            AgentType.REVIEWER: [
                "code_review", "quality_assessment", "standard_enforcement",
                "mentoring", "feedback_provision", "best_practices"
            ]
        }
        
        capabilities = base_capabilities.get(agent_type, [])
        
        # Ajouter des capacités spécialisées
        if specialization:
            spec_lower = specialization.lower()
            if "frontend" in spec_lower:
                capabilities.extend(["ui_development", "responsive_design", "accessibility"])
            elif "backend" in spec_lower:
                capabilities.extend(["api_development", "database_design", "server_optimization"])
            elif "fullstack" in spec_lower:
                capabilities.extend(["full_stack_development", "integration", "deployment"])
            elif "mobile" in spec_lower:
                capabilities.extend(["mobile_development", "platform_optimization", "app_store_deployment"])
            elif "devops" in spec_lower:
                capabilities.extend(["ci_cd", "infrastructure", "monitoring", "deployment_automation"])
        
        return list(set(capabilities))  # Supprimer les doublons
    
    def _get_agent_dependencies(self, agent_type: AgentType) -> List[str]:
        """Définit les dépendances d'un agent"""
        
        dependencies = {
            AgentType.DEVELOPER: ["code_execution", "file_system", "version_control"],
            AgentType.ARCHITECT: ["documentation_tools", "diagramming", "analysis_tools"],
            AgentType.ANALYZER: ["static_analysis_tools", "profiling_tools", "security_scanners"],
            AgentType.COORDINATOR: ["project_management_tools", "communication_tools"],
            AgentType.TESTER: ["testing_frameworks", "automation_tools", "reporting_tools"],
            AgentType.REVIEWER: ["code_analysis_tools", "documentation_tools"]
        }
        
        return dependencies.get(agent_type, [])
    
    def _instantiate_agent(self, config: AgentConfiguration, project_id: str):
        """Instancie l'agent selon sa configuration"""
        
        agent_class = self.agent_classes.get(config.agent_type)
        if not agent_class:
            raise ValueError(f"Type d'agent non supporté: {config.agent_type}")
        
        # Créer l'instance avec les dépendances
        agent_instance = agent_class(
            name=config.name,
            config=config,
            db_manager=self.db_manager,
            memory_manager=self.memory_manager,
            prompt_manager=self.prompt_manager,
            project_id=project_id
        )
        
        return agent_instance
    
    def get_agent(self, agent_name: str):
        """Récupère un agent actif"""
        if agent_name not in self.active_agents:
            raise ValueError(f"Agent {agent_name} non trouvé ou inactif")
        
        # Mettre à jour la dernière activité
        self.active_agents[agent_name]['last_activity'] = datetime.now()
        
        return self.active_agents[agent_name]['instance']
    
    def list_active_agents(self, project_id: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Liste les agents actifs, optionnellement filtrés par projet"""
        
        agents = []
        for agent_name, agent_data in self.active_agents.items():
            if project_id is None or agent_data['project_id'] == project_id:
                agents.append({
                    'name': agent_name,
                    'type': agent_data['config'].agent_type.value,
                    'specialization': agent_data['config'].specialization,
                    'project_id': agent_data['project_id'],
                    'created_at': agent_data['created_at'],
                    'last_activity': agent_data['last_activity'],
                    'capabilities': agent_data['config'].capabilities
                })
        
        return agents
    
    def remove_agent(self, agent_name: str) -> bool:
        """Supprime un agent actif"""
        if agent_name not in self.active_agents:
            return False
        
        agent_data = self.active_agents[agent_name]
        project_id = agent_data['project_id']
        
        # Mettre à jour le contexte
        self.memory_manager.update_context(agent_name, project_id, {
            'agent_removed': True,
            'action': 'agent_termination',
            'details': {'reason': 'manual_removal'}
        })
        
        # Supprimer de la liste active
        del self.active_agents[agent_name]
        
        print(f"🗑️ Agent {agent_name} supprimé")
        return True
    
    def create_project_team(self, project: Project, team_composition: Optional[Dict[str, int]] = None) -> List[str]:
        """
        Crée une équipe d'agents pour un projet et met à jour l'objet projet.
        
        Args:
            project: L'objet Project (modèle SQLAlchemy de `persistence.models`) à mettre à jour.
            team_composition: La composition de l'équipe souhaitée.
        """
        
        # Créer un dataclass ProjectMetadata à partir du modèle SQLAlchemy pour la logique interne
        project_metadata = ProjectMetadata(
            id=str(project.id),
            name=str(project.name),
            description=str(project.description),
            project_type=project.project_type,
            tech_stack=project.tech_stack,
            current_phase=project.current_phase,
            completion_percentage=project.completion_percentage,
            agents_involved=project.agents_involved,
            file_structure=project.file_structure,
            requirements=project.requirements
        )

        if team_composition is None:
            team_composition = self._suggest_team_composition(project_metadata)
        
        created_agents = []
        for agent_type_str, count in team_composition.items():
            try:
                agent_type = AgentType(agent_type_str)
                for i in range(count):
                    specialization = self._determine_specialization(project_metadata, agent_type, i)
                    agent_name = self.create_agent(agent_type, str(project.id), specialization)
                    created_agents.append(agent_name)
            except ValueError:
                print(f"⚠️ Type d'agent non reconnu: {agent_type_str}")
        
        # CORRECTION 3: Mettre à jour l'objet Project (modèle SQLAlchemy)
        project.agents_involved = created_agents
        
        # CORRECTION 4: Sauvegarder l'objet projet du bon type
        self.db_manager.save_project(project)
        
        print(f"👥 Équipe de {len(created_agents)} agents créée pour le projet {project.name}")
        return created_agents
    def _suggest_team_composition(self, project: ProjectMetadata) -> Dict[str, int]:
        """Suggère une composition d'équipe basée sur le projet"""
        
        base_composition = {
            "coordinator": 1,  # Toujours un coordinateur
        }
        
        # Composition basée sur le type de projet
        if project.project_type == "web_app":
            base_composition.update({
                "developer": 2,  # Frontend + Backend
                "architect": 1,
                "tester": 1,
                "reviewer": 1
            })
        elif project.project_type == "mobile_app":
            base_composition.update({
                "developer": 2,  # iOS + Android ou React Native
                "architect": 1,
                "tester": 1,
                "reviewer": 1
            })
        elif project.project_type == "api":
            base_composition.update({
                "developer": 1,
                "architect": 1,
                "tester": 1,
                "analyzer": 1
            })
        elif project.project_type == "data_analysis":
            base_composition.update({
                "developer": 1,
                "analyzer": 2,
                "reviewer": 1
            })
        else:
            # Configuration par défaut
            base_composition.update({
                "developer": 1,
                "architect": 1,
                "tester": 1
            })
        
        # Ajuster selon la complexité (basée sur les exigences)
        complexity_score = self._calculate_project_complexity(project)
        if complexity_score > 0.7:
            # Projet complexe - ajouter des agents
            base_composition["developer"] += 1
            base_composition["analyzer"] = base_composition.get("analyzer", 0) + 1
        
        return base_composition

    
    
    def _calculate_project_complexity(self, project: ProjectMetadata) -> float:
        """Calcule un score de complexité du projet (0.0 à 1.0)"""
        score = 0.0
        
        # Complexité basée sur la stack technologique
        tech_complexity = {
            'react': 0.1, 'vue': 0.1, 'angular': 0.15,
            'node': 0.1, 'python': 0.05, 'java': 0.15,
            'docker': 0.1, 'kubernetes': 0.2,
            'microservices': 0.2, 'graphql': 0.1,
            'machine_learning': 0.3, 'ai': 0.3
        }
        
        for tech in project.tech_stack:
            score += tech_complexity.get(tech.lower(), 0.05)
        
        # Complexité basée sur les exigences
        requirements = project.requirements
        if isinstance(requirements, dict):
            if requirements.get('real_time', False):
                score += 0.2
            if requirements.get('high_availability', False):
                score += 0.15
            if requirements.get('scalability', False):
                score += 0.1
            if requirements.get('security_critical', False):
                score += 0.15
        
        return min(score, 1.0)
    
    def _determine_specialization(self, project: ProjectMetadata, agent_type: AgentType, index: int) -> str:
        """Détermine la spécialisation d'un agent"""
        
        specializations = {
            AgentType.DEVELOPER: self._get_developer_specializations(project),
            AgentType.ARCHITECT: ["System Architecture", "Software Architecture"],
            AgentType.ANALYZER: ["Code Quality", "Performance", "Security"],
            AgentType.TESTER: ["Unit Testing", "Integration Testing", "E2E Testing"],
            AgentType.REVIEWER: ["Code Review", "Security Review", "Architecture Review"],
            AgentType.COORDINATOR: ["Project Management", "Technical Coordination"]
        }
        
        agent_specializations = specializations.get(agent_type, ["General"])
        
        # Retourner la spécialisation selon l'index
        if index < len(agent_specializations):
            return agent_specializations[index]
        else:
            return agent_specializations[0]  # Par défaut
    
    def _get_developer_specializations(self, project: ProjectMetadata) -> List[str]:
        """Détermine les spécialisations de développeur nécessaires"""
        
        specializations = []
        
        if project.project_type == "web_app":
            if "react" in project.tech_stack or "vue" in project.tech_stack:
                specializations.append("Frontend")
            if "node" in project.tech_stack or "python" in project.tech_stack:
                specializations.append("Backend")
            if "fullstack" in project.tech_stack:
                specializations.append("Fullstack")
        elif project.project_type == "mobile_app":
            if "react_native" in project.tech_stack:
                specializations.append("React Native")
            elif "flutter" in project.tech_stack:
                specializations.append("Flutter")
            else:
                specializations.extend(["iOS", "Android"])
        elif project.project_type == "api":
            specializations.append("API Development")
        else:
            specializations.append("General Development")
        
        return specializations if specializations else ["General Development"]
    
    def optimize_team_performance(self, project_id: str) -> Dict[str, Any]:
        """Optimise les performances de l'équipe"""
        
        project_agents = [name for name, data in self.active_agents.items() 
                         if data['project_id'] == project_id]
        
        optimization_report = {
            'total_agents': len(project_agents),
            'performance_metrics': {},
            'recommendations': [],
            'rebalancing_suggestions': []
        }
        
        # Analyser les performances de chaque agent
        for agent_name in project_agents:
            memory = self.memory_manager.get_context(agent_name, project_id)
            metrics = memory.get('performance_metrics', {}) # Utiliser .get()
            
            optimization_report['performance_metrics'][agent_name] = {
                'success_rate': metrics.get('success_rate', 0.0),
                'avg_execution_time': metrics.get('avg_execution_time', 0.0),
                'total_tasks': metrics.get('total_tasks', 0)
            }
            
            # Générer des recommandations
            if metrics.get('success_rate', 1.0) < 0.7:
                optimization_report['recommendations'].append(
                    f"Agent {agent_name}: Taux de succès faible ({metrics.get('success_rate', 0):.1%})"
                )
            
            if metrics.get('avg_execution_time', 0) > 300:  # Plus de 5 minutes
                optimization_report['recommendations'].append(
                    f"Agent {agent_name}: Temps d'exécution élevé ({metrics.get('avg_execution_time', 0):.1f}s)"
                )
        
        # Suggestions de rééquilibrage
        if len(project_agents) < 3:
            optimization_report['rebalancing_suggestions'].append(
                "Équipe petite - Considérer l'ajout d'agents spécialisés"
            )
        elif len(project_agents) > 8:
            optimization_report['rebalancing_suggestions'].append(
                "Équipe importante - Risque de sur-coordination"
            )
        
        return optimization_report
    
    def cleanup_inactive_agents(self, hours_inactive: int = 24) -> int:
        """Nettoie les agents inactifs"""
        
        current_time = datetime.now()
        cutoff_time = current_time.timestamp() - (hours_inactive * 3600)
        inactive_agents = []
        
        for agent_name, agent_data in self.active_agents.items():
            if agent_data['last_activity'].timestamp() < cutoff_time:
                inactive_agents.append(agent_name)
        
        # Supprimer les agents inactifs
        for agent_name in inactive_agents:
            self.remove_agent(agent_name)
        
        print(f"🧹 {len(inactive_agents)} agents inactifs supprimés")
        return len(inactive_agents)