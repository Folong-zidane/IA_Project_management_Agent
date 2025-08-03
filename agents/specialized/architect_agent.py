# Fichier: agents/specialized/architect_agent.py
# CODE COMPLET ET CORRIGÉ

import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional

# --- DÉBUT DES CORRECTIONS ---
# Remplacement des imports relatifs par des imports absolus
from core.database_manager import DatabaseManager
from core.contextual_memory_manager import ContextualMemoryManager 
from core.models import AgentConfiguration, CodeSnapshot, ComponentType
from agents.prompt_manager import ModularPromptManager
from agents.specialized_agents import BaseSpecializedAgent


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
    
    # ... (le reste du fichier reste identique) ...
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