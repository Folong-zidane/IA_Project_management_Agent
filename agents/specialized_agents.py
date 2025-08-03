from dataclasses import asdict
import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from abc import ABC, abstractmethod
import autogen

import uuid
from .prompt_manager import ModularPromptManager
from core.models import AgentConfiguration 
from core.contextual_memory_manager import ContextualMemoryManager 
from core.models import AgentConfiguration, CodeSnapshot, ComponentType
from agents.prompt_manager import ModularPromptManager
from persistence.database import DatabaseManager
from core.models import AgentConfiguration, AgentStatus
from agents.base_agent import AgentState
class BaseSpecializedAgent(ABC):
    """Classe de base pour tous les agents spécialisés"""
    
    
    def __init__(
        self,
        name: str,
        config: AgentConfiguration,
        db_manager: DatabaseManager,
        memory_manager: ContextualMemoryManager,
        prompt_manager: ModularPromptManager,
        project_id: str
        
    ):
        self.name = name
        self.config = config
        self.db_manager = db_manager
        self.memory_manager = memory_manager
        self.prompt_manager = prompt_manager
        self.project_id = project_id
        self.id: Optional[int] = None
        self.analyzed_files = set()
        self.file_modifications = []
        self.agent_id = f"{name}_{uuid.uuid4().hex[:8]}"
        self.task_history = []
        self.current_task = None
        self.status: AgentStatus = AgentStatus.IDLE
        self.last_active: datetime = datetime.now()
        # Créer l'agent AutoGen (si utilisé)
        self.autogen_agent = autogen.AssistantAgent(
            name=name,
            system_message=config.system_message,
            llm_config=config.llm_config,
            max_consecutive_auto_reply=config.max_consecutive_auto_reply,
            #human_input_mode=config.human_input_mode,
            code_execution_config=config.code_execution_config
        )
    @property
    def agent_type(self) -> str:
        """Rend l'attribut 'agent_type' directement accessible."""
        return self.config.agent_type.value
    @abstractmethod
    def execute_specialized_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute une tâche spécialisée selon le type d'agent"""
        pass
    
    def execute_task(self, task_description: str, **kwargs) -> Dict[str, Any]:
        """Exécute une tâche avec gestion du contexte et des performances"""
        
        start_time = time.time()
        self.current_task = {
            'description': task_description,
            'started_at': datetime.now(),
            'kwargs': kwargs
        }
        
        try:
            # --- DÉBUT DE LA CORRECTION ---
            # 1. Récupérer le contexte global fourni par le ProjectManager.
            #    Il est passé via `kwargs` grâce à l'appel `context=context`.
            context_from_caller = kwargs.get('context', {})
            
            # 2. Récupérer le contexte spécifique à la tâche depuis la mémoire de l'agent.
            #    Ceci inclut les actions passées, les apprentissages, etc.
            context_from_memory = self.memory_manager.get_relevant_context_for_task(
                self.project_id, task_description, self.name
            )
            
            # 3. Fusionner les deux contextes. Le contexte du caller (plus récent)
            #    écrase les clés du contexte de la mémoire en cas de conflit.
            final_context = {**context_from_memory, **context_from_caller}
            
            # 4. Générer le prompt dynamique en utilisant le contexte et les autres kwargs.
            prompt = self.prompt_manager.generate_dynamic_prompt(
                self.name, self.config.agent_type, self.project_id,
                task_description, self.config.specialization, **kwargs
            )
            
            # 5. Exécuter la tâche spécialisée avec le contexte fusionné et enrichi.
            result = self.execute_specialized_task(task_description, final_context)
            # --- FIN DE LA CORRECTION ---
            
            # Calculer les métriques
            execution_time = time.time() - start_time
            success = result.get('success', True)
            
            # Mettre à jour le contexte et les performances
            self._update_context_after_task(task_description, result, execution_time)
            self._update_performance_metrics(execution_time, success)
            
            # Ajouter à l'historique
            self.task_history.append({
                'task': task_description,
                'result': result,
                'execution_time': execution_time,
                'timestamp': datetime.now(),
                'success': success
            })
            
            self.current_task = None
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_result = {
                'success': False,
                'error': str(e),
                'execution_time': execution_time
            }
            
            self._update_performance_metrics(execution_time, False)
            self.current_task = None
            
            # Imprimer l'erreur pour un débogage plus facile
            import traceback
            traceback.print_exc()
            
            return error_result
        
    def get_state(self) -> AgentState:
        """
        Construit et retourne l'état actuel simple de l'agent.
        Cette méthode est conçue pour ne pas appeler de managers externes afin d'éviter la récursion.
        Elle fournit les informations de base que l'objet agent possède directement.
        """
        # Pas d'appel à un manager externe ici.
        # On retourne directement un objet AgentState avec les informations locales de l'agent.
        
        return AgentState(
            agent_id=self.agent_id,
            name=self.name,
            agent_type=self.config.agent_type.value,
            status=self.status,
            current_task=self.current_task['description'] if self.current_task else None,
            
            # Ces champs sont intentionnellement laissés vides.
            # C'est la responsabilité du ContextualMemoryManager de les remplir
            # après avoir appelé cette méthode get_state().
            context={},
            memory={},
            performance_metrics={},
            
            created_at=self.last_active, # Ceci est une approximation, vous pourriez vouloir stocker la vraie date de création
            last_active=self.last_active
        )


    def _update_context_after_task(self, task_description: str, result: Dict[str, Any], execution_time: float):
        """Met à jour le contexte après l'exécution d'une tâche"""
        
        # Obtenir le contexte actuel pour avoir une valeur par défaut si 'next_focus' n'est pas dans le résultat
        current_context = self.memory_manager.get_context(self.name, self.project_id)
        default_focus = current_context.get('current_focus', 'Aucun focus spécifique')

        context_update = {
            'action': 'task_completed',
            'details': {
                'task_type': task_description,
                'success': result.get('success', True),
                'execution_time': execution_time,
                'output_summary': str(result)[:200] + "..." if len(str(result)) > 200 else str(result)
            },
            'files_affected': result.get('files_affected', []),
            'current_focus': result.get('next_focus', default_focus)
        }
        
        self.memory_manager.update_context(self.name, self.project_id, context_update)
        
    def _update_performance_metrics(self, execution_time: float, success: bool):
        """Met à jour les métriques de performance"""
        
        task_result = {
            'execution_time': execution_time,
            'success': success
        }
        
        self.memory_manager.update_agent_performance(self.name, self.project_id, task_result)
    
    def get_status(self) -> Dict[str, Any]:
        """Retourne le statut actuel de l'agent"""
        
        memory = self.memory_manager.get_context(self.name, self.project_id)
        
        return {
            'name': self.name,
            'type': self.config.agent_type.value,
            'specialization': self.config.specialization,
            'current_task': self.current_task,
            'current_focus': memory.get('current_focus', 'N/A'),
            'performance_metrics': memory.get('performance_metrics', {}),
            'recent_actions': memory.get('last_actions', [])[-3:],  # 3 dernières actions
            'capabilities': self.config.capabilities,
            'task_history_count': len(self.task_history)
        }


