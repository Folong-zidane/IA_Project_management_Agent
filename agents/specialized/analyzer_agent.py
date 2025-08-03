import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

from core.database_manager import DatabaseManager
from core.contextual_memory_manager import ContextualMemoryManager # C'est ici que se trouvait l'erreur principale
from core.models import AgentConfiguration, CodeSnapshot, ComponentType
from agents.prompt_manager import ModularPromptManager
from agents.specialized_agents import BaseSpecializedAgent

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
