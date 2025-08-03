import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional

from core.database_manager import DatabaseManager
from core.contextual_memory_manager import ContextualMemoryManager 
from core.models import AgentConfiguration, CodeSnapshot, ComponentType
from agents.prompt_manager import ModularPromptManager
from agents.specialized_agents import BaseSpecializedAgent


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