class DeveloperAgent(BaseSpecializedAgent):
    """Agent développeur spécialisé"""
    
    def execute_specialized_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute des tâches de développement"""
        
        task_lower = task_description.lower()
        
        if "implement" in task_lower or "create" in task_lower:
            return self._implement_feature(task_description, context)
        elif "fix" in task_lower or "debug" in task_lower:
            return self._fix_bug(task_description, context)
        elif "refactor" in task_lower:
            return self._refactor_code(task_description, context)
        elif "optimize" in task_lower:
            return self._optimize_code(task_description, context)
        else:
            return self._general_development_task(task_description, context)
    
    # Fichier: agents/specialized/developer_agent.py (dans la classe DeveloperAgent)
# CODE COMPLET ET CORRIGÉ

    def _implement_feature(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Implémente une nouvelle fonctionnalité"""
        
        # Analyser les exigences
        requirements = self._extract_requirements(task_description)
        
        # Identifier les fichiers à créer/modifier (actuellement non utilisé mais gardé pour la logique future)
        affected_files = self._identify_affected_files(requirements, context)
        
        # Générer le code
        generated_code = self._generate_code(requirements, context)
        
        snapshots_created = []
        errors = []

        # --- DÉBUT DE LA CORRECTION ---
        # La boucle traite maintenant TOUS les fichiers avant de retourner une valeur.
        for file_path, content in generated_code.items():
            try:
                snapshot = CodeSnapshot(
                    file_path=file_path,
                    content=content,
                    hash=self.db_manager.compute_content_hash(content),
                    timestamp=datetime.now(),
                    version=1,
                    dependencies=self._extract_dependencies(content),
                    component_type=self._determine_component_type(file_path)
                )
            
                # Convertir l'objet en dictionnaire avant de sauvegarder
                snapshot_dict = asdict(snapshot)
                snapshot_dict['timestamp'] = snapshot.timestamp.isoformat()
                snapshot_dict['component_type'] = snapshot.component_type.value

                if self.db_manager.save_code_snapshot(self.project_id, snapshot_dict):
                    snapshots_created.append(file_path)
                else:
                    # Gérer le cas où la sauvegarde échoue
                    error_message = f"Failed to save snapshot for {file_path}"
                    errors.append(error_message)
                    print(f"⚠️ {error_message}")
            except Exception as e:
                error_message = f"Error processing file {file_path}: {str(e)}"
                errors.append(error_message)
                print(f"⚠️ {error_message}")


        # Le bloc `return` est maintenant déplacé HORS de la boucle `for`.
        
        # S'il y a eu des erreurs, retourner un échec partiel ou total
        if errors:
            return {
                'success': False,
                'task_type': 'feature_implementation',
                'error': "Some files could not be processed or saved.",
                'details': errors,
                'files_created': list(generated_code.keys()),
                'snapshots_created': snapshots_created,
                'requirements_addressed': requirements
            }

        # Si tout s'est bien passé, retourner le succès
        return {
            'success': True,
            'task_type': 'feature_implementation',
            'files_created': list(generated_code.keys()),
            'snapshots_created': snapshots_created,
            'requirements_addressed': requirements,
            'next_focus': 'Testing and validation of implemented feature',
            'recommendations': [
                'Run unit tests for the new feature',
                'Update documentation',
                'Consider integration testing'
            ]
        }
    # --- FIN DE LA CORRECTION ---
            
    def _fix_bug(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Corrige un bug"""
        
        # Analyser la description du bug
        bug_analysis = self._analyze_bug_description(task_description)
        
        # Identifier les fichiers potentiellement affectés
        relevant_files = context.get('relevant_files', {})
        
        # Proposer des corrections
        fixes = self._propose_bug_fixes(bug_analysis, relevant_files)
        
        return {
            'success': True,
            'task_type': 'bug_fix',
            'bug_analysis': bug_analysis,
            'proposed_fixes': fixes,
            'files_to_modify': list(fixes.keys()),
            'next_focus': 'Verify bug fix and test edge cases',
            'recommendations': [
                'Add regression tests',
                'Verify fix doesn\'t introduce new issues',
                'Update error handling if needed'
            ]
        }
    
    def _refactor_code(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Refactorise le code"""
        
        # Identifier le code à refactoriser
        target_files = self._identify_refactoring_targets(task_description, context)
        
        # Analyser les améliorations possibles
        improvements = self._analyze_refactoring_opportunities(target_files)
        
        # Générer le code refactorisé
        refactored_code = self._generate_refactored_code(improvements)
        
        return {
            'success': True,
            'task_type': 'code_refactoring',
            'target_files': target_files,
            'improvements_identified': improvements,
            'refactored_code': refactored_code,
            'next_focus': 'Validate refactored code maintains functionality',
            'recommendations': [
                'Run comprehensive tests',
                'Check performance impact',
                'Update documentation if needed'
            ]
        }
    
    def _optimize_code(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Optimise le code pour les performances"""
        
        # Analyser les goulots d'étranglement
        bottlenecks = self._identify_performance_bottlenecks(context)
        
        # Proposer des optimisations
        optimizations = self._propose_optimizations(bottlenecks)
        
        return {
            'success': True,
            'task_type': 'code_optimization',
            'bottlenecks_identified': bottlenecks,
            'proposed_optimizations': optimizations,
            'next_focus': 'Measure performance improvements',
            'recommendations': [
                'Benchmark before and after changes',
                'Monitor memory usage',
                'Test under load conditions'
            ]
        }
    
    def _general_development_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gère les tâches de développement générales"""
        
        return {
            'success': True,
            'task_type': 'general_development',
            'task_analysis': f"Analyzed task: {task_description}",
            'context_used': len(context.get('relevant_files', {})),
            'next_focus': 'Continue with development tasks',
            'recommendations': [
                'Break down complex tasks into smaller ones',
                'Ensure proper testing',
                'Document implementation decisions'
            ]
        }
    
    def _extract_requirements(self, task_description: str) -> List[str]:
        """Extrait les exigences de la description de tâche"""
        # Implémentation simplifiée - dans un vrai système, utiliser du NLP
        requirements = []
        
        if "user" in task_description.lower():
            requirements.append("User interface component required")
        if "database" in task_description.lower():
            requirements.append("Database interaction needed")
        if "api" in task_description.lower():
            requirements.append("API endpoint required")
        if "authentication" in task_description.lower():
            requirements.append("Authentication/authorization needed")
        
        return requirements if requirements else ["General implementation required"]
    
    def _identify_affected_files(self, requirements: List[str], context: Dict[str, Any]) -> List[str]:
        """Identifie les fichiers qui seront affectés"""
        affected_files = []
        
        for req in requirements:
            if "user interface" in req.lower():
                affected_files.extend(["components/", "pages/", "styles/"])
            elif "database" in req.lower():
                affected_files.extend(["models/", "migrations/", "database/"])
            elif "api" in req.lower():
                affected_files.extend(["api/", "routes/", "controllers/"])
        
        return affected_files
    
    def _generate_code(self, requirements: List[str], context: Dict[str, Any]) -> Dict[str, str]:
        """Génère le code basé sur les exigences"""
        # Implémentation simplifiée - dans un vrai système, utiliser des templates et l'IA
        generated_code = {}
        
        for req in requirements:
            if "user interface" in req.lower():
                generated_code["components/NewComponent.jsx"] = self._generate_react_component()
            elif "database" in req.lower():
                generated_code["models/NewModel.py"] = self._generate_database_model()
            elif "api" in req.lower():
                generated_code["api/new_endpoint.py"] = self._generate_api_endpoint()
        
        return generated_code
    
    def _generate_react_component(self) -> str:
        """Génère un composant React de base"""
        return '''import React, { useState, useEffect } from 'react';

const NewComponent = ({ props }) => {
    const [state, setState] = useState(null);
    
    useEffect(() => {
        // Component initialization logic
    }, []);
    
    return (
        <div className="new-component">
            <h2>New Component</h2>
            {/* Component content */}
        </div>
    );
};

export default NewComponent;
'''
    
    def _generate_database_model(self) -> str:
        """Génère un modèle de base de données"""
        return '''from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class NewModel(Base):
    __tablename__ = 'new_model'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<NewModel(id={self.id}, name='{self.name}')>"
'''
    
    def _generate_api_endpoint(self) -> str:
        """Génère un endpoint API"""
        return '''from flask import Flask, request, jsonify
from flask_restful import Resource, Api

class NewEndpoint(Resource):
    def get(self):
        """Get resource"""
        try:
            # Implementation logic
            return {'message': 'Success', 'data': []}, 200
        except Exception as e:
            return {'error': str(e)}, 500
    
    def post(self):
        """Create new resource"""
        try:
            data = request.get_json()
            # Implementation logic
            return {'message': 'Created', 'data': data}, 201
        except Exception as e:
            return {'error': str(e)}, 400
'''
    
    def _extract_dependencies(self, content: str) -> List[str]:
        """Extrait les dépendances du code"""
        dependencies = []
        
        # Détecter les imports Python
        import re
        python_imports = re.findall(r'from\s+(\S+)\s+import|import\s+(\S+)', content)
        for match in python_imports:
            dep = match[0] or match[1]
            if dep and not dep.startswith('.'):
                dependencies.append(dep)
        
        # Détecter les imports JavaScript
        js_imports = re.findall(r'import.*from\s+[\'"]([^\'"]+)[\'"]', content)
        dependencies.extend(js_imports)
        
        return list(set(dependencies))
    
    def _determine_component_type(self, file_path: str) -> ComponentType:
        """Détermine le type de composant basé sur le chemin du fichier"""
        path_lower = file_path.lower()
        
        if any(keyword in path_lower for keyword in ['component', 'page', 'view', 'ui']):
            return ComponentType.FRONTEND
        elif any(keyword in path_lower for keyword in ['api', 'route', 'controller', 'service']):
            return ComponentType.BACKEND
        elif any(keyword in path_lower for keyword in ['model', 'migration', 'database', 'db']):
            return ComponentType.DATABASE
        elif any(keyword in path_lower for keyword in ['test', 'spec']):
            return ComponentType.TESTS
        elif any(keyword in path_lower for keyword in ['config', 'setting']):
            return ComponentType.CONFIG
        elif any(keyword in path_lower for keyword in ['doc', 'readme', 'md']):
            return ComponentType.DOCUMENTATION
        else:
            return ComponentType.BACKEND  # Par défaut
    
    def _analyze_bug_description(self, description: str) -> Dict[str, Any]:
        """Analyse la description d'un bug"""
        return {
            'description': description,
            'severity': 'medium',  # À déterminer par analyse
            'category': 'functional',  # À déterminer par analyse
            'potential_causes': ['Logic error', 'Data validation', 'Edge case handling']
        }
    
    def _propose_bug_fixes(self, bug_analysis: Dict[str, Any], relevant_files: Dict[str, Any]) -> Dict[str, str]:
        """Propose des corrections pour un bug"""
        fixes = {}
        
        # Exemple de correction générique
        for file_path in list(relevant_files.keys())[:3]:  # Limiter à 3 fichiers
            fixes[file_path] = f"// TODO: Fix bug - {bug_analysis['description']}\n// Add proper error handling and validation"
        
        return fixes
    
    def _identify_refactoring_targets(self, description: str, context: Dict[str, Any]) -> List[str]:
        """Identifie les fichiers cibles pour le refactoring"""
        relevant_files = context.get('relevant_files', {})
        return list(relevant_files.keys())[:5]  # Limiter à 5 fichiers
    
    def _analyze_refactoring_opportunities(self, target_files: List[str]) -> List[str]:
        """Analyse les opportunités de refactoring"""
        return [
            "Extract common functionality into utilities",
            "Improve variable and function naming",
            "Reduce code duplication",
            "Simplify complex conditional logic",
            "Improve error handling"
        ]
    
    def _generate_refactored_code(self, improvements: List[str]) -> Dict[str, str]:
        """Génère le code refactorisé"""
        return {
            "refactored_example.py": "# Refactored code with improvements:\n# " + "\n# ".join(improvements)
        }
    
    def _identify_performance_bottlenecks(self, context: Dict[str, Any]) -> List[str]:
        """Identifie les goulots d'étranglement de performance"""
        return [
            "Database queries in loops",
            "Inefficient algorithms",
            "Memory leaks",
            "Blocking I/O operations",
            "Large data structures in memory"
        ]
    
    def _propose_optimizations(self, bottlenecks: List[str]) -> List[str]:
        """Propose des optimisations"""
        optimizations = []
        
        for bottleneck in bottlenecks:
            if "database" in bottleneck.lower():
                optimizations.append("Implement query batching and caching")
            elif "algorithm" in bottleneck.lower():
                optimizations.append("Use more efficient algorithms and data structures")
            elif "memory" in bottleneck.lower():
                optimizations.append("Implement proper memory management and cleanup")
            elif "i/o" in bottleneck.lower():
                optimizations.append("Use asynchronous operations and connection pooling")
        
        return optimizations


class ArchitectAgent(BaseSpecializedAgent):
    """Agent architecte spécialisé"""
    
    def execute_specialized_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute des tâches d'architecture"""
        
        task_lower = task_description.lower()
        
        if "design" in task_lower or "architecture" in task_lower:
            return self._design_architecture(task_description, context)
        elif "review" in task_lower:
            return self._review_architecture(task_description, context)
        elif "pattern" in task_lower:
            return self._recommend_patterns(task_description, context)
        elif "scalability" in task_lower:
            return self._analyze_scalability(task_description, context)
        else:
            return self._general_architecture_task(task_description, context)
    
    def _design_architecture(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Conçoit l'architecture du système"""
        
        project_info = context.get('project_info', {})
        
        # Analyser les exigences architecturales
        requirements = self._analyze_architectural_requirements(project_info)
        
        # Proposer une architecture
        architecture_design = self._propose_architecture(requirements)
        
        # Identifier les composants clés
        key_components = self._identify_key_components(architecture_design)
        
        return {
            'success': True,
            'task_type': 'architecture_design',
            'requirements': requirements,
            'architecture_design': architecture_design,
            'key_components': key_components,
            'next_focus': 'Validate architecture with stakeholders',
            'recommendations': [
                'Create detailed component diagrams',
                'Define interfaces between components',
                'Plan for scalability and maintainability'
            ]
        }
    
    def _review_architecture(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Révise l'architecture existante"""
        
        current_files = context.get('relevant_files', {})
        
        # Analyser l'architecture actuelle
        current_architecture = self._analyze_current_architecture(current_files)
        
        # Identifier les problèmes
        issues = self._identify_architectural_issues(current_architecture)
        
        # Proposer des améliorations
        improvements = self._propose_architectural_improvements(issues)
        
        return {
            'success': True,
            'task_type': 'architecture_review',
            'current_architecture': current_architecture,
            'issues_identified': issues,
            'proposed_improvements': improvements,
            'next_focus': 'Prioritize architectural improvements',
            'recommendations': [
                'Address critical architectural issues first',
                'Plan migration strategy for major changes',
                'Update documentation'
            ]
        }
    
    def _recommend_patterns(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Recommande des patterns de design"""
        
        project_info = context.get('project_info', {})
        
        # Analyser le contexte pour recommander des patterns
        suitable_patterns = self._identify_suitable_patterns(project_info)
        
        # Fournir des détails sur chaque pattern
        pattern_details = self._provide_pattern_details(suitable_patterns)
        
        return {
            'success': True,
            'task_type': 'pattern_recommendation',
            'recommended_patterns': suitable_patterns,
            'pattern_details': pattern_details,
            'next_focus': 'Implement recommended patterns',
            'recommendations': [
                'Start with the most critical patterns',
                'Ensure team understands pattern implications',
                'Document pattern usage'
            ]
        }
    
    def _analyze_scalability(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse la scalabilité du système"""
        
        current_architecture = self._analyze_current_architecture(context.get('relevant_files', {}))
        
        # Identifier les goulots d'étranglement de scalabilité
        scalability_bottlenecks = self._identify_scalability_bottlenecks(current_architecture)
        
        # Proposer des solutions de scalabilité
        scalability_solutions = self._propose_scalability_solutions(scalability_bottlenecks)
        
        return {
            'success': True,
            'task_type': 'scalability_analysis',
            'current_architecture': current_architecture,
            'scalability_bottlenecks': scalability_bottlenecks,
            'proposed_solutions': scalability_solutions,
            'next_focus': 'Plan scalability implementation',
            'recommendations': [
                'Implement horizontal scaling where possible',
                'Consider microservices architecture',
                'Plan for database scaling'
            ]
        }
    
    def _general_architecture_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gère les tâches d'architecture générales"""
        
        return {
            'success': True,
            'task_type': 'general_architecture',
            'task_analysis': f"Analyzed architectural task: {task_description}",
            'context_used': len(context.get('relevant_files', {})),
            'next_focus': 'Continue with architectural planning',
            'recommendations': [
                'Define clear architectural goals',
                'Consider long-term maintainability',
                'Document architectural decisions'
            ]
        }
    
    def _analyze_architectural_requirements(self, project_info: Dict[str, Any]) -> List[str]:
        """Analyse les exigences architecturales"""
        requirements = []
        
        project_type = project_info.get('type', '')
        tech_stack = project_info.get('tech_stack', [])
        
        if project_type == 'web_app':
            requirements.extend([
                'Scalable web architecture',
                'Responsive frontend design',
                'RESTful API design',
                'Database optimization'
            ])
        elif project_type == 'mobile_app':
            requirements.extend([
                'Cross-platform compatibility',
                'Offline functionality',
                'Push notification system',
                'Data synchronization'
            ])
        elif project_type == 'api':
            requirements.extend([
                'RESTful API design',
                'Authentication and authorization',
                'Rate limiting',
                'API versioning'
            ])
        
        # Exigences basées sur la stack technologique
        if 'microservices' in tech_stack:
            requirements.append('Microservices architecture')
        if 'docker' in tech_stack:
            requirements.append('Containerization strategy')
        if 'kubernetes' in tech_stack:
            requirements.append('Orchestration and scaling')
        
        return requirements
    
    def _propose_architecture(self, requirements: List[str]) -> Dict[str, Any]:
        """Propose une architecture basée sur les exigences"""
        
        architecture = {
            'layers': [],
            'components': [],
            'patterns': [],
            'technologies': []
        }
        
        # Définir les couches architecturales
        if any('web' in req.lower() for req in requirements):
            architecture['layers'] = ['Presentation', 'Business Logic', 'Data Access', 'Database']
        elif any('api' in req.lower() for req in requirements):
            architecture['layers'] = ['API Gateway', 'Service Layer', 'Data Layer']
        else:
            architecture['layers'] = ['Application', 'Domain', 'Infrastructure']
        
        # Identifier les composants clés
        architecture['components'] = [
            'Authentication Service',
            'Business Logic Engine',
            'Data Access Layer',
            'Caching Layer',
            'Logging and Monitoring'
        ]
        
        # Recommander des patterns
        architecture['patterns'] = [
            'Repository Pattern',
            'Dependency Injection',
            'Observer Pattern',
            'Factory Pattern'
        ]
        
        return architecture
    
    def _identify_key_components(self, architecture_design: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les composants clés de l'architecture"""
        
        components = []
        
        for component_name in architecture_design.get('components', []):
            components.append({
                'name': component_name,
                'responsibility': f"Handles {component_name.lower().replace(' ', '_')} functionality",
                'interfaces': ['Input interface', 'Output interface'],
                'dependencies': ['Database', 'Configuration']
            })
        
        return components
    
    def _analyze_current_architecture(self, files: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse l'architecture actuelle basée sur les fichiers"""
        
        architecture = {
            'structure': 'Monolithic',  # Par défaut
            'layers_identified': [],
            'patterns_used': [],
            'technologies_detected': []
        }
        
        # Analyser la structure des fichiers
        file_paths = list(files.keys())
        
        # Détecter les couches
        if any('controller' in path.lower() for path in file_paths):
            architecture['layers_identified'].append('Controller Layer')
        if any('service' in path.lower() for path in file_paths):
            architecture['layers_identified'].append('Service Layer')
        if any('model' in path.lower() or 'entity' in path.lower() for path in file_paths):
            architecture['layers_identified'].append('Data Layer')
        
        # Détecter les patterns
        if any('factory' in path.lower() for path in file_paths):
            architecture['patterns_used'].append('Factory Pattern')
        if any('observer' in path.lower() for path in file_paths):
            architecture['patterns_used'].append('Observer Pattern')
        
        return architecture
    
    def _identify_architectural_issues(self, current_architecture: Dict[str, Any]) -> List[str]:
        """Identifie les problèmes architecturaux"""
        
        issues = []
        
        if len(current_architecture.get('layers_identified', [])) < 3:
            issues.append("Insufficient architectural layering")
        
        if not current_architecture.get('patterns_used'):
            issues.append("Limited use of design patterns")
        
        if current_architecture.get('structure') == 'Monolithic':
            issues.append("Monolithic structure may limit scalability")
        
        return issues
    
    def _propose_architectural_improvements(self, issues: List[str]) -> List[str]:
        """Propose des améliorations architecturales"""
        
        improvements = []
        
        for issue in issues:
            if "layering" in issue.lower():
                improvements.append("Implement proper architectural layering (Presentation, Business, Data)")
            elif "patterns" in issue.lower():
                improvements.append("Introduce design patterns for better code organization")
            elif "monolithic" in issue.lower():
                improvements.append("Consider microservices architecture for better scalability")
        
        return improvements
    
    def _identify_suitable_patterns(self, project_info: Dict[str, Any]) -> List[str]:
        """Identifie les patterns appropriés pour le projet"""
        
        patterns = []
        project_type = project_info.get('type', '')
        
        # Patterns universels
        patterns.extend([
            'Repository Pattern',
            'Dependency Injection',
            'Factory Pattern'
        ])
        
        # Patterns spécifiques au type de projet
        if project_type == 'web_app':
            patterns.extend([
                'MVC Pattern',
                'Observer Pattern',
                'Command Pattern'
            ])
        elif project_type == 'api':
            patterns.extend([
                'API Gateway Pattern',
                'Circuit Breaker Pattern',
                'Bulkhead Pattern'
            ])
        
        return patterns
    
    def _provide_pattern_details(self, patterns: List[str]) -> Dict[str, Dict[str, str]]:
        """Fournit des détails sur chaque pattern"""
        
        pattern_details = {}
        
        pattern_info = {
            'Repository Pattern': {
                'purpose': 'Encapsulates data access logic',
                'benefits': 'Testability, maintainability, separation of concerns',
                'use_case': 'When you need to abstract database operations'
            },
            'Dependency Injection': {
                'purpose': 'Manages object dependencies',
                'benefits': 'Loose coupling, testability, flexibility',
                'use_case': 'For managing service dependencies'
            },
            'Factory Pattern': {
                'purpose': 'Creates objects without specifying exact classes',
                'benefits': 'Flexibility, extensibility, encapsulation',
                'use_case': 'When object creation logic is complex'
            },
            'MVC Pattern': {
                'purpose': 'Separates application into Model, View, Controller',
                'benefits': 'Separation of concerns, maintainability',
                'use_case': 'For web applications with user interfaces'
            },
            'Observer Pattern': {
                'purpose': 'Notifies multiple objects about state changes',
                'benefits': 'Loose coupling, dynamic relationships',
                'use_case': 'For event-driven architectures'
            }
        }
        
        for pattern in patterns:
            if pattern in pattern_info:
                pattern_details[pattern] = pattern_info[pattern]
        
        return pattern_details
    
    def _identify_scalability_bottlenecks(self, architecture: Dict[str, Any]) -> List[str]:
        """Identifie les goulots d'étranglement de scalabilité"""
        
        bottlenecks = []
        
        if architecture.get('structure') == 'Monolithic':
            bottlenecks.append("Monolithic architecture limits horizontal scaling")
        
        if 'Database' in architecture.get('components', []):
            bottlenecks.append("Single database may become a bottleneck")
        
        if len(architecture.get('layers_identified', [])) < 3:
            bottlenecks.append("Insufficient separation may cause scaling issues")
        
        return bottlenecks
    
    def _propose_scalability_solutions(self, bottlenecks: List[str]) -> List[str]:
        """Propose des solutions de scalabilité"""
        
        solutions = []
        
        for bottleneck in bottlenecks:
            if "monolithic" in bottleneck.lower():
                solutions.append("Migrate to microservices architecture")
            elif "database" in bottleneck.lower():
                solutions.append("Implement database sharding or read replicas")
            elif "separation" in bottleneck.lower():
                solutions.append("Implement proper service boundaries")
        
        return solutions


class AnalyzerAgent(BaseSpecializedAgent):
    """Agent analyseur spécialisé"""
    
    def execute_specialized_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute des tâches d'analyse"""
        
        task_lower = task_description.lower()
        
        if "quality" in task_lower:
            return self._analyze_code_quality(task_description, context)
        elif "performance" in task_lower:
            return self._analyze_performance(task_description, context)
        elif "security" in task_lower:
            return self._analyze_security(task_description, context)
        elif "complexity" in task_lower:
            return self._analyze_complexity(task_description, context)
        else:
            return self._general_analysis_task(task_description, context)
    
    def _analyze_code_quality(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse la qualité du code"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Analyser chaque fichier
        quality_metrics = {}
        overall_issues = []
        
        for file_path, file_info in relevant_files.items():
            file_analysis = self._analyze_file_quality(file_path, file_info)
            quality_metrics[file_path] = file_analysis
            overall_issues.extend(file_analysis.get('issues', []))
        
        # Calculer le score global de qualité
        overall_score = self._calculate_quality_score(quality_metrics)
        
        return {
            'success': True,
            'task_type': 'code_quality_analysis',
            'overall_score': overall_score,
            'file_metrics': quality_metrics,
            'critical_issues': [issue for issue in overall_issues if issue.get('severity') == 'critical'],
            'recommendations': self._generate_quality_recommendations(overall_issues),
            'next_focus': 'Address critical quality issues',
        }
    
    def _analyze_performance(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse les performances"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Identifier les problèmes de performance
        performance_issues = []
        optimization_opportunities = []
        
        for file_path, file_info in relevant_files.items():
            file_issues = self._identify_performance_issues(file_path, file_info)
            performance_issues.extend(file_issues)
            
            file_optimizations = self._identify_optimization_opportunities(file_path, file_info)
            optimization_opportunities.extend(file_optimizations)
        
        return {
            'success': True,
            'task_type': 'performance_analysis',
            'performance_issues': performance_issues,
            'optimization_opportunities': optimization_opportunities,
            'priority_fixes': [issue for issue in performance_issues if issue.get('impact') == 'high'],
            'recommendations': self._generate_performance_recommendations(performance_issues),
            'next_focus': 'Implement high-impact performance optimizations',
        }
    
    def _analyze_security(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse la sécurité"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Identifier les vulnérabilités de sécurité
        security_vulnerabilities = []
        security_recommendations = []
        
        for file_path, file_info in relevant_files.items():
            file_vulnerabilities = self._identify_security_vulnerabilities(file_path, file_info)
            security_vulnerabilities.extend(file_vulnerabilities)
        
        # Analyser les configurations de sécurité
        security_config_issues = self._analyze_security_configurations(relevant_files)
        
        return {
            'success': True,
            'task_type': 'security_analysis',
            'vulnerabilities': security_vulnerabilities,
            'config_issues': security_config_issues,
            'critical_vulnerabilities': [vuln for vuln in security_vulnerabilities if vuln.get('severity') == 'critical'],
            'recommendations': self._generate_security_recommendations(security_vulnerabilities),
            'next_focus': 'Address critical security vulnerabilities',
        }
    
    def _analyze_complexity(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse la complexité du code"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Calculer les métriques de complexité
        complexity_metrics = {}
        high_complexity_areas = []
        
        for file_path, file_info in relevant_files.items():
            file_complexity = self._calculate_file_complexity(file_path, file_info)
            complexity_metrics[file_path] = file_complexity
            
            if file_complexity.get('cyclomatic_complexity', 0) > 10:
                high_complexity_areas.append({
                    'file': file_path,
                    'complexity': file_complexity['cyclomatic_complexity'],
                    'recommendation': 'Consider refactoring to reduce complexity'
                })
        
        return {
            'success': True,
            'task_type': 'complexity_analysis',
            'complexity_metrics': complexity_metrics,
            'high_complexity_areas': high_complexity_areas,
            'average_complexity': self._calculate_average_complexity(complexity_metrics),
            'recommendations': self._generate_complexity_recommendations(high_complexity_areas),
            'next_focus': 'Refactor high-complexity areas',
        }
    
    def _general_analysis_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gère les tâches d'analyse générales"""
        
        return {
            'success': True,
            'task_type': 'general_analysis',
            'task_analysis': f"Analyzed task: {task_description}",
            'context_used': len(context.get('relevant_files', {})),
            'next_focus': 'Continue with detailed analysis',
            'recommendations': [
                'Define specific analysis criteria',
                'Gather more detailed metrics',
                'Create comprehensive reports'
            ]
        }
    
    def _analyze_file_quality(self, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse la qualité d'un fichier spécifique"""
        
        content_preview = file_info.get('content_preview', '')
        
        quality_analysis = {
            'maintainability_score': 7.5,  # Score sur 10
            'readability_score': 8.0,
            'documentation_score': 6.0,
            'issues': []
        }
        
        # Analyser la documentation
        if '"""' not in content_preview and '/*' not in content_preview:
            quality_analysis['issues'].append({
                'type': 'documentation',
                'severity': 'medium',
                'message': 'Insufficient documentation'
            })
        
        # Analyser la longueur des lignes
        lines = content_preview.split('\n')
        long_lines = [i for i, line in enumerate(lines) if len(line) > 120]
        if long_lines:
            quality_analysis['issues'].append({
                'type': 'formatting',
                'severity': 'low',
                'message': f'{len(long_lines)} lines exceed 120 characters'
            })
        
        return quality_analysis
    
    def _calculate_quality_score(self, quality_metrics: Dict[str, Dict[str, Any]]) -> float:
        """Calcule le score global de qualité"""
        
        if not quality_metrics:
            return 0.0
        
        total_score = 0.0
        total_files = len(quality_metrics)
        
        for file_metrics in quality_metrics.values():
            file_score = (
                file_metrics.get('maintainability_score', 0) +
                file_metrics.get('readability_score', 0) +
                file_metrics.get('documentation_score', 0)
            ) / 3
            total_score += file_score
        
        return total_score / total_files
    
    def _generate_quality_recommendations(self, issues: List[Dict[str, Any]]) -> List[str]:
        """Génère des recommandations de qualité"""
        
        recommendations = []
        
        # Compter les types d'issues
        issue_types = {}
        for issue in issues:
            issue_type = issue.get('type', 'unknown')
            issue_types[issue_type] = issue_types.get(issue_type, 0) + 1
        
        # Générer des recommandations basées sur les issues
        if issue_types.get('documentation', 0) > 0:
            recommendations.append(f"Add documentation to {issue_types['documentation']} locations")
        
        if issue_types.get('formatting', 0) > 0:
            recommendations.append("Apply consistent code formatting")
        
        if issue_types.get('complexity', 0) > 0:
            recommendations.append("Refactor complex functions")
        
        return recommendations
    
    def _identify_performance_issues(self, file_path: str, file_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les problèmes de performance dans un fichier"""
        
        issues = []
        content_preview = file_info.get('content_preview', '')
        
        # Détecter les patterns problématiques
        if 'for' in content_preview and 'for' in content_preview:
            # Boucles imbriquées potentielles
            issues.append({
                'file': file_path,
                'type': 'nested_loops',
                'impact': 'high',
                'message': 'Potential nested loops detected'
            })
        
        if 'SELECT' in content_preview.upper() and 'for' in content_preview.lower():
            # Requêtes dans des boucles
            issues.append({
                'file': file_path,
                'type': 'n_plus_one',
                'impact': 'high',
                'message': 'Potential N+1 query problem'
            })
        
        return issues
    
    def _identify_optimization_opportunities(self, file_path: str, file_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les opportunités d'optimisation"""
        
        opportunities = []
        content_preview = file_info.get('content_preview', '')
        
        # Caching opportunities
        if 'def' in content_preview and 'return' in content_preview:
            opportunities.append({
                'file': file_path,
                'type': 'caching',
                'benefit': 'medium',
                'message': 'Consider adding caching for expensive operations'
            })
        
        # Database optimization
        if 'SELECT *' in content_preview.upper():
            opportunities.append({
                'file': file_path,
                'type': 'database_optimization',
                'benefit': 'medium',
                'message': 'Use specific column selection instead of SELECT *'
            })
        
        return opportunities
    
    def _generate_performance_recommendations(self, issues: List[Dict[str, Any]]) -> List[str]:
        """Génère des recommandations de performance"""
        
        recommendations = []
        
        high_impact_issues = [issue for issue in issues if issue.get('impact') == 'high']
        
        if high_impact_issues:
            recommendations.append(f"Address {len(high_impact_issues)} high-impact performance issues")
        
        # Recommandations spécifiques
        issue_types = [issue.get('type') for issue in issues]
        
        if 'nested_loops' in issue_types:
            recommendations.append("Optimize nested loops with better algorithms")
        
        if 'n_plus_one' in issue_types:
            recommendations.append("Implement query batching to solve N+1 problems")
        
        return recommendations
    
    def _identify_security_vulnerabilities(self, file_path: str, file_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les vulnérabilités de sécurité"""
        
        vulnerabilities = []
        content_preview = file_info.get('content_preview', '')
        
        # SQL Injection
        if 'execute(' in content_preview and '+' in content_preview:
            vulnerabilities.append({
                'file': file_path,
                'type': 'sql_injection',
                'severity': 'critical',
                'message': 'Potential SQL injection vulnerability'
            })
        
        # XSS
        if 'innerHTML' in content_preview:
            vulnerabilities.append({
                'file': file_path,
                'type': 'xss',
                'severity': 'high',
                'message': 'Potential XSS vulnerability with innerHTML'
            })
        
        # Hardcoded secrets
        if 'password' in content_preview.lower() and '=' in content_preview:
            vulnerabilities.append({
                'file': file_path,
                'type': 'hardcoded_secret',
                'severity': 'high',
                'message': 'Potential hardcoded password detected'
            })
        
        return vulnerabilities
    
    def _analyze_security_configurations(self, files: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyse les configurations de sécurité"""
        
        config_issues = []
        
        # Vérifier les fichiers de configuration
        config_files = [path for path in files.keys() if 'config' in path.lower() or '.env' in path]
        
        for config_file in config_files:
            config_issues.append({
                'file': config_file,
                'type': 'configuration',
                'severity': 'medium',
                'message': 'Review security configuration settings'
            })
        
        return config_issues
    
    def _generate_security_recommendations(self, vulnerabilities: List[Dict[str, Any]]) -> List[str]:
        """Génère des recommandations de sécurité"""
        
        recommendations = []
        
        critical_vulns = [v for v in vulnerabilities if v.get('severity') == 'critical']
        if critical_vulns:
            recommendations.append(f"URGENT: Fix {len(critical_vulns)} critical security vulnerabilities")
        
        # Recommandations par type
        vuln_types = [v.get('type') for v in vulnerabilities]
        
        if 'sql_injection' in vuln_types:
            recommendations.append("Use parameterized queries to prevent SQL injection")
        
        if 'xss' in vuln_types:
            recommendations.append("Sanitize user input to prevent XSS attacks")
        
        if 'hardcoded_secret' in vuln_types:
            recommendations.append("Move secrets to environment variables")
        
        return recommendations
    
    def _calculate_file_complexity(self, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Calcule la complexité d'un fichier"""
        
        content_preview = file_info.get('content_preview', '')
        
        # Calculer la complexité cyclomatique approximative
        complexity_indicators = ['if', 'elif', 'else', 'for', 'while', 'try', 'except', 'case', 'switch']
        cyclomatic_complexity = 1  # Base complexity
        
        for indicator in complexity_indicators:
            cyclomatic_complexity += content_preview.lower().count(indicator)
        
        # Autres métriques
        lines_of_code = len(content_preview.split('\n'))
        function_count = content_preview.count('def ') + content_preview.count('function ')
        
        return {
            'cyclomatic_complexity': cyclomatic_complexity,
            'lines_of_code': lines_of_code,
            'function_count': function_count,
            'complexity_per_function': cyclomatic_complexity / max(function_count, 1)
        }
    
    def _calculate_average_complexity(self, complexity_metrics: Dict[str, Dict[str, Any]]) -> float:
        """Calcule la complexité moyenne"""
        
        if not complexity_metrics:
            return 0.0
        
        total_complexity = sum(
            metrics.get('cyclomatic_complexity', 0) 
            for metrics in complexity_metrics.values()
        )
        
        return total_complexity / len(complexity_metrics)
    
    def _generate_complexity_recommendations(self, high_complexity_areas: List[Dict[str, Any]]) -> List[str]:
        """Génère des recommandations de complexité"""
        
        recommendations = []
        
        if high_complexity_areas:
            recommendations.append(f"Refactor {len(high_complexity_areas)} high-complexity areas")
            recommendations.append("Break down complex functions into smaller ones")
            recommendations.append("Consider using design patterns to reduce complexity")
        else:
            recommendations.append("Code complexity is within acceptable limits")
        
        return recommendations


class CoordinatorAgent(BaseSpecializedAgent):
    """Agent coordinateur spécialisé"""
    
    def execute_specialized_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute des tâches de coordination"""
        
        task_lower = task_description.lower()
        
        if "plan" in task_lower or "organize" in task_lower:
            return self._plan_project_tasks(task_description, context)
        elif "coordinate" in task_lower:
            return self._coordinate_agents(task_description, context)
        elif "monitor" in task_lower or "track" in task_lower:
            return self._monitor_progress(task_description, context)
        elif "resolve" in task_lower:
            return self._resolve_conflicts(task_description, context)
        else:
            return self._general_coordination_task(task_description, context)
    
    def _plan_project_tasks(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Planifie les tâches du projet"""
        
        project_info = context.get('project_info', {})
        
        # Analyser les exigences du projet
        project_requirements = self._analyze_project_requirements(project_info)
        
        # Décomposer en tâches
        task_breakdown = self._create_task_breakdown(project_requirements)
        
        # Assigner les priorités
        prioritized_tasks = self._prioritize_tasks(task_breakdown)
        
        # Estimer les dépendances
        task_dependencies = self._identify_task_dependencies(prioritized_tasks)
        
        return {
            'success': True,
            'task_type': 'project_planning',
            'project_requirements': project_requirements,
            'task_breakdown': task_breakdown,
            'prioritized_tasks': prioritized_tasks,
            'task_dependencies': task_dependencies,
            'next_focus': 'Begin task assignment to agents',
            'recommendations': [
                'Review task priorities with stakeholders',
                'Assign tasks based on agent capabilities',
                'Set up progress monitoring'
            ]
        }
    
    def _coordinate_agents(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Coordonne les agents"""
        
        # Analyser les agents disponibles
        available_agents = self._analyze_available_agents(context)
        
        # Identifier les tâches en cours
        current_tasks = self._identify_current_tasks(context)
        
        # Optimiser l'allocation des ressources
        resource_allocation = self._optimize_resource_allocation(available_agents, current_tasks)
        
        # Identifier les goulots d'étranglement
        bottlenecks = self._identify_bottlenecks(current_tasks, available_agents)
        
        return {
            'success': True,
            'task_type': 'agent_coordination',
            'available_agents': available_agents,
            'current_tasks': current_tasks,
            'resource_allocation': resource_allocation,
            'bottlenecks': bottlenecks,
            'next_focus': 'Monitor agent performance and adjust allocation',
            'recommendations': [
                'Address identified bottlenecks',
                'Balance workload across agents',
                'Improve inter-agent communication'
            ]
        }
    
    def _monitor_progress(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Surveille le progrès du projet"""
        
        project_info = context.get('project_info', {})
        
        # Calculer les métriques de progrès
        progress_metrics = self._calculate_progress_metrics(context)
        
        # Identifier les retards
        delays = self._identify_delays(context)
        
        # Analyser les performances des agents
        agent_performance = self._analyze_agent_performance(context)
        
        # Prédire les risques
        risk_assessment = self._assess_project_risks(progress_metrics, delays)
        
        return {
            'success': True,
            'task_type': 'progress_monitoring',
            'progress_metrics': progress_metrics,
            'delays': delays,
            'agent_performance': agent_performance,
            'risk_assessment': risk_assessment,
            'next_focus': 'Address delays and performance issues',
            'recommendations': [
                'Focus on delayed tasks',
                'Provide support to underperforming agents',
                'Mitigate identified risks'
            ]
        }
    
    def _resolve_conflicts(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Résout les conflits entre agents"""
        
        # Identifier les conflits potentiels
        conflicts = self._identify_conflicts(context)
        
        # Analyser les causes
        conflict_causes = self._analyze_conflict_causes(conflicts)
        
        # Proposer des solutions
        resolution_strategies = self._propose_resolution_strategies(conflicts, conflict_causes)
        
        return {
            'success': True,
            'task_type': 'conflict_resolution',
            'identified_conflicts': conflicts,
            'conflict_causes': conflict_causes,
            'resolution_strategies': resolution_strategies,
            'next_focus': 'Implement conflict resolution strategies',
            'recommendations': [
                'Improve communication protocols',
                'Clarify agent responsibilities',
                'Establish conflict prevention measures'
            ]
        }
    
    def _general_coordination_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gère les tâches de coordination générales"""
        
        return {
            'success': True,
            'task_type': 'general_coordination',
            'task_analysis': f"Analyzed coordination task: {task_description}",
            'context_used': len(context.get('agent_memories', {})),
            'next_focus': 'Continue coordination activities',
            'recommendations': [
                'Maintain clear communication',
                'Monitor team dynamics',
                'Adjust coordination strategies as needed'
            ]
        }
    
    def _analyze_project_requirements(self, project_info: Dict[str, Any]) -> List[str]:
        """Analyse les exigences du projet"""
        
        requirements = []
        
        project_type = project_info.get('type', '')
        tech_stack = project_info.get('tech_stack', [])
        
        # Exigences basées sur le type de projet
        if project_type == 'web_app':
            requirements.extend([
                'Frontend development',
                'Backend API development',
                'Database design and implementation',
                'User authentication',
                'Responsive design',
                'Testing and quality assurance'
            ])
        elif project_type == 'mobile_app':
            requirements.extend([
                'Mobile UI development',
                'Backend services',
                'Data synchronization',
                'Push notifications',
                'App store deployment',
                'Testing on multiple devices'
            ])
        elif project_type == 'api':
            requirements.extend([
                'API endpoint development',
                'Authentication and authorization',
                'Data validation',
                'Documentation',
                'Rate limiting',
                'Testing and monitoring'
            ])
        
        return requirements
    
    def _create_task_breakdown(self, requirements: List[str]) -> List[Dict[str, Any]]:
        """Crée une décomposition des tâches"""
        
        tasks = []
        
        for i, requirement in enumerate(requirements):
            task = {
                'id': f"task_{i+1}",
                'title': requirement,
                'description': f"Implement {requirement.lower()}",
                'estimated_effort': self._estimate_task_effort(requirement),
                'required_skills': self._identify_required_skills(requirement),
                'status': 'not_started'
            }
            tasks.append(task)
        
        return tasks
    
    def _prioritize_tasks(self, tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Priorise les tâches"""
        
        # Assigner des priorités basées sur les dépendances et l'importance
        priority_mapping = {
            'database': 1,  # Haute priorité
            'backend': 2,
            'api': 2,
            'frontend': 3,
            'testing': 4,
            'documentation': 5  # Basse priorité
        }
        
        for task in tasks:
            title_lower = task['title'].lower()
            priority = 3  # Priorité par défaut
            
            for keyword, prio in priority_mapping.items():
                if keyword in title_lower:
                    priority = prio
                    break
            
            task['priority'] = priority
        
        # Trier par priorité
        return sorted(tasks, key=lambda x: x['priority'])
    
    def _identify_task_dependencies(self, tasks: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Identifie les dépendances entre tâches"""
        
        dependencies = {}
        
        for task in tasks:
            task_id = task['id']
            title_lower = task['title'].lower()
            deps = []
            
            # Règles de dépendance simples
            if 'frontend' in title_lower:
                # Frontend dépend du backend
                backend_tasks = [t['id'] for t in tasks if 'backend' in t['title'].lower() or 'api' in t['title'].lower()]
                deps.extend(backend_tasks)
            
            if 'testing' in title_lower:
                # Testing dépend de l'implémentation
                impl_tasks = [t['id'] for t in tasks if 'development' in t['title'].lower() or 'implement' in t['title'].lower()]
                deps.extend(impl_tasks)
            
            dependencies[task_id] = deps
        
        return dependencies
    
    def _estimate_task_effort(self, requirement: str) -> str:
        """Estime l'effort nécessaire pour une tâche"""
        
        effort_mapping = {
            'database': 'high',
            'authentication': 'high',
            'frontend': 'medium',
            'backend': 'medium',
            'api': 'medium',
            'testing': 'low',
            'documentation': 'low'
        }
        
        requirement_lower = requirement.lower()
        
        for keyword, effort in effort_mapping.items():
            if keyword in requirement_lower:
                return effort
        
        return 'medium'  # Par défaut
    
    def _identify_required_skills(self, requirement: str) -> List[str]:
        """Identifie les compétences requises pour une tâche"""
        
        skill_mapping = {
            'frontend': ['HTML', 'CSS', 'JavaScript', 'React'],
            'backend': ['Python', 'Node.js', 'Database'],
            'database': ['SQL', 'Database Design'],
            'api': ['REST API', 'HTTP', 'JSON'],
            'testing': ['Unit Testing', 'Integration Testing'],
            'authentication': ['Security', 'OAuth', 'JWT']
        }
        
        requirement_lower = requirement.lower()
        required_skills = []
        
        for keyword, skills in skill_mapping.items():
            if keyword in requirement_lower:
                required_skills.extend(skills)
        
        return list(set(required_skills)) if required_skills else ['General Development']
    
    def _analyze_available_agents(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyse les agents disponibles"""
        
        agent_memories = context.get('agent_memories', {})
        available_agents = []
        
        for agent_name, memory in agent_memories.items():
            agent_info = {
                'name': agent_name,
                'specialization': memory.specialization,
                'current_focus': memory.current_focus,
                'performance_metrics': memory.performance_metrics,
                'availability': 'available' if not memory.current_focus else 'busy'
            }
            available_agents.append(agent_info)
        
        return available_agents
    
    def _identify_current_tasks(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les tâches en cours"""
        
        current_tasks = []
        agent_memories = context.get('agent_memories', {})
        
        for agent_name, memory in agent_memories.items():
            if memory.current_focus:
                current_tasks.append({
                    'agent': agent_name,
                    'task': memory.current_focus,
                    'last_activity': memory.last_updated.isoformat() if hasattr(memory.last_updated, 'isoformat') else str(memory.last_updated)
                })
        
        return current_tasks
    
    def _optimize_resource_allocation(self, agents: List[Dict[str, Any]], tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Optimise l'allocation des ressources"""
        
        allocation = {
            'recommendations': [],
            'workload_balance': 'good',
            'efficiency_score': 0.8
        }
        
        # Analyser la charge de travail
        busy_agents = [agent for agent in agents if agent['availability'] == 'busy']
        available_agents = [agent for agent in agents if agent['availability'] == 'available']
        
        if len(busy_agents) > len(available_agents) * 2:
            allocation['workload_balance'] = 'overloaded'
            allocation['recommendations'].append('Consider redistributing tasks to available agents')
        
        if len(available_agents) > len(busy_agents):
            allocation['recommendations'].append('Assign more tasks to available agents')
        
        return allocation
    
    def _identify_bottlenecks(self, tasks: List[Dict[str, Any]], agents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identifie les goulots d'étranglement"""
        
        bottlenecks = []
        
        # Identifier les agents surchargés
        overloaded_agents = [agent for agent in agents if agent['availability'] == 'busy']
        
        if len(overloaded_agents) > len(agents) * 0.8:
            bottlenecks.append({
                'type': 'resource_constraint',
                'description': 'Most agents are overloaded',
                'impact': 'high',
                'solution': 'Add more agents or redistribute tasks'
            })
        
        # Identifier les tâches bloquées
        if len(tasks) > len(agents) * 2:
            bottlenecks.append({
                'type': 'task_queue',
                'description': 'Too many tasks for available agents',
                'impact': 'medium',
                'solution': 'Prioritize critical tasks'
            })
        
        return bottlenecks
    
    def _calculate_progress_metrics(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Calcule les métriques de progrès"""
        
        project_info = context.get('project_info', {})
        
        metrics = {
            'overall_completion': project_info.get('completion_percentage', 0),
            'tasks_completed': 0,
            'tasks_in_progress': 0,
            'tasks_pending': 0,
            'velocity': 0.0  # Tâches par jour
        }
        
        # Analyser les tâches basées sur l'activité des agents
        agent_memories = context.get('agent_memories', {})
        
        active_agents = sum(1 for memory in agent_memories.values() if memory.current_focus)
        total_agents = len(agent_memories)
        
        metrics['tasks_in_progress'] = active_agents
        metrics['tasks_pending'] = max(0, total_agents - active_agents)
        
        # Calculer la vélocité approximative
        if agent_memories:
            avg_tasks = sum(memory.performance_metrics.get('total_tasks', 0) for memory in agent_memories.values()) / len(agent_memories)
            metrics['velocity'] = avg_tasks / 7  # Tâches par jour approximatives
        
        return metrics
    
    def _identify_delays(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les retards"""
        
        delays = []
        agent_memories = context.get('agent_memories', {})
        
        for agent_name, memory in agent_memories.items():
            # Vérifier si l'agent a une faible performance
            success_rate = memory.performance_metrics.get('success_rate', 1.0)
            avg_time = memory.performance_metrics.get('avg_execution_time', 0)
            
            if success_rate < 0.7:
                delays.append({
                    'agent': agent_name,
                    'type': 'low_success_rate',
                    'value': success_rate,
                    'impact': 'high'
                })
            
            if avg_time > 300:  # Plus de 5 minutes
                delays.append({
                    'agent': agent_name,
                    'type': 'slow_execution',
                    'value': avg_time,
                    'impact': 'medium'
                })
        
        return delays
    
    def _analyze_agent_performance(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse les performances des agents"""
        
        agent_memories = context.get('agent_memories', {})
        
        performance_analysis = {
            'top_performers': [],
            'underperformers': [],
            'average_success_rate': 0.0,
            'average_execution_time': 0.0
        }
        
        if not agent_memories:
            return performance_analysis
        
        # Calculer les moyennes
        success_rates = []
        execution_times = []
        
        for agent_name, memory in agent_memories.items():
            success_rate = memory.performance_metrics.get('success_rate', 1.0)
            exec_time = memory.performance_metrics.get('avg_execution_time', 0)
            
            success_rates.append(success_rate)
            execution_times.append(exec_time)
            
            # Identifier les top performers et underperformers
            if success_rate > 0.9 and exec_time < 120:
                performance_analysis['top_performers'].append(agent_name)
            elif success_rate < 0.6 or exec_time > 300:
                performance_analysis['underperformers'].append(agent_name)
        
        performance_analysis['average_success_rate'] = sum(success_rates) / len(success_rates)
        performance_analysis['average_execution_time'] = sum(execution_times) / len(execution_times)
        
        return performance_analysis
    
    def _assess_project_risks(self, progress_metrics: Dict[str, Any], delays: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Évalue les risques du projet"""
        
        risk_assessment = {
            'overall_risk_level': 'low',
            'identified_risks': [],
            'mitigation_strategies': []
        }
        
        # Évaluer les risques basés sur les métriques
        completion = progress_metrics.get('overall_completion', 0)
        velocity = progress_metrics.get('velocity', 0)
        
        if completion < 30 and velocity < 0.5:
            risk_assessment['identified_risks'].append({
                'type': 'schedule_risk',
                'severity': 'high',
                'description': 'Low completion rate and velocity'
            })
            risk_assessment['overall_risk_level'] = 'high'
        
        # Évaluer les risques basés sur les retards
        high_impact_delays = [d for d in delays if d.get('impact') == 'high']
        if len(high_impact_delays) > 2:
            risk_assessment['identified_risks'].append({
                'type': 'performance_risk',
                'severity': 'medium',
                'description': 'Multiple high-impact performance issues'
            })
            if risk_assessment['overall_risk_level'] == 'low':
                risk_assessment['overall_risk_level'] = 'medium'
        
        # Proposer des stratégies d'atténuation
        for risk in risk_assessment['identified_risks']:
            if risk['type'] == 'schedule_risk':
                risk_assessment['mitigation_strategies'].append('Increase team size or reduce scope')
            elif risk['type'] == 'performance_risk':
                risk_assessment['mitigation_strategies'].append('Provide additional training or support')
        
        return risk_assessment
    
    def _identify_conflicts(self, context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les conflits entre agents"""
        
        conflicts = []
        agent_memories = context.get('agent_memories', {})
        
        # Analyser les interdépendances pour identifier les conflits potentiels
        for agent_name, memory in agent_memories.items():
            interdeps = memory.interdependencies
            
            for dep_agent, dep_files in interdeps.items():
                if dep_files:  # S'il y a des dépendances
                    conflicts.append({
                        'type': 'dependency_conflict',
                        'agents': [agent_name, dep_agent],
                        'description': f'Potential conflict over shared files: {dep_files}',
                        'severity': 'medium'
                    })
        
        return conflicts
    
    def _analyze_conflict_causes(self, conflicts: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Analyse les causes des conflits"""
        
        causes = {
            'resource_contention': [],
            'communication_gaps': [],
            'unclear_responsibilities': []
        }
        
        for conflict in conflicts:
            if conflict['type'] == 'dependency_conflict':
                causes['resource_contention'].append(conflict['description'])
            # Ajouter d'autres analyses de causes selon les types de conflits
        
        return causes
    
    def _propose_resolution_strategies(self, conflicts: List[Dict[str, Any]], causes: Dict[str, List[str]]) -> List[str]:
        """Propose des stratégies de résolution"""
        
        strategies = []
        
        if causes['resource_contention']:
            strategies.append('Implement resource locking mechanism')
            strategies.append('Define clear file ownership rules')
        
        if causes['communication_gaps']:
            strategies.append('Establish regular agent sync meetings')
            strategies.append('Improve inter-agent messaging system')
        
        if causes['unclear_responsibilities']:
            strategies.append('Create detailed responsibility matrix')
            strategies.append('Define clear agent boundaries')
        
        return strategies


class TesterAgent(BaseSpecializedAgent):
    """Agent testeur spécialisé"""
    
    def execute_specialized_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute des tâches de test"""
        
        task_lower = task_description.lower()
        
        if "unit" in task_lower:
            return self._create_unit_tests(task_description, context)
        elif "integration" in task_lower:
            return self._create_integration_tests(task_description, context)
        elif "e2e" in task_lower or "end-to-end" in task_lower:
            return self._create_e2e_tests(task_description, context)
        elif "performance" in task_lower:
            return self._create_performance_tests(task_description, context)
        elif "security" in task_lower:
            return self._create_security_tests(task_description, context)
        else:
            return self._general_testing_task(task_description, context)
    
    def _create_unit_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Crée des tests unitaires"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Analyser les fichiers pour identifier les fonctions à tester
        testable_functions = self._identify_testable_functions(relevant_files)
        
        # Générer les tests unitaires
        generated_tests = self._generate_unit_tests(testable_functions)
        
        # Calculer la couverture de test estimée
        coverage_estimate = self._estimate_test_coverage(testable_functions, generated_tests)
        
        return {
            'success': True,
            'task_type': 'unit_testing',
            'testable_functions': testable_functions,
            'generated_tests': generated_tests,
            'coverage_estimate': coverage_estimate,
            'test_files_created': list(generated_tests.keys()),
            'next_focus': 'Run unit tests and verify coverage',
            'recommendations': [
                'Execute generated tests',
                'Add edge case tests',
                'Integrate with CI/CD pipeline'
            ]
        }
    
    def _create_integration_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Crée des tests d'intégration"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Identifier les points d'intégration
        integration_points = self._identify_integration_points(relevant_files)
        
        # Générer les tests d'intégration
        integration_tests = self._generate_integration_tests(integration_points)
        
        return {
            'success': True,
            'task_type': 'integration_testing',
            'integration_points': integration_points,
            'generated_tests': integration_tests,
            'test_scenarios': len(integration_tests),
            'next_focus': 'Set up test environment and execute integration tests',
            'recommendations': [
                'Set up test database',
                'Configure test environment',
                'Test API endpoints thoroughly'
            ]
        }
    
    def _create_e2e_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Crée des tests end-to-end"""
        
        project_info = context.get('project_info', {})
        
        # Identifier les user journeys
        user_journeys = self._identify_user_journeys(project_info)
        
        # Générer les tests E2E
        e2e_tests = self._generate_e2e_tests(user_journeys)
        
        return {
            'success': True,
            'task_type': 'e2e_testing',
            'user_journeys': user_journeys,
            'generated_tests': e2e_tests,
            'test_scenarios': len(e2e_tests),
            'next_focus': 'Set up E2E testing framework',
            'recommendations': [
                'Configure Selenium or Playwright',
                'Set up test data',
                'Create page object models'
            ]
        }
    
    def _create_performance_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Crée des tests de performance"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Identifier les endpoints critiques
        critical_endpoints = self._identify_critical_endpoints(relevant_files)
        
        # Générer les tests de performance
        performance_tests = self._generate_performance_tests(critical_endpoints)
        
        return {
            'success': True,
            'task_type': 'performance_testing',
            'critical_endpoints': critical_endpoints,
            'generated_tests': performance_tests,
            'performance_metrics': ['response_time', 'throughput', 'resource_usage'],
            'next_focus': 'Execute performance tests and analyze results',
            'recommendations': [
                'Set up load testing tools',
                'Define performance benchmarks',
                'Monitor system resources during tests'
            ]
        }
    
    def _create_security_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Crée des tests de sécurité"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Identifier les points de sécurité critiques
        security_points = self._identify_security_test_points(relevant_files)
        
        # Générer les tests de sécurité
        security_tests = self._generate_security_tests(security_points)
        
        return {
            'success': True,
            'task_type': 'security_testing',
            'security_test_points': security_points,
            'generated_tests': security_tests,
            'security_areas': ['authentication', 'authorization', 'input_validation', 'data_protection'],
            'next_focus': 'Execute security tests and vulnerability assessment',
            'recommendations': [
                'Test authentication mechanisms',
                'Validate input sanitization',
                'Check for common vulnerabilities (OWASP Top 10)'
            ]
        }
    
    def _general_testing_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gère les tâches de test générales"""
        
        return {
            'success': True,
            'task_type': 'general_testing',
            'task_analysis': f"Analyzed testing task: {task_description}",
            'context_used': len(context.get('relevant_files', {})),
            'next_focus': 'Define specific testing strategy',
            'recommendations': [
                'Identify testing priorities',
                'Choose appropriate testing frameworks',
                'Plan test execution schedule'
            ]
        }
    
    def _identify_testable_functions(self, files: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les fonctions testables"""
        
        testable_functions = []
        
        for file_path, file_info in files.items():
            content_preview = file_info.get('content_preview', '')
            
            # Détecter les fonctions Python
            import re
            python_functions = re.findall(r'def\s+(\w+)\s*$$[^)]*$$:', content_preview)
            
            for func_name in python_functions:
                if not func_name.startswith('_'):  # Fonctions publiques
                    testable_functions.append({
                        'file': file_path,
                        'function': func_name,
                        'type': 'python_function',
                        'complexity': 'medium'  # À déterminer par analyse
                    })
            
            # Détecter les fonctions JavaScript
            js_functions = re.findall(r'function\s+(\w+)\s*$$|const\s+(\w+)\s*=\s*\([^)]*$$\s*=>', content_preview)
            
            for match in js_functions:
                func_name = match[0] or match[1]
                if func_name:
                    testable_functions.append({
                        'file': file_path,
                        'function': func_name,
                        'type': 'javascript_function',
                        'complexity': 'medium'
                    })
        
        return testable_functions
    
    def _generate_unit_tests(self, testable_functions: List[Dict[str, Any]]) -> Dict[str, str]:
        """Génère les tests unitaires"""
        
        generated_tests = {}
        
        for func_info in testable_functions:
            file_path = func_info['file']
            func_name = func_info['function']
            func_type = func_info['type']
            
            test_file_name = f"test_{file_path.replace('/', '_').replace('.py', '.py').replace('.js', '.js')}"
            
            if func_type == 'python_function':
                test_content = self._generate_python_unit_test(func_name, file_path)
            elif func_type == 'javascript_function':
                test_content = self._generate_javascript_unit_test(func_name, file_path)
            else:
                test_content = f"# TODO: Generate test for {func_name}"
            
            if test_file_name not in generated_tests:
                generated_tests[test_file_name] = ""
            
            generated_tests[test_file_name] += test_content + "\n\n"
        
        return generated_tests
    
    def _generate_python_unit_test(self, func_name: str, file_path: str) -> str:
        """Génère un test unitaire Python"""
        
        module_name = file_path.replace('/', '.').replace('.py', '')
        
        return f'''import unittest
from unittest.mock import patch, MagicMock
from {module_name} import {func_name}

class Test{func_name.capitalize()}(unittest.TestCase):
    
    def test_{func_name}_success(self):
        """Test successful execution of {func_name}"""
        # Arrange
        # TODO: Set up test data
        
        # Act
        result = {func_name}()
        
        # Assert
        # TODO: Add assertions
        self.assertIsNotNone(result)
    
    def test_{func_name}_edge_cases(self):
        """Test edge cases for {func_name}"""
        # TODO: Test edge cases
        pass
    
    def test_{func_name}_error_handling(self):
        """Test error handling in {func_name}"""
        # TODO: Test error scenarios
        pass

if __name__ == '__main__':
    unittest.main()'''
    
    def _generate_javascript_unit_test(self, func_name: str, file_path: str) -> str:
        """Génère un test unitaire JavaScript"""
        
        return f'''const {{ {func_name} }} = require('./{file_path}');

describe('{func_name}', () => {{
    
    test('should execute successfully', () => {{
        // Arrange
        // TODO: Set up test data
        
        // Act
        const result = {func_name}();
        
        // Assert
        // TODO: Add assertions
        expect(result).toBeDefined();
    }});
    
    test('should handle edge cases', () => {{
        // TODO: Test edge cases
    }});
    
    test('should handle errors gracefully', () => {{
        // TODO: Test error scenarios
    }});
    
}});'''
    
    def _estimate_test_coverage(self, testable_functions: List[Dict[str, Any]], generated_tests: Dict[str, str]) -> Dict[str, Any]:
        """Estime la couverture de test"""
        
        total_functions = len(testable_functions)
        tested_functions = len([f for f in testable_functions if f['function'] in str(generated_tests)])
        
        coverage_percentage = (tested_functions / total_functions * 100) if total_functions > 0 else 0
        
        return {
            'total_functions': total_functions,
            'tested_functions': tested_functions,
            'coverage_percentage': coverage_percentage,
            'coverage_level': 'high' if coverage_percentage > 80 else 'medium' if coverage_percentage > 60 else 'low'
        }
    
    def _identify_integration_points(self, files: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les points d'intégration"""
        
        integration_points = []
        
        for file_path, file_info in files.items():
            content_preview = file_info.get('content_preview', '')
            
            # Détecter les appels d'API
            if 'requests.' in content_preview or 'fetch(' in content_preview:
                integration_points.append({
                    'type': 'api_call',
                    'file': file_path,
                    'description': 'External API integration'
                })
            
            # Détecter les accès base de données
            if 'SELECT' in content_preview.upper() or 'INSERT' in content_preview.upper():
                integration_points.append({
                    'type': 'database',
                    'file': file_path,
                    'description': 'Database integration'
                })
            
            # Détecter les imports de modules
            import re
            imports = re.findall(r'from\s+(\w+)\s+import|import\s+(\w+)', content_preview)
            for match in imports:
                module = match[0] or match[1]
                if module and not module.startswith('.'):
                    integration_points.append({
                        'type': 'module_integration',
                        'file': file_path,
                        'module': module,
                        'description': f'Integration with {module} module'
                    })
        
        return integration_points
    
    def _generate_integration_tests(self, integration_points: List[Dict[str, Any]]) -> Dict[str, str]:
        """Génère les tests d'intégration"""
        
        integration_tests = {}
        
        # Grouper par type d'intégration
        api_points = [p for p in integration_points if p['type'] == 'api_call']
        db_points = [p for p in integration_points if p['type'] == 'database']
        
        if api_points:
            integration_tests['test_api_integration.py'] = self._generate_api_integration_test()
        
        if db_points:
            integration_tests['test_database_integration.py'] = self._generate_database_integration_test()
        
        return integration_tests
    
    def _generate_api_integration_test(self) -> str:
        """Génère un test d'intégration API"""
        
        return '''import unittest
import requests
from unittest.mock import patch

class TestAPIIntegration(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000/api"
    
    def test_api_endpoint_connectivity(self):
        """Test API endpoint connectivity"""
        try:
            response = requests.get(f"{self.base_url}/health")
            self.assertEqual(response.status_code, 200)
        except requests.ConnectionError:
            self.skipTest("API server not available")
    
    def test_api_data_flow(self):
        """Test complete API data flow"""
        # TODO: Implement API data flow test
        pass
    
    def test_api_error_handling(self):
        """Test API error handling"""
        # TODO: Test API error scenarios
        pass

if __name__ == '__main__':
    unittest.main()'''
    
    def _generate_database_integration_test(self) -> str:
        """Génère un test d'intégration base de données"""
        
        return '''import unittest
import sqlite3
from contextlib import contextmanager

class TestDatabaseIntegration(unittest.TestCase):
    
    def setUp(self):
        self.test_db = ":memory:"
        self.setup_test_database()
    
    def setup_test_database(self):
        """Set up test database schema"""
        # TODO: Create test database schema
        pass
    
    @contextmanager
    def get_db_connection(self):
        """Get database connection context manager"""
        conn = sqlite3.connect(self.test_db)
        try:
            yield conn
        finally:
            conn.close()
    
    def test_database_connectivity(self):
        """Test database connectivity"""
        with self.get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            self.assertEqual(result[0], 1)
    
    def test_crud_operations(self):
        """Test CRUD operations"""
        # TODO: Test Create, Read, Update, Delete operations
        pass
    
    def test_transaction_handling(self):
        """Test database transaction handling"""
        # TODO: Test transaction rollback and commit
        pass

if __name__ == '__main__':
    unittest.main()'''
    
    def _identify_user_journeys(self, project_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les parcours utilisateur"""
        
        user_journeys = []
        project_type = project_info.get('type', '')
        
        if project_type == 'web_app':
            user_journeys.extend([
                {
                    'name': 'User Registration',
                    'steps': ['Visit homepage', 'Click register', 'Fill form', 'Submit', 'Verify email'],
                    'priority': 'high'
                },
                {
                    'name': 'User Login',
                    'steps': ['Visit login page', 'Enter credentials', 'Submit', 'Redirect to dashboard'],
                    'priority': 'high'
                },
                {
                    'name': 'Main Feature Usage',
                    'steps': ['Login', 'Navigate to feature', 'Use feature', 'Save/Submit', 'View results'],
                    'priority': 'high'
                }
            ])
        elif project_type == 'mobile_app':
            user_journeys.extend([
                {
                    'name': 'App Onboarding',
                    'steps': ['Open app', 'View intro screens', 'Grant permissions', 'Create account'],
                    'priority': 'high'
                },
                {
                    'name': 'Core Functionality',
                    'steps': ['Login', 'Access main feature', 'Perform action', 'View results'],
                    'priority': 'high'
                }
            ])
        elif project_type == 'api':
            user_journeys.extend([
                {
                    'name': 'API Authentication',
                    'steps': ['Request token', 'Authenticate', 'Receive token', 'Use token'],
                    'priority': 'high'
                },
                {
                    'name': 'API Data Operations',
                    'steps': ['Authenticate', 'Request data', 'Process response', 'Handle errors'],
                    'priority': 'high'
                }
            ])
        
        return user_journeys
    
    def _generate_e2e_tests(self, user_journeys: List[Dict[str, Any]]) -> Dict[str, str]:
        """Génère les tests E2E"""
        
        e2e_tests = {}
        
        for journey in user_journeys:
            test_name = f"test_e2e_{journey['name'].lower().replace(' ', '_')}.py"
            test_content = self._generate_e2e_test_content(journey)
            e2e_tests[test_name] = test_content
        
        return e2e_tests
    
    def _generate_e2e_test_content(self, journey: Dict[str, Any]) -> str:
        """Génère le contenu d'un test E2E"""
        
        journey_name = journey['name']
        steps = journey['steps']
        
        test_methods = []
        for i, step in enumerate(steps):
            method_name = f"step_{i+1}_{step.lower().replace(' ', '_')}"
            test_methods.append(f'''
    def {method_name}(self):
        """Step {i+1}: {step}"""
        # TODO: Implement {step}
        pass''')
        
        return f'''from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import unittest

class Test{journey_name.replace(' ', '')}E2E(unittest.TestCase):
    
    def setUp(self):
        self.driver = webdriver.Chrome()  # Configure as needed
        self.driver.implicitly_wait(10)
        self.base_url = "http://localhost:3000"  # Configure as needed
    
    def tearDown(self):
        self.driver.quit()
    
    def test_{journey_name.lower().replace(' ', '_')}_complete_flow(self):
        """Test complete {journey_name} flow"""
        {''.join(test_methods)}
        
        # Verify final state
        # TODO: Add final verification
        
if __name__ == '__main__':
    unittest.main()'''
    
    def _identify_critical_endpoints(self, files: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les endpoints critiques pour les tests de performance"""
        
        critical_endpoints = []
        
        for file_path, file_info in files.items():
            content_preview = file_info.get('content_preview', '')
            
            # Détecter les routes/endpoints
            import re
            
            # Routes Flask/FastAPI
            flask_routes = re.findall(r'@app\.route\([\'"]([^\'"]+)[\'"]', content_preview)
            for route in flask_routes:
                critical_endpoints.append({
                    'endpoint': route,
                    'file': file_path,
                    'type': 'flask_route',
                    'method': 'GET'  # Par défaut
                })
            
            # Routes Express.js
            express_routes = re.findall(r'app\.(get|post|put|delete)\([\'"]([^\'"]+)[\'"]', content_preview)
            for method, route in express_routes:
                critical_endpoints.append({
                    'endpoint': route,
                    'file': file_path,
                    'type': 'express_route',
                    'method': method.upper()
                })
        
        return critical_endpoints
    
    def _generate_performance_tests(self, endpoints: List[Dict[str, Any]]) -> Dict[str, str]:
        """Génère les tests de performance"""
        
        performance_tests = {}
        
        if endpoints:
            performance_tests['test_performance_load.py'] = self._generate_load_test(endpoints)
            performance_tests['test_performance_stress.py'] = self._generate_stress_test(endpoints)
        
        return performance_tests
    
    def _generate_load_test(self, endpoints: List[Dict[str, Any]]) -> str:
        """Génère un test de charge"""
        
        endpoint_tests = []
        for endpoint in endpoints[:5]:  # Limiter à 5 endpoints
            endpoint_tests.append(f'''
    def test_load_{endpoint['endpoint'].replace('/', '_').replace('<', '').replace('>', '')}(self):
        """Load test for {endpoint['endpoint']}"""
        url = f"{{self.base_url}}{endpoint['endpoint']}"
        
        # Simulate concurrent requests
        import concurrent.futures
        import time
        
        def make_request():
            start_time = time.time()
            response = requests.{endpoint['method'].lower()}(url)
            end_time = time.time()
            return {{
                'status_code': response.status_code,
                'response_time': end_time - start_time
            }}
        
        # Execute concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_request) for _ in range(100)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # Analyze results
        response_times = [r['response_time'] for r in results]
        success_rate = len([r for r in results if r['status_code'] == 200]) / len(results)
        avg_response_time = sum(response_times) / len(response_times)
        
        # Assertions
        self.assertGreater(success_rate, 0.95)  # 95% success rate
        self.assertLess(avg_response_time, 2.0)  # Under 2 seconds average''')
        
        return f'''import unittest
import requests
import time
import statistics

class TestLoadPerformance(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000"  # Configure as needed
    
    {''.join(endpoint_tests)}
    
if __name__ == '__main__':
    unittest.main()'''
    
    def _generate_stress_test(self, endpoints: List[Dict[str, Any]]) -> str:
        """Génère un test de stress"""
        
        return '''import unittest
import requests
import time
import threading
from concurrent.futures import ThreadPoolExecutor

class TestStressPerformance(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000"
        self.max_users = 50
        self.test_duration = 60  # seconds
    
    def test_stress_increasing_load(self):
        """Test system behavior under increasing load"""
        results = []
        
        for user_count in [10, 20, 30, 40, 50]:
            print(f"Testing with {user_count} concurrent users...")
            
            def make_requests():
                start_time = time.time()
                while time.time() - start_time < 30:  # 30 seconds per load level
                    try:
                        response = requests.get(f"{self.base_url}/api/health")
                        results.append({
                            'users': user_count,
                            'status_code': response.status_code,
                            'response_time': response.elapsed.total_seconds()
                        })
                    except Exception as e:
                        results.append({
                            'users': user_count,
                            'status_code': 0,
                            'response_time': float('inf'),
                            'error': str(e)
                        })
                    time.sleep(0.1)  # Small delay between requests
            
            # Start concurrent users
            with ThreadPoolExecutor(max_workers=user_count) as executor: 
                futures = [executor.submit(make_requests) for _ in range(user_count)]
                for future in futures:
                    future.result()
        
        # Analyze breaking point
        self._analyze_stress_results(results)
    
    def _analyze_stress_results(self, results):
        """Analyze stress test results"""
        # Group by user count
        by_users = {}
        for result in results:
            user_count = result['users']
            if user_count not in by_users:
                by_users[user_count] = []
            by_users[user_count].append(result)
        
        # Find breaking point
        for user_count in sorted(by_users.keys()):
            user_results = by_users[user_count]
            success_rate = len([r for r in user_results if r['status_code'] == 200]) / len(user_results)
            avg_response_time = sum(r['response_time'] for r in user_results if r['response_time'] != float('inf')) / len(user_results)
            
            print(f"Users: {user_count}, Success Rate: {success_rate:.2%}, Avg Response Time: {avg_response_time:.2f}s")
            
            # System is considered broken if success rate < 90% or avg response time > 5s
            if success_rate < 0.9 or avg_response_time > 5.0:
                print(f"Breaking point detected at {user_count} concurrent users")
                break

if __name__ == '__main__':
    unittest.main()'''
    
    def _identify_security_test_points(self, files: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les points de test de sécurité"""
        
        security_points = []
        
        for file_path, file_info in files.items():
            content_preview = file_info.get('content_preview', '')
            
            # Points d'authentification
            if 'login' in content_preview.lower() or 'auth' in content_preview.lower():
                security_points.append({
                    'type': 'authentication',
                    'file': file_path,
                    'description': 'Authentication mechanism'
                })
            
            # Points d'entrée utilisateur
            if 'request.' in content_preview or 'input' in content_preview.lower():
                security_points.append({
                    'type': 'input_validation',
                    'file': file_path,
                    'description': 'User input handling'
                })
            
            # Accès aux données
            if 'SELECT' in content_preview.upper() or 'query' in content_preview.lower():
                security_points.append({
                    'type': 'data_access',
                    'file': file_path,
                    'description': 'Database access point'
                })
        
        return security_points
    
    def _generate_security_tests(self, security_points: List[Dict[str, Any]]) -> Dict[str, str]:
        """Génère les tests de sécurité"""
        
        security_tests = {}
        
        # Tests d'authentification
        auth_points = [p for p in security_points if p['type'] == 'authentication']
        if auth_points:
            security_tests['test_security_authentication.py'] = self._generate_auth_security_test()
        
        # Tests de validation d'entrée
        input_points = [p for p in security_points if p['type'] == 'input_validation']
        if input_points:
            security_tests['test_security_input_validation.py'] = self._generate_input_validation_test()
        
        # Tests d'accès aux données
        data_points = [p for p in security_points if p['type'] == 'data_access']
        if data_points:
            security_tests['test_security_data_access.py'] = self._generate_data_access_security_test()
        
        return security_tests
    
    def _generate_auth_security_test(self) -> str:
        """Génère un test de sécurité d'authentification"""
        
        return '''import unittest
import requests
import jwt
import time

class TestAuthenticationSecurity(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000"
        self.auth_endpoint = f"{self.base_url}/auth/login"
    
    def test_brute_force_protection(self):
        """Test protection against brute force attacks"""
        # Attempt multiple failed logins
        failed_attempts = 0
        for i in range(10):
            response = requests.post(self.auth_endpoint, json={
                'username': 'testuser',
                'password': f'wrongpassword{i}'
            })
            
            if response.status_code == 429:  # Too Many Requests
                print(f"Brute force protection activated after {failed_attempts} attempts")
                break
            elif response.status_code == 401:  # Unauthorized
                failed_attempts += 1
        
        # Should have rate limiting after several attempts
        self.assertLess(failed_attempts, 10, "No brute force protection detected")
    
    def test_jwt_token_security(self):
        """Test JWT token security"""
        # Get valid token first
        response = requests.post(self.auth_endpoint, json={
            'username': 'validuser',
            'password': 'validpassword'
        })
        
        if response.status_code == 200:
            token = response.json().get('token')
            
            # Test token tampering
            try:
                decoded = jwt.decode(token, verify=False)
                decoded['user_id'] = 999  # Tamper with user ID
                tampered_token = jwt.encode(decoded, 'fake_secret')
                
                # Try to use tampered token
                headers = {'Authorization': f'Bearer {tampered_token}'}
                protected_response = requests.get(f"{self.base_url}/protected", headers=headers)
                
                # Should reject tampered token
                self.assertNotEqual(protected_response.status_code, 200)
                
            except Exception:
                pass  # Token validation working correctly
    
    def test_session_timeout(self):
        """Test session timeout functionality"""
        # TODO: Implement session timeout test
        pass
    
    def test_password_complexity(self):
        """Test password complexity requirements"""
        weak_passwords = ['123', 'password', 'abc', '111111']
        
        for weak_password in weak_passwords:
            response = requests.post(f"{self.base_url}/auth/register", json={
                'username': f'testuser_{weak_password}',
                'password': weak_password
            })
            
            # Should reject weak passwords
            self.assertNotEqual(response.status_code, 200, 
                              f"Weak password '{weak_password}' was accepted")

if __name__ == '__main__':
    unittest.main()'''
    
    def _generate_input_validation_test(self) -> str:
        """Génère un test de validation d'entrée"""
        
        return '''import unittest
import requests

class TestInputValidationSecurity(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000"
    
    def test_sql_injection_protection(self):
        """Test protection against SQL injection"""
        sql_payloads = [
            "'; DROP TABLE users; --",
            "' OR '1'='1",
            "' UNION SELECT * FROM users --",
            "'; INSERT INTO users VALUES ('hacker', 'password'); --"
        ]
        
        for payload in sql_payloads:
            # Test in various input fields
            test_data = {
                'username': payload,
                'email': f"test{payload}@example.com",
                'search': payload
            }
            
            response = requests.post(f"{self.base_url}/api/search", json=test_data)
            
            # Should not return 500 error (which might indicate SQL injection worked)
            self.assertNotEqual(response.status_code, 500, 
                              f"Potential SQL injection with payload: {payload}")
    
    def test_xss_protection(self):
        """Test protection against XSS attacks"""
        xss_payloads = [
            "<script>alert('XSS')</script>",
            "javascript:alert('XSS')",
            "<img src=x onerror=alert('XSS')>",
            "';alert('XSS');//"
        ]
        
        for payload in xss_payloads:
            response = requests.post(f"{self.base_url}/api/comment", json={
                'content': payload
            })
            
            if response.status_code == 200:
                # Check if payload is properly escaped in response
                response_text = response.text
                self.assertNotIn('<script>', response_text.lower())
                self.assertNotIn('javascript:', response_text.lower())
    
    def test_file_upload_security(self):
        """Test file upload security"""
        # Test malicious file types
        malicious_files = [
            ('test.php', b'<?php system($_GET["cmd"]); ?>'),
            ('test.exe', b'MZ\\x90\\x00\\x03'),  # PE header
            ('test.jsp', b'<%@ page import="java.io.*" %>'),
        ]
        
        for filename, content in malicious_files:
            files = {'file': (filename, content)}
            response = requests.post(f"{self.base_url}/api/upload", files=files)
            
            # Should reject malicious file types
            self.assertNotEqual(response.status_code, 200, 
                              f"Malicious file {filename} was accepted")
    
    def test_input_length_limits(self):
        """Test input length validation"""
        # Test extremely long inputs
        long_string = 'A' * 10000
        
        response = requests.post(f"{self.base_url}/api/data", json={
            'field1': long_string,
            'field2': long_string
        })
        
        # Should handle long inputs gracefully
        self.assertIn(response.status_code, [400, 413, 422])  # Bad Request, Payload Too Large, or Unprocessable Entity

if __name__ == '__main__':
    unittest.main()'''
    
    def _generate_data_access_security_test(self) -> str:
        """Génère un test de sécurité d'accès aux données"""
        
        return '''import unittest
import requests

class TestDataAccessSecurity(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000"
        self.get_auth_token()
    
    def get_auth_token(self):
        """Get authentication token for tests"""
        response = requests.post(f"{self.base_url}/auth/login", json={
            'username': 'testuser',
            'password': 'testpassword'
        })
        
        if response.status_code == 200:
            self.auth_token = response.json().get('token')
            self.headers = {'Authorization': f'Bearer {self.auth_token}'}
        else:
            self.auth_token = None
            self.headers = {}
    
    def test_unauthorized_data_access(self):
        """Test protection against unauthorized data access"""
        # Try to access protected endpoints without authentication
        protected_endpoints = [
            '/api/users',
            '/api/admin/settings',
            '/api/user/profile',
            '/api/sensitive-data'
        ]
        
        for endpoint in protected_endpoints:
            response = requests.get(f"{self.base_url}{endpoint}")
            
            # Should require authentication
            self.assertIn(response.status_code, [401, 403], 
                         f"Endpoint {endpoint} accessible without authentication")
    
    def test_privilege_escalation(self):
        """Test protection against privilege escalation"""
        if not self.auth_token:
            self.skipTest("Authentication required for this test")
        
        # Try to access admin endpoints with regular user token
        admin_endpoints = [
            '/api/admin/users',
            '/api/admin/system',
            '/api/admin/logs'
        ]
        
        for endpoint in admin_endpoints:
            response = requests.get(f"{self.base_url}{endpoint}", headers=self.headers)
            
            # Should deny access to admin endpoints
            self.assertEqual(response.status_code, 403, 
                           f"Regular user can access admin endpoint: {endpoint}")
    
    def test_data_leakage(self):
        """Test for potential data leakage"""
        if not self.auth_token:
            self.skipTest("Authentication required for this test")
        
        # Request user data
        response = requests.get(f"{self.base_url}/api/user/profile", headers=self.headers)
        
        if response.status_code == 200:
            data = response.json()
            
            # Check that sensitive fields are not exposed
            sensitive_fields = ['password', 'password_hash', 'secret_key', 'private_key']
            
            for field in sensitive_fields:
                self.assertNotIn(field, data, f"Sensitive field '{field}' exposed in API response")
    
    def test_idor_vulnerability(self):
        """Test for Insecure Direct Object Reference (IDOR)"""
        if not self.auth_token:
            self.skipTest("Authentication required for this test")
        
        # Try to access other users' data by manipulating IDs
        user_ids = [1, 2, 3, 999, -1, 'admin']
        
        for user_id in user_ids:
            response = requests.get(f"{self.base_url}/api/user/{user_id}", headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                # Should only return current user's data or properly authorized data
                # This test would need to be customized based on your authorization logic
                pass

if __name__ == '__main__':
    unittest.main()'''


class ReviewerAgent(BaseSpecializedAgent):
    """Agent reviewer spécialisé"""
    
    def execute_specialized_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute des tâches de revue"""
        
        task_lower = task_description.lower()
        
        if "code review" in task_lower or "review code" in task_lower:
            return self._perform_code_review(task_description, context)
        elif "security review" in task_lower:
            return self._perform_security_review(task_description, context)
        elif "architecture review" in task_lower:
            return self._perform_architecture_review(task_description, context)
        elif "performance review" in task_lower:
            return self._perform_performance_review(task_description, context)
        else:
            return self._general_review_task(task_description, context)
    
    def _perform_code_review(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Effectue une revue de code"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Analyser chaque fichier
        review_results = {}
        overall_issues = []
        
        for file_path, file_info in relevant_files.items():
            file_review = self._review_file(file_path, file_info)
            review_results[file_path] = file_review
            overall_issues.extend(file_review.get('issues', []))
        
        # Calculer le score global
        overall_score = self._calculate_review_score(review_results)
        
        # Prioriser les issues
        critical_issues = [issue for issue in overall_issues if issue.get('severity') == 'critical']
        high_issues = [issue for issue in overall_issues if issue.get('severity') == 'high']
        
        return {
            'success': True,
            'task_type': 'code_review',
            'overall_score': overall_score,
            'files_reviewed': len(relevant_files),
            'total_issues': len(overall_issues),
            'critical_issues': critical_issues,
            'high_priority_issues': high_issues,
            'file_reviews': review_results,
            'next_focus': 'Address critical and high-priority issues',
            'recommendations': self._generate_review_recommendations(overall_issues)
        }
    
    def _perform_security_review(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Effectue une revue de sécurité"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Analyser les vulnérabilités de sécurité
        security_issues = []
        compliance_issues = []
        
        for file_path, file_info in relevant_files.items():
            file_security = self._review_file_security(file_path, file_info)
            security_issues.extend(file_security.get('vulnerabilities', []))
            compliance_issues.extend(file_security.get('compliance_issues', []))
        
        # Évaluer le niveau de risque global
        risk_level = self._assess_security_risk_level(security_issues)
        
        return {
            'success': True,
            'task_type': 'security_review',
            'risk_level': risk_level,
            'security_vulnerabilities': security_issues,
            'compliance_issues': compliance_issues,
            'critical_vulnerabilities': [v for v in security_issues if v.get('severity') == 'critical'],
            'next_focus': 'Address critical security vulnerabilities',
            'recommendations': self._generate_security_review_recommendations(security_issues)
        }
    
    def _perform_architecture_review(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Effectue une revue d'architecture"""
        
        relevant_files = context.get('relevant_files', {})
        project_info = context.get('project_info', {})
        
        # Analyser l'architecture actuelle
        architecture_analysis = self._analyze_architecture_quality(relevant_files, project_info)
        
        # Identifier les problèmes architecturaux
        architecture_issues = self._identify_architecture_issues(architecture_analysis)
        
        # Évaluer la conformité aux bonnes pratiques
        best_practices_compliance = self._evaluate_architecture_best_practices(architecture_analysis)
        
        return {
            'success': True,
            'task_type': 'architecture_review',
            'architecture_analysis': architecture_analysis,
            'architecture_issues': architecture_issues,
            'best_practices_compliance': best_practices_compliance,
            'scalability_assessment': architecture_analysis.get('scalability', {}),
            'maintainability_score': architecture_analysis.get('maintainability_score', 0),
            'next_focus': 'Address architectural issues and improve design',
            'recommendations': self._generate_architecture_recommendations(architecture_issues)
        }
    
    def _perform_performance_review(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Effectue une revue de performance"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Analyser les problèmes de performance
        performance_issues = []
        optimization_opportunities = []
        
        for file_path, file_info in relevant_files.items():
            file_performance = self._review_file_performance(file_path, file_info)
            performance_issues.extend(file_performance.get('issues', []))
            optimization_opportunities.extend(file_performance.get('optimizations', []))
        
        # Évaluer l'impact global sur les performances
        performance_impact = self._assess_performance_impact(performance_issues)
        
        return {
            'success': True,
            'task_type': 'performance_review',
            'performance_issues': performance_issues,
            'optimization_opportunities': optimization_opportunities,
            'performance_impact': performance_impact,
            'high_impact_issues': [issue for issue in performance_issues if issue.get('impact') == 'high'],
            'next_focus': 'Optimize high-impact performance issues',
            'recommendations': self._generate_performance_recommendations(performance_issues, optimization_opportunities)
        }
    
    def _general_review_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gère les tâches de revue générales"""
        
        return {
            'success': True,
            'task_type': 'general_review',
            'task_analysis': f"Analyzed review task: {task_description}",
            'context_used': len(context.get('relevant_files', {})),
            'next_focus': 'Define specific review criteria',
            'recommendations': [
                'Establish clear review standards',
                'Define acceptance criteria',
                'Create review checklist'
            ]
        }
    
    def _review_file(self, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Effectue la revue d'un fichier spécifique"""
        
        content_preview = file_info.get('content_preview', '')
        component_type = file_info.get('component_type', 'unknown')
        
        review_result = {
            'file_path': file_path,
            'component_type': component_type,
            'issues': [],
            'strengths': [],
            'suggestions': [],
            'scores': {
                'readability': 0,
                'maintainability': 0,
                'performance': 0,
                'security': 0
            }
        }
        
        # Analyser la lisibilité
        readability_score, readability_issues = self._analyze_readability(content_preview)
        review_result['scores']['readability'] = readability_score
        review_result['issues'].extend(readability_issues)
        
        # Analyser la maintenabilité
        maintainability_score, maintainability_issues = self._analyze_maintainability(content_preview)
        review_result['scores']['maintainability'] = maintainability_score
        review_result['issues'].extend(maintainability_issues)
        
        # Analyser la performance
        performance_score, performance_issues = self._analyze_code_performance(content_preview)
        review_result['scores']['performance'] = performance_score
        review_result['issues'].extend(performance_issues)
        
        # Analyser la sécurité
        security_score, security_issues = self._analyze_code_security(content_preview)
        review_result['scores']['security'] = security_score
        review_result['issues'].extend(security_issues)
        
        # Identifier les points forts
        review_result['strengths'] = self._identify_code_strengths(content_preview)
        
        # Générer des suggestions d'amélioration
        review_result['suggestions'] = self._generate_improvement_suggestions(review_result['issues'])
        
        return review_result
    
    def _analyze_readability(self, content: str) -> Tuple[float, List[Dict[str, Any]]]:
        """Analyse la lisibilité du code"""
        
        score = 8.0  # Score de base sur 10
        issues = []
        
        lines = content.split('\n')
        
        # Vérifier la longueur des lignes
        long_lines = [i for i, line in enumerate(lines) if len(line) > 120]
        if long_lines:
            score -= min(len(long_lines) * 0.1, 2.0)
            issues.append({
                'type': 'line_length',
                'severity': 'low',
                'message': f'{len(long_lines)} lines exceed 120 characters',
                'lines': long_lines[:5]  # Montrer les 5 premières
            })
        
        # Vérifier les commentaires
        comment_lines = [line for line in lines if line.strip().startswith('#') or line.strip().startswith('//')]
        comment_ratio = len(comment_lines) / max(len(lines), 1)
        
        if comment_ratio < 0.1:  # Moins de 10% de commentaires
            score -= 1.0
            issues.append({
                'type': 'insufficient_comments',
                'severity': 'medium',
                'message': 'Insufficient code documentation'
            })
        
        # Vérifier la complexité des expressions
        complex_expressions = 0
        for line in lines:
            if line.count('(') > 3 or line.count('[') > 2:
                complex_expressions += 1
        
        if complex_expressions > len(lines) * 0.1:
            score -= 0.5
            issues.append({
                'type': 'complex_expressions',
                'severity': 'low',
                'message': 'Some expressions are overly complex'
            })
        
        return max(score, 0.0), issues
    
    def _analyze_maintainability(self, content: str) -> Tuple[float, List[Dict[str, Any]]]:
        """Analyse la maintenabilité du code"""
        
        score = 8.0
        issues = []
        
        # Analyser la duplication de code
        lines = [line.strip() for line in content.split('\n') if line.strip()]
        unique_lines = set(lines)
        duplication_ratio = 1 - (len(unique_lines) / max(len(lines), 1))
        
        if duplication_ratio > 0.3:  # Plus de 30% de duplication
            score -= 2.0
            issues.append({
                'type': 'code_duplication',
                'severity': 'high',
                'message': f'High code duplication detected ({duplication_ratio:.1%})'
            })
        
        # Analyser la taille des fonctions
        import re
        functions = re.findall(r'def\s+\w+.*?(?=def|\Z)', content, re.DOTALL)
        large_functions = [f for f in functions if len(f.split('\n')) > 50]
        
        if large_functions:
            score -= min(len(large_functions) * 0.5, 2.0)
            issues.append({
                'type': 'large_functions',
                'severity': 'medium',
                'message': f'{len(large_functions)} functions are too large (>50 lines)'
            })
        
        # Vérifier les noms de variables
        short_vars = re.findall(r'\b[a-z]\b', content)
        if len(short_vars) > 10:
            score -= 0.5
            issues.append({
                'type': 'poor_naming',
                'severity': 'low',
                'message': 'Many single-letter variable names found'
            })
        
        return max(score, 0.0), issues
    
    def _analyze_code_performance(self, content: str) -> Tuple[float, List[Dict[str, Any]]]:
        """Analyse les aspects performance du code"""
        
        score = 8.0
        issues = []
        
        # Détecter les boucles imbriquées
        nested_loops = 0
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'for ' in line or 'while ' in line:
                # Chercher une autre boucle dans les lignes suivantes avec indentation plus profonde
                current_indent = len(line) - len(line.lstrip())
                for j in range(i + 1, min(i + 20, len(lines))):
                    next_line = lines[j]
                    if next_line.strip():
                        next_indent = len(next_line) - len(next_line.lstrip())
                        if next_indent > current_indent and ('for ' in next_line or 'while ' in next_line):
                            nested_loops += 1
                            break
        
        if nested_loops > 0:
            score -= min(nested_loops * 1.0, 3.0)
            issues.append({
                'type': 'nested_loops',
                'severity': 'high',
                'message': f'{nested_loops} nested loops detected - potential O(n²) complexity'
            })
        
        # Détecter les requêtes dans des boucles (N+1 problem)
        if ('for ' in content or 'while ' in content) and ('SELECT' in content.upper() or '.get(' in content):
            score -= 2.0
            issues.append({
                'type': 'n_plus_one',
                'severity': 'high',
                'message': 'Potential N+1 query problem detected'
            })
        
        # Détecter les opérations coûteuses
        expensive_ops = content.count('sort(') + content.count('sorted(') + content.count('.join(')
        if expensive_ops > 5:
            score -= 1.0
            issues.append({
                'type': 'expensive_operations',
                'severity': 'medium',
                'message': f'{expensive_ops} potentially expensive operations found'
            })
        
        return max(score, 0.0), issues
    
    def _analyze_code_security(self, content: str) -> Tuple[float, List[Dict[str, Any]]]:
        """Analyse les aspects sécurité du code"""
        
        score = 9.0
        issues = []
        
        # Détecter les mots de passe en dur
        import re
        hardcoded_secrets = re.findall(r'(password|secret|key|token)\s*=\s*["\'][^"\']+["\']', content, re.IGNORECASE)
        if hardcoded_secrets:
            score -= 3.0
            issues.append({
                'type': 'hardcoded_secrets',
                'severity': 'critical',
                'message': f'{len(hardcoded_secrets)} potential hardcoded secrets found'
            })
        
        # Détecter les injections SQL potentielles
        if 'execute(' in content and ('+' in content or 'format(' in content):
            score -= 2.0
            issues.append({
                'type': 'sql_injection_risk',
                'severity': 'high',
                'message': 'Potential SQL injection vulnerability'
            })
        
        # Détecter l'utilisation d'eval()
        if 'eval(' in content:
            score -= 2.0
            issues.append({
                'type': 'code_injection_risk',
                'severity': 'high',
                'message': 'Use of eval() detected - code injection risk'
            })
        
        # Détecter les imports dangereux
        dangerous_imports = ['os.system', 'subprocess.call', 'exec(', 'compile(']
        found_dangerous = [imp for imp in dangerous_imports if imp in content]
        if found_dangerous:
            score -= 1.0
            issues.append({
                'type': 'dangerous_functions',
                'severity': 'medium',
                'message': f'Potentially dangerous functions used: {", ".join(found_dangerous)}'
            })
        
        return max(score, 0.0), issues
    
    def _identify_code_strengths(self, content: str) -> List[str]:
        """Identifie les points forts du code"""
        
        strengths = []
        
        # Vérifier la présence de docstrings
        if '"""' in content or "'''" in content:
            strengths.append("Good documentation with docstrings")
        
        # Vérifier la gestion d'erreurs
        if 'try:' in content and 'except' in content:
            strengths.append("Proper error handling implemented")
        
        # Vérifier les tests
        if 'test_' in content or 'assert' in content:
            strengths.append("Test code present")
        
        # Vérifier les type hints (Python)
        if '->' in content or ': str' in content or ': int' in content:
            strengths.append("Type hints used for better code clarity")
        
        # Vérifier la modularité
        import re
        functions = re.findall(r'def\s+(\w+)', content)
        if len(functions) > 3:
            avg_function_size = len(content.split('\n')) / len(functions)
            if avg_function_size < 20:
                strengths.append("Good function decomposition and modularity")
        
        return strengths
    
    def _generate_improvement_suggestions(self, issues: List[Dict[str, Any]]) -> List[str]:
        """Génère des suggestions d'amélioration"""
        
        suggestions = []
        
        # Grouper les issues par type
        issue_types = {}
        for issue in issues:
            issue_type = issue.get('type', 'unknown')
            if issue_type not in issue_types:
                issue_types[issue_type] = 0
            issue_types[issue_type] += 1
        
        # Générer des suggestions basées sur les types d'issues
        if 'line_length' in issue_types:
            suggestions.append("Break long lines into multiple lines for better readability")
        
        if 'insufficient_comments' in issue_types:
            suggestions.append("Add more comments to explain complex logic")
        
        if 'code_duplication' in issue_types:
            suggestions.append("Extract common code into reusable functions")
        
        if 'large_functions' in issue_types:
            suggestions.append("Break large functions into smaller, focused functions")
        
        if 'nested_loops' in issue_types:
            suggestions.append("Consider using more efficient algorithms to reduce complexity")
        
        if 'hardcoded_secrets' in issue_types:
            suggestions.append("Move secrets to environment variables or secure configuration")
        
        if 'sql_injection_risk' in issue_types:
            suggestions.append("Use parameterized queries to prevent SQL injection")
        
        return suggestions
    
    def _calculate_review_score(self, review_results: Dict[str, Dict[str, Any]]) -> Dict[str, float]:
        """Calcule le score global de la revue"""
        
        if not review_results:
            return {'overall': 0.0}
        
        total_scores = {
            'readability': 0.0,
            'maintainability': 0.0,
            'performance': 0.0,
            'security': 0.0
        }
        
        file_count = len(review_results)
        
        for file_review in review_results.values():
            scores = file_review.get('scores', {})
            for metric, score in scores.items():
                total_scores[metric] += score
        
        # Calculer les moyennes
        avg_scores = {metric: total / file_count for metric, total in total_scores.items()}
        
        # Calculer le score global (moyenne pondérée)
        weights = {
            'readability': 0.2,
            'maintainability': 0.3,
            'performance': 0.25,
            'security': 0.25
        }
        
        overall_score = sum(avg_scores[metric] * weights[metric] for metric in weights)
        avg_scores['overall'] = overall_score
        
        return avg_scores
    
    def _generate_review_recommendations(self, issues: List[Dict[str, Any]]) -> List[str]:
        """Génère des recommandations basées sur la revue"""
        
        recommendations = []
        
        # Compter les issues par sévérité
        critical_count = len([i for i in issues if i.get('severity') == 'critical'])
        high_count = len([i for i in issues if i.get('severity') == 'high'])
        medium_count = len([i for i in issues if i.get('severity') == 'medium'])
        
        if critical_count > 0:
            recommendations.append(f"🚨 URGENT: Address {critical_count} critical issues immediately")
        
        if high_count > 0:
            recommendations.append(f"⚠️ HIGH PRIORITY: Fix {high_count} high-severity issues")
        
        if medium_count > 0:
            recommendations.append(f"📋 MEDIUM: Consider fixing {medium_count} medium-severity issues")
        
        # Recommandations spécifiques
        issue_types = [issue.get('type') for issue in issues]
        
        if 'hardcoded_secrets' in issue_types:
            recommendations.append("🔐 Security: Implement proper secret management")
        
        if 'sql_injection_risk' in issue_types:
            recommendations.append("🛡️ Security: Use parameterized queries")
        
        if 'code_duplication' in issue_types:
            recommendations.append("♻️ Refactoring: Eliminate code duplication")
        
        if 'nested_loops' in issue_types:
            recommendations.append("⚡ Performance: Optimize algorithmic complexity")
        
        return recommendations
    
    def _review_file_security(self, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Effectue une revue de sécurité spécifique à un fichier"""
        
        content_preview = file_info.get('content_preview', '')
        
        security_review = {
            'vulnerabilities': [],
            'compliance_issues': [],
            'security_score': 8.0
        }
        
        # Analyser les vulnérabilités communes
        vulnerabilities = self._scan_common_vulnerabilities(content_preview, file_path)
        security_review['vulnerabilities'] = vulnerabilities
        
        # Analyser la conformité aux standards de sécurité
        compliance_issues = self._check_security_compliance(content_preview, file_path)
        security_review['compliance_issues'] = compliance_issues
        
        # Calculer le score de sécurité
        critical_vulns = len([v for v in vulnerabilities if v.get('severity') == 'critical'])
        high_vulns = len([v for v in vulnerabilities if v.get('severity') == 'high'])
        
        security_review['security_score'] -= (critical_vulns * 3.0 + high_vulns * 1.5)
        security_review['security_score'] = max(security_review['security_score'], 0.0)
        
        return security_review
    
    def _scan_common_vulnerabilities(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Scanne les vulnérabilités communes"""
        
        vulnerabilities = []
        
        # OWASP Top 10 checks
        
        # 1. Injection
        if 'execute(' in content and ('+' in content or '.format(' in content):
            vulnerabilities.append({
                'type': 'SQL Injection',
                'severity': 'critical',
                'file': file_path,
                'description': 'Potential SQL injection vulnerability detected',
                'owasp_category': 'A03:2021 – Injection'
            })
        
        # 2. Broken Authentication
        if 'password' in content.lower() and ('==' in content or 'equals(' in content):
            vulnerabilities.append({
                'type': 'Weak Authentication',
                'severity': 'high',
                'file': file_path,
                'description': 'Potential weak password comparison',
                'owasp_category': 'A07:2021 – Identification and Authentication Failures'
            })
        
        # 3. Sensitive Data Exposure
        import re
        secrets = re.findall(r'(api_key|secret|password|token)\s*=\s*["\'][^"\']+["\']', content, re.IGNORECASE)
        if secrets:
            vulnerabilities.append({
                'type': 'Hardcoded Secrets',
                'severity': 'critical',
                'file': file_path,
                'description': f'{len(secrets)} hardcoded secrets found',
                'owasp_category': 'A02:2021 – Cryptographic Failures'
            })
        
        # 4. XML External Entities (XXE)
        if 'xml' in content.lower() and 'parse' in content.lower():
            vulnerabilities.append({
                'type': 'XXE Risk',
                'severity': 'medium',
                'file': file_path,
                'description': 'Potential XXE vulnerability in XML parsing',
                'owasp_category': 'A05:2021 – Security Misconfiguration'
            })
        
        # 5. Security Misconfiguration
        if 'debug=True' in content or 'DEBUG = True' in content:
            vulnerabilities.append({
                'type': 'Debug Mode Enabled',
                'severity': 'medium',
                'file': file_path,
                'description': 'Debug mode should not be enabled in production',
                'owasp_category': 'A05:2021 – Security Misconfiguration'
            })
        
        # 6. Cross-Site Scripting (XSS)
        if 'innerHTML' in content or 'document.write' in content:
            vulnerabilities.append({
                'type': 'XSS Risk',
                'severity': 'high',
                'file': file_path,
                'description': 'Potential XSS vulnerability',
                'owasp_category': 'A03:2021 – Injection'
            })
        
        # 7. Insecure Deserialization
        if 'pickle.loads' in content or 'eval(' in content:
            vulnerabilities.append({
                'type': 'Insecure Deserialization',
                'severity': 'critical',
                'file': file_path,
                'description': 'Insecure deserialization detected',
                'owasp_category': 'A08:2021 – Software and Data Integrity Failures'
            })
        
        # 8. Using Components with Known Vulnerabilities
        # This would require checking against a vulnerability database
        
        # 9. Insufficient Logging & Monitoring
        if 'password' in content.lower() and 'log' in content.lower():
            vulnerabilities.append({
                'type': 'Sensitive Data Logging',
                'severity': 'medium',
                'file': file_path,
                'description': 'Potential logging of sensitive data',
                'owasp_category': 'A09:2021 – Security Logging and Monitoring Failures'
            })
        
        return vulnerabilities
    
    def _check_security_compliance(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Vérifie la conformité aux standards de sécurité"""
        
        compliance_issues = []
        
        # Vérifier la présence de headers de sécurité (pour les apps web)
        if 'flask' in content.lower() or 'django' in content.lower():
            security_headers = [
                'X-Content-Type-Options',
                'X-Frame-Options',
                'X-XSS-Protection',
                'Strict-Transport-Security'
            ]
            
            missing_headers = [header for header in security_headers if header not in content]
            if missing_headers:
                compliance_issues.append({
                    'type': 'Missing Security Headers',
                    'severity': 'medium',
                    'file': file_path,
                    'description': f'Missing security headers: {", ".join(missing_headers)}'
                })
        
        # Vérifier l'utilisation de HTTPS
        if 'http://' in content and 'localhost' not in content:
            compliance_issues.append({
                'type': 'Insecure HTTP',
                'severity': 'high',
                'file': file_path,
                'description': 'HTTP URLs found - should use HTTPS'
            })
        
        # Vérifier la validation d'entrée
        if 'request.' in content and 'validate' not in content.lower():
            compliance_issues.append({
                'type': 'Missing Input Validation',
                'severity': 'medium',
                'file': file_path,
                'description': 'Input validation may be missing'
            })
        
        return compliance_issues
    
    def _assess_security_risk_level(self, security_issues: List[Dict[str, Any]]) -> str:
        """Évalue le niveau de risque de sécurité global"""
        
        if not security_issues:
            return 'low'
        
        critical_count = len([issue for issue in security_issues if issue.get('severity') == 'critical'])
        high_count = len([issue for issue in security_issues if issue.get('severity') == 'high'])
        
        if critical_count > 0:
            return 'critical'
        elif high_count > 2:
            return 'high'
        elif high_count > 0 or len(security_issues) > 5:
            return 'medium'
        else:
            return 'low'
    
    def _generate_security_review_recommendations(self, security_issues: List[Dict[str, Any]]) -> List[str]:
        """Génère des recommandations de sécurité"""
        
        recommendations = []
        
        # Recommandations par sévérité
        critical_issues = [issue for issue in security_issues if issue.get('severity') == 'critical']
        if critical_issues:
            recommendations.append(f"🚨 CRITICAL: Fix {len(critical_issues)} critical security vulnerabilities immediately")
        
        # Recommandations par type
        issue_types = [issue.get('type') for issue in security_issues]
        
        if 'SQL Injection' in issue_types:
            recommendations.append("🛡️ Use parameterized queries to prevent SQL injection")
        
        if 'Hardcoded Secrets' in issue_types:
            recommendations.append("🔐 Move all secrets to environment variables or secure vaults")
        
        if 'XSS Risk' in issue_types:
            recommendations.append("🧹 Sanitize all user inputs to prevent XSS attacks")
        
        if 'Insecure Deserialization' in issue_types:
            recommendations.append("⚠️ Avoid insecure deserialization methods")
        
        # Recommandations générales
        recommendations.extend([
            "📋 Conduct regular security audits",
            "🔍 Implement automated security scanning in CI/CD",
            "📚 Provide security training to development team",
            "🛡️ Follow OWASP security guidelines"
        ])
        
        return recommendations
    
    def _analyze_architecture_quality(self, files: Dict[str, Any], project_info: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse la qualité de l'architecture"""
        
        architecture_analysis = {
            'structure_type': 'unknown',
            'layers': [],
            'patterns': [],
            'coupling_level': 'medium',
            'cohesion_level': 'medium',
            'scalability': {},
            'maintainability_score': 7.0
        }
        
        file_paths = list(files.keys())
        
        # Analyser la structure
        if any('controller' in path.lower() for path in file_paths):
            architecture_analysis['structure_type'] = 'MVC'
            architecture_analysis['layers'] = ['Controller', 'Model', 'View']
        elif any('service' in path.lower() for path in file_paths):
            architecture_analysis['structure_type'] = 'Service-Oriented'
            architecture_analysis['layers'] = ['Service', 'Repository', 'Model']
        elif len(file_paths) < 5:
            architecture_analysis['structure_type'] = 'Monolithic'
        else:
            architecture_analysis['structure_type'] = 'Layered'
        
        # Analyser les patterns
        patterns = []
        for file_path, file_info in files.items():
            content = file_info.get('content_preview', '')
            
            if 'factory' in content.lower():
                patterns.append('Factory Pattern')
            if 'singleton' in content.lower():
                patterns.append('Singleton Pattern')
            if 'observer' in content.lower():
                patterns.append('Observer Pattern')
            if 'repository' in file_path.lower():
                patterns.append('Repository Pattern')
        
        architecture_analysis['patterns'] = list(set(patterns))
        
        # Analyser le couplage
        import_count = 0
        for file_info in files.values():
            content = file_info.get('content_preview', '')
            import_count += content.count('import ') + content.count('from ')
        
        avg_imports = import_count / max(len(files), 1)
        if avg_imports > 10:
            architecture_analysis['coupling_level'] = 'high'
        elif avg_imports < 5:
            architecture_analysis['coupling_level'] = 'low'
        
        # Analyser la scalabilité
        architecture_analysis['scalability'] = {
            'horizontal_scaling': 'limited' if architecture_analysis['structure_type'] == 'Monolithic' else 'good',
            'database_scaling': 'needs_assessment',
            'caching_strategy': 'not_implemented',
            'load_balancing': 'not_configured'
        }
        
        return architecture_analysis
    
    def _identify_architecture_issues(self, architecture_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les problèmes architecturaux"""
        
        issues = []
        
        # Problèmes de structure
        if architecture_analysis['structure_type'] == 'unknown':
            issues.append({
                'type': 'unclear_architecture',
                'severity': 'high',
                'description': 'Architecture pattern is not clear or well-defined'
            })
        
        # Problèmes de couplage
        if architecture_analysis['coupling_level'] == 'high':
            issues.append({
                'type': 'tight_coupling',
                'severity': 'medium',
                'description': 'High coupling detected between components'
            })
        
        # Problèmes de scalabilité
        scalability = architecture_analysis.get('scalability', {})
        if scalability.get('horizontal_scaling') == 'limited':
            issues.append({
                'type': 'scalability_limitation',
                'severity': 'medium',
                'description': 'Architecture may not scale horizontally well'
            })
        
        # Manque de patterns
        if len(architecture_analysis.get('patterns', [])) < 2:
            issues.append({
                'type': 'insufficient_patterns',
                'severity': 'low',
                'description': 'Limited use of design patterns'
            })
        
        return issues
    
    def _evaluate_architecture_best_practices(self, architecture_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Évalue la conformité aux bonnes pratiques architecturales"""
        
        compliance = {
            'separation_of_concerns': 'partial',
            'single_responsibility': 'partial',
            'dependency_inversion': 'unknown',
            'open_closed_principle': 'unknown',
            'overall_score': 6.0
        }
        
        # Évaluer la séparation des préoccupations
        if len(architecture_analysis.get('layers', [])) >= 3:
            compliance['separation_of_concerns'] = 'good'
        elif len(architecture_analysis.get('layers', [])) >= 2:
            compliance['separation_of_concerns'] = 'partial'
        else:
            compliance['separation_of_concerns'] = 'poor'
        
        # Évaluer l'utilisation des patterns
        patterns = architecture_analysis.get('patterns', [])
        if 'Repository Pattern' in patterns:
            compliance['dependency_inversion'] = 'good'
        
        if len(patterns) >= 3:
            compliance['overall_score'] += 1.0
        
        # Ajuster le score basé sur le couplage
        if architecture_analysis['coupling_level'] == 'low':
            compliance['overall_score'] += 1.0
        elif architecture_analysis['coupling_level'] == 'high':
            compliance['overall_score'] -= 1.0
        
        compliance['overall_score'] = max(min(compliance['overall_score'], 10.0), 0.0)
        
        return compliance
    
    def _generate_architecture_recommendations(self, architecture_issues: List[Dict[str, Any]]) -> List[str]:
        """Génère des recommandations architecturales"""
        
        recommendations = []
        
        issue_types = [issue.get('type') for issue in architecture_issues]
        
        if 'unclear_architecture' in issue_types:
            recommendations.append("📐 Define and document the architectural pattern clearly")
        
        if 'tight_coupling' in issue_types:
            recommendations.append("🔗 Reduce coupling between components using dependency injection")
        
        if 'scalability_limitation' in issue_types:
            recommendations.append("📈 Consider microservices architecture for better scalability")
        
        if 'insufficient_patterns' in issue_types:
            recommendations.append("🎨 Implement more design patterns for better code organization")
        
        # Recommandations générales
        recommendations.extend([
            "📋 Create architectural documentation",
            "🔍 Regular architecture reviews",
            "📚 Follow SOLID principles",
            "🏗️ Plan for future scalability needs"
        ])
        
        return recommendations
    
    def _review_file_performance(self, file_path: str, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Effectue une revue de performance spécifique à un fichier"""
        
        content_preview = file_info.get('content_preview', '')
        
        performance_review = {
            'issues': [],
            'optimizations': [],
            'performance_score': 8.0
        }
        
        # Analyser les problèmes de performance
        issues = self._identify_performance_bottlenecks(content_preview, file_path)
        performance_review['issues'] = issues
        
        # Identifier les opportunités d'optimisation
        optimizations = self._identify_performance_optimizations(content_preview, file_path)
        performance_review['optimizations'] = optimizations
        
        # Calculer le score de performance
        high_impact_issues = len([issue for issue in issues if issue.get('impact') == 'high'])
        performance_review['performance_score'] -= high_impact_issues * 2.0
        performance_review['performance_score'] = max(performance_review['performance_score'], 0.0)
        
        return performance_review
    
    def _identify_performance_bottlenecks(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Identifie les goulots d'étranglement de performance"""
        
        bottlenecks = []
        
        # Boucles imbriquées
        nested_loop_count = 0
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'for ' in line or 'while ' in line:
                current_indent = len(line) - len(line.lstrip())
                for j in range(i + 1, min(i + 10, len(lines))):
                    next_line = lines[j]
                    if next_line.strip():
                        next_indent = len(next_line) - len(next_line.lstrip())
                        if next_indent > current_indent and ('for ' in next_line or 'while ' in next_line):
                            nested_loop_count += 1
                            break
        
        if nested_loop_count > 0:
            bottlenecks.append({
                'type': 'nested_loops',
                'impact': 'high',
                'file': file_path,
                'description': f'{nested_loop_count} nested loops found - O(n²) complexity',
                'suggestion': 'Consider using more efficient algorithms'
            })
        
        # Requêtes dans des boucles
        if ('for ' in content or 'while ' in content) and ('SELECT' in content.upper() or '.get(' in content or '.find(' in content):
            bottlenecks.append({
                'type': 'queries_in_loops',
                'impact': 'high',
                'file': file_path,
                'description': 'Database queries inside loops detected',
                'suggestion': 'Use batch queries or eager loading'
            })
        
        # Opérations de tri fréquentes
        sort_count = content.count('sort(') + content.count('sorted(')
        if sort_count > 3:
            bottlenecks.append({
                'type': 'frequent_sorting',
                'impact': 'medium',
                'file': file_path,
                'description': f'{sort_count} sorting operations found',
                'suggestion': 'Consider pre-sorting data or using more efficient data structures'
            })
        
        # Opérations de chaînes coûteuses
        string_ops = content.count('+=') + content.count('.join(')
        if string_ops > 5 and ('for ' in content or 'while ' in content):
            bottlenecks.append({
                'type': 'inefficient_string_ops',
                'impact': 'medium',
                'file': file_path,
                'description': 'Potentially inefficient string operations in loops',
                'suggestion': 'Use list comprehensions and join() for string concatenation'
            })
        
        return bottlenecks
    
    def _identify_performance_optimizations(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Identifie les opportunités d'optimisation de performance"""
        
        optimizations = []
        
        # Caching opportunities
        if 'def ' in content and 'return' in content:
            optimizations.append({
                'type': 'caching',
                'benefit': 'medium',
                'file': file_path,
                'description': 'Consider adding caching for expensive function calls',
                'implementation': 'Use @lru_cache decorator or implement custom caching'
            })
        
        # Database optimization
        if 'SELECT *' in content.upper():
            optimizations.append({
                'type': 'database_optimization',
                'benefit': 'medium',
                'file': file_path,
                'description': 'Use specific column selection instead of SELECT *',
                'implementation': 'Specify only needed columns in queries'
            })
        
        # List comprehensions
        simple_loops = 0
        lines = content.split('\n')
        for line in lines:
            if 'for ' in line and 'append(' in line:
                simple_loops += 1
        
        if simple_loops > 0:
            optimizations.append({
                'type': 'list_comprehensions',
                'benefit': 'low',
                'file': file_path,
                'description': f'{simple_loops} loops could be converted to list comprehensions',
                'implementation': 'Use [expr for item in iterable] syntax'
            })
        
        # Lazy evaluation
        if 'range(' in content and 'len(' in content:
            optimizations.append({
                'type': 'lazy_evaluation',
                'benefit': 'low',
                'file': file_path,
                'description': 'Consider using generators for memory efficiency',
                'implementation': 'Use generator expressions instead of list comprehensions where appropriate'
            })
        
        return optimizations
    
    def _assess_performance_impact(self, performance_issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Évalue l'impact global sur les performances"""
        
        impact_assessment = {
            'overall_impact': 'low',
            'critical_issues': 0,
            'high_impact_issues': 0,
            'estimated_performance_loss': '0-10%'
        }
        
        high_impact_count = len([issue for issue in performance_issues if issue.get('impact') == 'high'])
        medium_impact_count = len([issue for issue in performance_issues if issue.get('impact') == 'medium'])
        
        impact_assessment['high_impact_issues'] = high_impact_count
        
        if high_impact_count > 2:
            impact_assessment['overall_impact'] = 'high'
            impact_assessment['estimated_performance_loss'] = '30-50%'
        elif high_impact_count > 0 or medium_impact_count > 3:
            impact_assessment['overall_impact'] = 'medium'
            impact_assessment['estimated_performance_loss'] = '10-30%'
        
        return impact_assessment
    
    def _generate_performance_recommendations(self, issues: List[Dict[str, Any]], 
                                           optimizations: List[Dict[str, Any]]) -> List[str]:
        """Génère des recommandations de performance"""
        
        recommendations = []
        
        # Recommandations basées sur les issues
        high_impact_issues = [issue for issue in issues if issue.get('impact') == 'high']
        if high_impact_issues:
            recommendations.append(f"⚡ HIGH PRIORITY: Fix {len(high_impact_issues)} high-impact performance issues")
        
        issue_types = [issue.get('type') for issue in issues]
        
        if 'nested_loops' in issue_types:
            recommendations.append("🔄 Optimize nested loops with better algorithms (hash maps, sets)")
        
        if 'queries_in_loops' in issue_types:
            recommendations.append("🗄️ Implement query batching to solve N+1 problems")
        
        if 'frequent_sorting' in issue_types:
            recommendations.append("📊 Reduce sorting operations or use pre-sorted data structures")
        
        # Recommandations basées sur les optimisations
        optimization_types = [opt.get('type') for opt in optimizations]
        
        if 'caching' in optimization_types:
            recommendations.append("💾 Implement caching for frequently called functions")
        
        if 'database_optimization' in optimization_types:
            recommendations.append("🎯 Optimize database queries with specific column selection")
        
        # Recommandations générales
        recommendations.extend([
            "📈 Set up performance monitoring and profiling",
            "🧪 Create performance benchmarks and tests",
            "📊 Regular performance audits",
            "⚡ Consider asynchronous operations where appropriate"
        ])
        
        return recommendations


    def _analyze_relevant_files(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse les fichiers pertinents dans le contexte"""
        file_analysis = {
            'total_files': 0,
            'analyzed_files': [],
            'quality_issues': [],
            'dependencies': set()
        }
        
        relevant_files = context.get('relevant_files', {})
        
        for file_path, file_info in relevant_files.items():
            file_context = file_info.get('context', {})
            
            # Analyser la qualité
            if 'quality_metrics' in file_context:
                metrics = file_context['quality_metrics']
                if metrics.get('code_smells'):
                    file_analysis['quality_issues'].extend([
                        {'file': file_path, 'issue': smell}
                        for smell in metrics['code_smells']
                    ])
            
            # Extraire les dépendances
            if 'dependencies' in file_context:
                file_analysis['dependencies'].update(file_context['dependencies'])
            
            file_analysis['analyzed_files'].append({
                'path': file_path,
                'language': file_context.get('code_analysis', {}).get('language', 'unknown'),
                'complexity': file_context.get('code_analysis', {}).get('complexity_cyclomatic', 0)
            })
        
        file_analysis['total_files'] = len(relevant_files)
        file_analysis['dependencies'] = list(file_analysis['dependencies'])
        
        return file_analysis
    def _track_file_modification(self, file_path: str, modification_type: str, details: Dict[str, Any]):
        """Enregistre une modification de fichier"""
        modification = {
            'file_path': file_path,
            'type': modification_type,
            'details': details,
            'timestamp': datetime.now().isoformat(),
            'agent': self.name
        }
        
        self.file_modifications.append(modification)
        
        # Sauvegarder dans la mémoire
        if hasattr(self, 'memory_manager'):
            self.memory_manager.save_task_result(
                agent_name=self.name,
                project_id=self.project_id,
                task_description=f"File modification: {modification_type}",
                result={'modification': modification},
                execution_time=0.0
            )