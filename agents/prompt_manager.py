from datetime import datetime
from typing import Dict, List, Any, Optional
import json

from core.contextual_memory_manager import ContextualMemoryManager 
from core.models import ProjectMetadata, AgentType

class ModularPromptManager:
    """Gestionnaire de prompts modulaires et dynamiques"""
    
    def __init__(self, memory_manager: ContextualMemoryManager):
        self.memory_manager = memory_manager
        self.prompt_templates = self._load_prompt_templates()
        self.context_cache = {}
    
    def _load_prompt_templates(self) -> Dict[str, str]:
        """Charge les templates de prompts pour chaque type d'agent"""
        return {
            "developer_base": """Tu es un développeur {specialization} expert travaillant sur le projet "{project_name}".

🎯 CONTEXTE DU PROJET:
- Type: {project_type}
- Technologies: {tech_stack}
- Phase actuelle: {current_phase}
- Progression: {completion_percentage}%

📁 STRUCTURE ACTUELLE:
{file_structure}

🔗 FICHIERS PERTINENTS:
{relevant_files}

📋 DÉPENDANCES:
{dependencies}

📈 HISTORIQUE RÉCENT:
{recent_actions}

🎯 FOCUS ACTUEL: {current_focus}

💡 MÉTRIQUES DE PERFORMANCE:
{performance_metrics}
""",
            
            "architect_base": """Tu es un architecte logiciel expert pour le projet "{project_name}".

🏗️ ARCHITECTURE ACTUELLE:
{current_architecture}

🎯 CONTRAINTES TECHNIQUES:
{technical_constraints}

📐 PATTERNS UTILISÉS:
{design_patterns}

🔧 STACK TECHNOLOGIQUE:
{tech_stack}

📊 MÉTRIQUES QUALITÉ:
{quality_metrics}

🎯 OBJECTIFS ARCHITECTURAUX:
{architectural_goals}
""",
            
            "analyzer_base": """Tu es un analyste de code expert pour le projet "{project_name}".

🔍 ANALYSE REQUISE:
- Type de projet: {project_type}
- Fichiers à analyser: {files_to_analyze}
- Métriques ciblées: {target_metrics}

📊 HISTORIQUE D'ANALYSE:
{analysis_history}

🎯 CRITÈRES DE QUALITÉ:
{quality_criteria}

⚠️ PROBLÈMES IDENTIFIÉS:
{identified_issues}
""",
            
            "coordinator_base": """Tu es un coordinateur de projet expert pour "{project_name}".

👥 ÉQUIPE ACTIVE:
{active_agents}

📋 TÂCHES EN COURS:
{current_tasks}

🎯 OBJECTIFS DU SPRINT:
{sprint_objectives}

📈 PROGRESSION GLOBALE:
{overall_progress}

⚠️ BLOCAGES IDENTIFIÉS:
{identified_blockers}

🔄 PROCHAINES ÉTAPES:
{next_steps}
""",
            
            "tester_base": """Tu es un expert en tests pour le projet "{project_name}".

🧪 STRATÉGIE DE TESTS:
{testing_strategy}

📊 COUVERTURE ACTUELLE:
{test_coverage}

🔍 COMPOSANTS À TESTER:
{components_to_test}

⚠️ RISQUES IDENTIFIÉS:
{testing_risks}

📋 TYPES DE TESTS REQUIS:
{required_test_types}
""",
            
            "reviewer_base": """Tu es un expert en revue de code pour le projet "{project_name}".

🔍 FICHIERS À RÉVISER:
{files_to_review}

📏 STANDARDS DE QUALITÉ:
{quality_standards}

⚠️ POINTS D'ATTENTION:
{review_focus_points}

📊 MÉTRIQUES DE QUALITÉ:
{quality_metrics}

🎯 CRITÈRES D'ACCEPTATION:
{acceptance_criteria}
""",
            
            "context_update": """
🔄 MISE À JOUR DU CONTEXTE:

📁 Nouveaux fichiers:
{new_files}

🔧 Modifications récentes:
{recent_changes}

🔗 Impact sur les dépendances:
{dependency_impact}

⚠️ Changements cassants détectés:
{breaking_changes}

📊 Score d'impact: {impact_score}/1.0
""",
            
            "task_specific": """
🎯 TÂCHE SPÉCIFIQUE:
{task_description}

📋 EXIGENCES:
{requirements}

🔧 CONTRAINTES:
{constraints}

📁 FICHIERS CONCERNÉS:
{affected_files}

⏰ PRIORITÉ: {priority}

✅ CRITÈRES DE SUCCÈS:
{success_criteria}
""",
            
            "collaboration": """
👥 COLLABORATION REQUISE:

🤝 Agents impliqués:
{involved_agents}

🎯 Objectif commun:
{common_objective}

📋 Répartition des rôles:
{role_distribution}

🔄 Flux de travail:
{workflow}

📊 Métriques de succès:
{success_metrics}
"""
        }
    
    def generate_dynamic_prompt(self, agent_name: str, agent_type: AgentType, 
                               project_id: str, task_description: str = "",
                               specialization: str = "", **kwargs) -> str:
        """Génère un prompt dynamique basé sur le contexte"""
        
        try:
            # Récupérer le contexte de l'agent
            agent_context = self.memory_manager.get_context(agent_name, project_id)
            
            # Récupérer le contexte global du projet
            project_context = self.memory_manager.get_project_context(project_id)
            
            if not project_context:
                # CORRECTION: Créer un contexte par défaut si aucun n'est trouvé
                project_context = {
                    'project_metadata': {
                        'name': f'Project_{project_id}',
                        'project_type': 'unknown',
                        'tech_stack': ['unknown'],
                        'current_phase': 'development',
                        'completion_percentage': 0.0,
                        'file_structure': {},
                        'agents_involved': []
                    },
                    'file_snapshots': {}
                }
                print(f"Warning: No project context found for {project_id}, using default")
            
            # Sélectionner le template approprié
            template_key = f"{agent_type.value}_base"
            if template_key not in self.prompt_templates:
                template_key = "developer_base"
            
            template = self.prompt_templates[template_key]
            
            # Construire le contexte dynamique
            prompt_context = self._build_prompt_context(
                agent_context, project_context, specialization, **kwargs
            )
            
            # Générer le prompt de base
            try:
                base_prompt = template.format(**prompt_context)
            except KeyError as e:
                print(f"Erreur de template: clé manquante {e}")
                # CORRECTION: Utiliser un prompt de base simple en cas d'erreur
                base_prompt = f"""Tu es un agent {agent_type.value} travaillant sur le projet {project_context.get('project_metadata', {}).get('name', 'Unknown')}.

Contexte disponible:
- Agent: {agent_name}
- Spécialisation: {specialization or 'généraliste'}
- Projet: {project_id}

Tâche à accomplir: {task_description or 'Tâche non spécifiée'}
"""
            
            # Ajouter la tâche spécifique si fournie
            if task_description:
                task_prompt = self._build_task_prompt(task_description, **kwargs)
                base_prompt += f"\n\n{task_prompt}"
            
            # Ajouter les instructions de collaboration si nécessaire
            if kwargs.get('collaboration_mode'):
                collab_prompt = self._build_collaboration_prompt(**kwargs)
                base_prompt += f"\n\n{collab_prompt}"
            
            return base_prompt
            
        except Exception as e:
            print(f"Error generating dynamic prompt: {e}")
            # CORRECTION: Retourner un prompt de base en cas d'erreur critique
            return f"""Tu es un agent {agent_type.value} ({agent_name}) travaillant sur le projet {project_id}.

Tâche: {task_description or 'Tâche de développement générale'}

Veuillez procéder avec les meilleures pratiques de votre domaine d'expertise.
"""
    
    def _build_prompt_context(self, agent_context, project_context, 
                            specialization: str, **kwargs) -> Dict[str, str]:
        """Construit le contexte pour le prompt"""
        
        try:
            # CORRECTION: Gestion sûre de project_metadata
            project_meta = project_context.get('project_metadata', {})
            
            # Valeurs par défaut si les clés sont manquantes
            context = {
                # Informations de base du projet
                "project_name": project_meta.get('name', 'Unknown Project'),
                "project_type": project_meta.get('project_type', 'unknown'),
                "tech_stack": ", ".join(project_meta.get('tech_stack', ['unknown'])),
                "current_phase": project_meta.get('current_phase', 'development'),
                "completion_percentage": f"{project_meta.get('completion_percentage', 0.0):.1f}",
                "specialization": specialization or "généraliste",
                
                # Contexte de l'agent
                "current_focus": agent_context.get('agent_state', {}).get('current_focus', 'Aucun focus spécifique'),
                "recent_actions": self._format_recent_actions(agent_context.get('agent_memory', {}).get('actions', [])),
                "relevant_files": self._format_relevant_files(agent_context.get('relevant_files', []), project_context),
                "dependencies": self._format_dependencies(agent_context.get('interdependencies', [])),
                "performance_metrics": self._format_performance_metrics(agent_context.get('agent_state', {}).get('performance_metrics', {})),
                
                # Structure du projet
                "file_structure": self._format_file_structure(project_meta.get('file_structure', {})),
                
                # Contexte spécialisé selon le type d'agent
                "current_architecture": self._extract_architecture_info(project_context),
                "technical_constraints": self._extract_constraints(project_context),
                "design_patterns": self._extract_design_patterns(project_context),
                "quality_metrics": self._extract_quality_metrics(project_context),
                "architectural_goals": self._extract_architectural_goals(project_context),
                
                # Pour l'analyste
                "files_to_analyze": kwargs.get('files_to_analyze', 'Tous les fichiers du projet'),
                "target_metrics": kwargs.get('target_metrics', 'Métriques de qualité standard'),
                "analysis_history": self._format_analysis_history(agent_context),
                "quality_criteria": kwargs.get('quality_criteria', 'Standards de l\'industrie'),
                "identified_issues": self._extract_identified_issues(project_context),
                
                # Pour le coordinateur
                "active_agents": self._format_active_agents(project_meta.get('agents_involved', [])),
                "current_tasks": kwargs.get('current_tasks', 'Aucune tâche spécifique'),
                "sprint_objectives": kwargs.get('sprint_objectives', 'Objectifs non définis'),
                "overall_progress": f"{project_meta.get('completion_percentage', 0.0):.1f}%",
                "identified_blockers": kwargs.get('identified_blockers', 'Aucun blocage identifié'),
                "next_steps": kwargs.get('next_steps', 'À définir selon les priorités'),
                
                # Pour le testeur
                "testing_strategy": kwargs.get('testing_strategy', 'Stratégie de tests à définir'),
                "test_coverage": kwargs.get('test_coverage', 'Couverture non mesurée'),
                "components_to_test": kwargs.get('components_to_test', 'Tous les composants'),
                "testing_risks": kwargs.get('testing_risks', 'Risques à évaluer'),
                "required_test_types": kwargs.get('required_test_types', 'Tests unitaires, int��gration, e2e'),
                
                # Pour le reviewer
                "files_to_review": kwargs.get('files_to_review', 'Fichiers modifiés récemment'),
                "quality_standards": kwargs.get('quality_standards', 'Standards de l\'équipe'),
                "review_focus_points": kwargs.get('review_focus_points', 'Sécurité, performance, maintenabilité'),
                "acceptance_criteria": kwargs.get('acceptance_criteria', 'Critères de qualité standard')
            }
            
            return context
            
        except Exception as e:
            print(f"Error building prompt context: {e}")
            # Retourner un contexte minimal en cas d'erreur
            return {
                "project_name": "Unknown Project",
                "project_type": "unknown",
                "tech_stack": "unknown",
                "current_phase": "development",
                "completion_percentage": "0.0",
                "specialization": specialization or "généraliste",
                "current_focus": "Error retrieving context",
                "recent_actions": "Aucune action récente",
                "relevant_files": "Aucun fichier spécifiquement pertinent",
                "dependencies": "Aucune dépendance spécifique identifiée",
                "performance_metrics": "Métriques non disponibles",
                "file_structure": "Structure non définie"
            }
    
    def _format_recent_actions(self, actions: List[Dict[str, Any]]) -> str:
        """Formate les actions récentes"""
        if not actions:
            return "Aucune action récente"
        
        formatted = []
        for action in actions[-5:]:  # 5 dernières actions
            if isinstance(action, dict):
                content = action.get('content', {})
                if isinstance(content, dict):
                    action_desc = content.get('action', content.get('description', 'Action inconnue'))
                else:
                    action_desc = str(content)
                timestamp = action.get('timestamp', 'Unknown')
                formatted.append(f"- [{timestamp}] {action_desc}")
            else:
                formatted.append(f"- {str(action)}")
        
        return "\n".join(formatted)
    
    def _format_relevant_files(self, files: List[str], project_context: Dict) -> str:
        """Formate les fichiers pertinents avec leur contexte"""
        if not files:
            return "Aucun fichier spécifiquement pertinent"
        
        formatted = []
        file_snapshots = project_context.get('file_snapshots', {})
        
        for file_path in files[:10]:  # Limiter à 10 fichiers
            if file_path in file_snapshots:
                snapshot = file_snapshots[file_path]
                size = len(str(snapshot.get('content', '')))
                component_type = snapshot.get('component_type', 'unknown')
                formatted.append(f"- {file_path} ({component_type}, {size} chars)")
            else:
                formatted.append(f"- {file_path} (fichier non trouvé)")
        
        if len(files) > 10:
            formatted.append(f"... et {len(files) - 10} autres fichiers")
        
        return "\n".join(formatted)
    
    def _format_dependencies(self, deps: List[Dict[str, Any]]) -> str:
        """Formate les dépendances"""
        if not deps:
            return "Aucune dépendance spécifique identifiée"
        
        formatted = []
        for dep in deps[:5]:  # Limiter à 5
            if isinstance(dep, dict):
                file_path = dep.get('file_path', 'Unknown file')
                formatted.append(f"- {file_path}")
            else:
                formatted.append(f"- {str(dep)}")
        
        return "\n".join(formatted) if formatted else "Dépendances en cours d'analyse"
    
    def _format_performance_metrics(self, metrics: Dict[str, Any]) -> str:
        """Formate les métriques de performance"""
        if not metrics:
            return "Métriques non disponibles"
        
        formatted = []
        for key, value in metrics.items():
            if key == 'avg_execution_time':
                formatted.append(f"- Temps d'exécution moyen: {value:.2f}s")
            elif key == 'success_rate':
                formatted.append(f"- Taux de succès: {value:.1%}")
            elif key == 'total_tasks':
                formatted.append(f"- Tâches complétées: {int(value)}")
            else:
                formatted.append(f"- {key}: {value}")
        
        return "\n".join(formatted)
    
    def _format_file_structure(self, structure: Dict[str, Any]) -> str:
        """Formate la structure des fichiers"""
        if not structure:
            return "Structure non définie"
        
        def format_tree(node, prefix="", is_last=True):
            if isinstance(node, dict):
                items = list(node.items())
                result = []
                for i, (key, value) in enumerate(items):
                    is_last_item = i == len(items) - 1
                    current_prefix = "└── " if is_last_item else "├── "
                    result.append(f"{prefix}{current_prefix}{key}")
                    
                    if isinstance(value, dict) and value:
                        extension = "    " if is_last_item else "│   "
                        result.append(format_tree(value, prefix + extension, is_last_item))
                
                return "\n".join(filter(None, result))
            else:
                return ""
        
        return format_tree(structure)
    
    def _extract_architecture_info(self, project_context: Dict) -> str:
        """Extrait les informations d'architecture"""
        # Analyser les fichiers pour déduire l'architecture
        file_snapshots = project_context.get('file_snapshots', {})
        
        architecture_info = []
        
        # Détecter les patterns architecturaux
        has_mvc = any('controller' in path.lower() or 'model' in path.lower() or 'view' in path.lower() 
                     for path in file_snapshots.keys())
        if has_mvc:
            architecture_info.append("- Pattern MVC détecté")
        
        has_api = any('api' in path.lower() or 'endpoint' in path.lower() 
                     for path in file_snapshots.keys())
        if has_api:
            architecture_info.append("- Architecture API REST")
        
        has_microservices = any('service' in path.lower() for path in file_snapshots.keys())
        if has_microservices:
            architecture_info.append("- Architecture microservices")
        
        return "\n".join(architecture_info) if architecture_info else "Architecture à analyser"
    
    def _extract_constraints(self, project_context: Dict) -> str:
        """Extrait les contraintes techniques"""
        project_meta = project_context.get('project_metadata', {})
        
        constraints = []
        
        # Contraintes basées sur la stack technologique
        tech_stack = project_meta.get('tech_stack', [])
        if 'python' in tech_stack:
            constraints.append("- Compatibilité Python 3.8+")
        if 'javascript' in tech_stack:
            constraints.append("- Support navigateurs modernes")
        if 'react' in tech_stack:
            constraints.append("- Composants React fonctionnels")
        
        # Contraintes basées sur le type de projet
        project_type = project_meta.get('project_type', '')
        if project_type == 'web_app':
            constraints.append("- Responsive design requis")
            constraints.append("- Performance web optimisée")
        elif project_type == 'mobile_app':
            constraints.append("- Optimisation mobile")
            constraints.append("- Gestion hors-ligne")
        
        return "\n".join(constraints) if constraints else "Contraintes à définir"
    
    def _extract_design_patterns(self, project_context: Dict) -> str:
        """Extrait les patterns de design utilisés"""
        file_snapshots = project_context.get('file_snapshots', {})
        
        patterns = []
        
        # Analyser le code pour détecter les patterns
        for file_path, snapshot in file_snapshots.items():
            content = str(snapshot.get('content', '')).lower()
            
            if 'factory' in content:
                patterns.append("Factory Pattern")
            if 'singleton' in content:
                patterns.append("Singleton Pattern")
            if 'observer' in content:
                patterns.append("Observer Pattern")
            if 'strategy' in content:
                patterns.append("Strategy Pattern")
        
        unique_patterns = list(set(patterns))
        return "\n".join([f"- {pattern}" for pattern in unique_patterns]) if unique_patterns else "Patterns à identifier"
    
    def _extract_quality_metrics(self, project_context: Dict) -> str:
        """Extrait les métriques de qualité"""
        # Calculer des métriques basiques
        file_snapshots = project_context.get('file_snapshots', {})
        
        if not file_snapshots:
            return "Métriques non disponibles"
        
        total_files = len(file_snapshots)
        total_lines = sum(len(str(snapshot.get('content', '')).splitlines()) for snapshot in file_snapshots.values())
        avg_file_size = total_lines / total_files if total_files > 0 else 0
        
        metrics = [
            f"- Nombre de fichiers: {total_files}",
            f"- Lignes de code totales: {total_lines}",
            f"- Taille moyenne par fichier: {avg_file_size:.0f} lignes"
        ]
        
        return "\n".join(metrics)
    
    def _extract_architectural_goals(self, project_context: Dict) -> str:
        """Extrait les objectifs architecturaux"""
        project_meta = project_context.get('project_metadata', {})
        
        goals = []
        
        # Objectifs basés sur le type de projet
        project_type = project_meta.get('project_type', '')
        if project_type == 'web_app':
            goals.extend([
                "- Scalabilité horizontale",
                "- Performance optimisée",
                "- Sécurité renforcée"
            ])
        elif project_type == 'api':
            goals.extend([
                "- API RESTful cohérente",
                "- Documentation complète",
                "- Gestion d'erreurs robuste"
            ])
        elif project_type == 'mobile_app':
            goals.extend([
                "- Expérience utilisateur fluide",
                "- Optimisation batterie",
                "- Synchronisation données"
            ])
        
        # Objectifs généraux
        goals.extend([
            "- Code maintenable et lisible",
            "- Tests automatisés complets",
            "- Déploiement automatisé"
        ])
        
        return "\n".join(goals)
    
    def _format_analysis_history(self, agent_context) -> str:
        """Formate l'historique d'analyse"""
        actions = agent_context.get('agent_memory', {}).get('actions', [])
        analysis_actions = [a for a in actions if isinstance(a, dict) and 'analys' in str(a.get('content', {}).get('action', '')).lower()]
        
        if not analysis_actions:
            return "Aucune analyse précédente"
        
        formatted = []
        for action in analysis_actions[-3:]:  # 3 dernières analyses
            timestamp = action.get('timestamp', 'Unknown')
            content = action.get('content', {})
            details = content.get('details', content.get('description', 'No details'))
            formatted.append(f"- {timestamp}: {details}")
        
        return "\n".join(formatted)
    
    def _extract_identified_issues(self, project_context: Dict) -> str:
        """Extrait les problèmes identifiés"""
        # Analyser les diffs récents pour identifier les problèmes
        # Pour l'instant, retourner un placeholder
        return "Analyse des problèmes en cours..."
    
    def _format_active_agents(self, agents: List[str]) -> str:
        """Formate la liste des agents actifs"""
        if not agents:
            return "Aucun agent actif"
        
        return "\n".join([f"- {agent}" for agent in agents])
    
    def _build_task_prompt(self, task_description: str, **kwargs) -> str:
        """Construit le prompt spécifique à la tâche"""
        template = self.prompt_templates.get('task_specific', '')
        
        context = {
            'task_description': task_description,
            'requirements': kwargs.get('requirements', 'Exigences à définir'),
            'constraints': kwargs.get('constraints', 'Aucune contrainte spécifique'),
            'affected_files': kwargs.get('affected_files', 'Fichiers à déterminer'),
            'priority': kwargs.get('priority', 'Normale'),
            'success_criteria': kwargs.get('success_criteria', 'Critères à définir')
        }
        
        try:
            return template.format(**context)
        except KeyError:
            return f"TÂCHE: {task_description}"
    
    def _build_collaboration_prompt(self, **kwargs) -> str:
        """Construit le prompt de collaboration"""
        template = self.prompt_templates.get('collaboration', '')
        
        context = {
            'involved_agents': kwargs.get('involved_agents', 'Agents à déterminer'),
            'common_objective': kwargs.get('common_objective', 'Objectif à définir'),
            'role_distribution': kwargs.get('role_distribution', 'Rôles à répartir'),
            'workflow': kwargs.get('workflow', 'Flux de travail à établir'),
            'success_metrics': kwargs.get('success_metrics', 'Métriques de succès à définir')
        }
        
        try:
            return template.format(**context)
        except KeyError:
            return "COLLABORATION: Mode collaboration activé"
    
    def generate_context_update_prompt(self, project_id: str, changes: Dict[str, Any]) -> str:
        """Génère un prompt de mise à jour de contexte"""
        template = self.prompt_templates.get('context_update', '')
        
        context = {
            'new_files': self._format_list(changes.get('new_files', [])),
            'recent_changes': self._format_changes(changes.get('recent_changes', [])),
            'dependency_impact': self._format_list(changes.get('dependency_impact', [])),
            'breaking_changes': self._format_list(changes.get('breaking_changes', [])),
            'impact_score': changes.get('impact_score', 0.0)
        }
        
        try:
            return template.format(**context)
        except KeyError:
            return "MISE À JOUR DU CONTEXTE"
    
    def _format_list(self, items: List[str]) -> str:
        """Formate une liste d'éléments"""
        if not items:
            return "Aucun"
        return "\n".join([f"- {item}" for item in items])
    
    def _format_changes(self, changes: List[Dict[str, Any]]) -> str:
        """Formate les changements"""
        if not changes:
            return "Aucun changement"
        
        formatted = []
        for change in changes:
            file_path = change.get('file', 'Fichier inconnu')
            change_type = change.get('type', 'modification')
            formatted.append(f"- {file_path}: {change_type}")
        
        return "\n".join(formatted)
