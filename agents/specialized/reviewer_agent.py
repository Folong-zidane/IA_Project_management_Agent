import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

from core.database_manager import DatabaseManager
from core.contextual_memory_manager import ContextualMemoryManager # Correction ici
from core.models import AgentConfiguration, CodeSnapshot, ComponentType
from agents.prompt_manager import ModularPromptManager # Correction ici
from agents.specialized_agents import BaseSpecializedAgent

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
            security_headers = ['X-Frame-Options', 'X-Content-Type-Options', 'X-XSS-Protection']
            missing_headers = [h for h in security_headers if h not in content]
            
            if missing_headers:
                compliance_issues.append({
                    'type': 'Missing Security Headers',
                    'severity': 'medium',
                    'file': file_path,
                    'description': f'Missing security headers: {", ".join(missing_headers)}',
                    'standard': 'OWASP Security Headers'
                })
        
        # Vérifier l'utilisation de HTTPS
        if 'http://' in content and 'localhost' not in content:
            compliance_issues.append({
                'type': 'Insecure HTTP',
                'severity': 'high',
                'file': file_path,
                'description': 'HTTP URLs found - should use HTTPS',
                'standard': 'Transport Security'
            })
        
        # Vérifier la validation d'entrée
        if 'request.' in content and 'validate' not in content.lower():
            compliance_issues.append({
                'type': 'Missing Input Validation',
                'severity': 'medium',
                'file': file_path,
                'description': 'Input validation not detected',
                'standard': 'Input Validation Best Practices'
            })
        
        return compliance_issues
    
    def _assess_security_risk_level(self, security_issues: List[Dict[str, Any]]) -> str:
        """Évalue le niveau de risque de sécurité global"""
        
        if not security_issues:
            return 'low'
        
        critical_count = len([i for i in security_issues if i.get('severity') == 'critical'])
        high_count = len([i for i in security_issues if i.get('severity') == 'high'])
        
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
        critical_issues = [i for i in security_issues if i.get('severity') == 'critical']
        if critical_issues:
            recommendations.append(f"🚨 CRITICAL: Fix {len(critical_issues)} critical security vulnerabilities immediately")
        
        # Recommandations par type de vulnérabilité
        issue_types = {}
        for issue in security_issues:
            issue_type = issue.get('type', 'unknown')
            issue_types[issue_type] = issue_types.get(issue_type, 0) + 1
        
        if 'Hardcoded Secrets' in issue_types:
            recommendations.append("🔐 Move all secrets to environment variables or secure vaults")
        
        if 'SQL Injection' in issue_types:
            recommendations.append("🛡️ Implement parameterized queries and input validation")
        
        if 'XSS Risk' in issue_types:
            recommendations.append("🧹 Sanitize all user inputs and use safe DOM manipulation")
        
        if 'Debug Mode Enabled' in issue_types:
            recommendations.append("⚙️ Disable debug mode in production environments")
        
        # Recommandations générales
        recommendations.extend([
            "📋 Conduct regular security audits",
            "🔍 Implement automated security scanning in CI/CD",
            "📚 Provide security training to development team"
        ])
        
        return recommendations
    
    def _analyze_architecture_quality(self, files: Dict[str, Any], project_info: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse la qualité de l'architecture"""
        
        architecture_analysis = {
            'structure_type': 'unknown',
            'layers_identified': [],
            'patterns_used': [],
            'coupling_level': 'medium',
            'cohesion_level': 'medium',
            'scalability': {},
            'maintainability_score': 7.0
        }
        
        file_paths = list(files.keys())
        
        # Identifier le type de structure
        if any('controller' in path.lower() for path in file_paths):
            architecture_analysis['structure_type'] = 'MVC'
        elif any('service' in path.lower() for path in file_paths):
            architecture_analysis['structure_type'] = 'Service-Oriented'
        elif len(file_paths) < 5:
            architecture_analysis['structure_type'] = 'Monolithic'
        else:
            architecture_analysis['structure_type'] = 'Layered'
        
        # Identifier les couches
        layers = set()
        for path in file_paths:
            path_lower = path.lower()
            if 'controller' in path_lower or 'view' in path_lower:
                layers.add('Presentation')
            elif 'service' in path_lower or 'business' in path_lower:
                layers.add('Business Logic')
            elif 'model' in path_lower or 'entity' in path_lower:
                layers.add('Data')
            elif 'repository' in path_lower or 'dao' in path_lower:
                layers.add('Data Access')
        
        architecture_analysis['layers_identified'] = list(layers)
        
        # Identifier les patterns utilisés
        patterns = set()
        for file_path, file_info in files.items():
            content = file_info.get('content_preview', '')
            if 'factory' in file_path.lower() or 'Factory' in content:
                patterns.add('Factory Pattern')
            if 'observer' in file_path.lower() or 'Observer' in content:
                patterns.add('Observer Pattern')
            if 'singleton' in content.lower():
                patterns.add('Singleton Pattern')
            if 'repository' in file_path.lower():
                patterns.add('Repository Pattern')
        
        architecture_analysis['patterns_used'] = list(patterns)
        
        # Analyser la scalabilité
        architecture_analysis['scalability'] = self._analyze_scalability_factors(files, project_info)
        
        return architecture_analysis
    
    def _analyze_scalability_factors(self, files: Dict[str, Any], project_info: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse les facteurs de scalabilité"""
        
        scalability = {
            'horizontal_scaling_readiness': 'medium',
            'database_scalability': 'medium',
            'caching_strategy': 'none',
            'bottlenecks': []
        }
        
        # Analyser la préparation au scaling horizontal
        stateful_indicators = 0
        for file_path, file_info in files.items():
            content = file_info.get('content_preview', '')
            if 'session' in content.lower() or 'global ' in content:
                stateful_indicators += 1
        
        if stateful_indicators == 0:
            scalability['horizontal_scaling_readiness'] = 'high'
        elif stateful_indicators > 3:
            scalability['horizontal_scaling_readiness'] = 'low'
        
        # Analyser la scalabilité de la base de données
        db_files = [f for f in files.keys() if 'model' in f.lower() or 'entity' in f.lower()]
        if len(db_files) > 10:
            scalability['database_scalability'] = 'low'
            scalability['bottlenecks'].append('Large number of database entities')
        
        # Détecter les stratégies de cache
        cache_indicators = ['cache', 'redis', 'memcached']
        for file_path, file_info in files.items():
            content = file_info.get('content_preview', '').lower()
            if any(indicator in content for indicator in cache_indicators):
                scalability['caching_strategy'] = 'implemented'
                break
        
        return scalability
    
    def _identify_architecture_issues(self, architecture_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les problèmes architecturaux"""
        
        issues = []
        
        # Vérifier la séparation des couches
        layers = architecture_analysis.get('layers_identified', [])
        if len(layers) < 3:
            issues.append({
                'type': 'insufficient_layering',
                'severity': 'medium',
                'description': 'Insufficient architectural layering detected',
                'impact': 'Reduces maintainability and testability'
            })
        
        # Vérifier l'utilisation de patterns
        patterns = architecture_analysis.get('patterns_used', [])
        if len(patterns) < 2:
            issues.append({
                'type': 'limited_patterns',
                'severity': 'low',
                'description': 'Limited use of design patterns',
                'impact': 'May indicate less structured code organization'
            })
        
        # Vérifier la scalabilité
        scalability = architecture_analysis.get('scalability', {})
        if scalability.get('horizontal_scaling_readiness') == 'low':
            issues.append({
                'type': 'poor_scalability',
                'severity': 'high',
                'description': 'Architecture not ready for horizontal scaling',
                'impact': 'Will limit system growth and performance'
            })
        
        if scalability.get('caching_strategy') == 'none':
            issues.append({
                'type': 'no_caching',
                'severity': 'medium',
                'description': 'No caching strategy implemented',
                'impact': 'May cause performance issues under load'
            })
        
        return issues
    
    def _evaluate_architecture_best_practices(self, architecture_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Évalue la conformité aux bonnes pratiques architecturales"""
        
        compliance = {
            'solid_principles': 'partial',
            'separation_of_concerns': 'good',
            'dependency_management': 'medium',
            'overall_score': 7.0
        }
        
        # Évaluer les principes SOLID
        patterns = architecture_analysis.get('patterns_used', [])
        layers = architecture_analysis.get('layers_identified', [])
        
        solid_score = 0
        if 'Repository Pattern' in patterns:
            solid_score += 1  # Dependency Inversion
        if len(layers) >= 3:
            solid_score += 1  # Single Responsibility
        if 'Factory Pattern' in patterns:
            solid_score += 1  # Open/Closed
        
        if solid_score >= 2:
            compliance['solid_principles'] = 'good'
        elif solid_score == 1:
            compliance['solid_principles'] = 'partial'
        else:
            compliance['solid_principles'] = 'poor'
        
        # Évaluer la séparation des préoccupations
        if len(layers) >= 4:
            compliance['separation_of_concerns'] = 'excellent'
        elif len(layers) >= 3:
            compliance['separation_of_concerns'] = 'good'
        elif len(layers) >= 2:
            compliance['separation_of_concerns'] = 'fair'
        else:
            compliance['separation_of_concerns'] = 'poor'
        
        return compliance
    
    def _generate_architecture_recommendations(self, architecture_issues: List[Dict[str, Any]]) -> List[str]:
        """Génère des recommandations architecturales"""
        
        recommendations = []
        
        issue_types = [issue.get('type') for issue in architecture_issues]
        
        if 'insufficient_layering' in issue_types:
            recommendations.append("🏗️ Implement proper architectural layering (Presentation, Business, Data)")
        
        if 'limited_patterns' in issue_types:
            recommendations.append("🎨 Introduce design patterns for better code organization")
        
        if 'poor_scalability' in issue_types:
            recommendations.append("📈 Refactor for horizontal scalability (stateless design)")
        
        if 'no_caching' in issue_types:
            recommendations.append("⚡ Implement caching strategy for better performance")
        
        # Recommandations générales
        recommendations.extend([
            "📐 Follow SOLID principles in design decisions",
            "🔄 Implement dependency injection for better testability",
            "📊 Monitor and measure architectural metrics"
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
        high_impact_issues = len([i for i in issues if i.get('impact') == 'high'])
        performance_review['performance_score'] -= (high_impact_issues * 2.0)
        performance_review['performance_score'] = max(performance_review['performance_score'], 0.0)
        
        return performance_review
    
    def _identify_performance_bottlenecks(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Identifie les goulots d'étranglement de performance"""
        
        bottlenecks = []
        
        # Analyser la complexité algorithmique
        if content.count('for ') > 1 and any(line.strip().startswith('for ') for line in content.split('\n')):
            bottlenecks.append({
                'type': 'algorithmic_complexity',
                'impact': 'high',
                'file': file_path,
                'description': 'Nested loops detected - potential O(n²) complexity'
            })
        
        # Analyser les accès base de données
        if ('SELECT' in content.upper() or '.get(' in content) and ('for ' in content or 'while ' in content):
            bottlenecks.append({
                'type': 'database_n_plus_one',
                'impact': 'high',
                'file': file_path,
                'description': 'Potential N+1 database query problem'
            })
        
        # Analyser les opérations I/O synchrones
        if 'requests.get(' in content or 'urllib.request' in content:
            bottlenecks.append({
                'type': 'synchronous_io',
                'impact': 'medium',
                'file': file_path,
                'description': 'Synchronous I/O operations may block execution'
            })
        
        # Analyser les opérations coûteuses
        expensive_ops = ['sort(', 'sorted(', '.join(', 'regex.compile']
        found_ops = [op for op in expensive_ops if op in content]
        if len(found_ops) > 3:
            bottlenecks.append({
                'type': 'expensive_operations',
                'impact': 'medium',
                'file': file_path,
                'description': f'Multiple expensive operations: {", ".join(found_ops)}'
            })
        
        return bottlenecks
    
    def _identify_performance_optimizations(self, content: str, file_path: str) -> List[Dict[str, Any]]:
        """Identifie les opportunités d'optimisation de performance"""
        
        optimizations = []
        
        # Opportunités de mise en cache
        if 'def ' in content and 'return' in content:
            optimizations.append({
                'type': 'caching',
                'benefit': 'medium',
                'file': file_path,
                'description': 'Consider caching results of expensive computations'
            })
        
        # Optimisations de base de données
        if 'SELECT *' in content.upper():
            optimizations.append({
                'type': 'database_optimization',
                'benefit': 'medium',
                'file': file_path,
                'description': 'Use specific column selection instead of SELECT *'
            })
        
        # Optimisations d'algorithmes
        if 'in ' in content and '[' in content:
            optimizations.append({
                'type': 'data_structure_optimization',
                'benefit': 'low',
                'file': file_path,
                'description': 'Consider using sets for membership testing instead of lists'
            })
        
        # Optimisations de concurrence
        if 'requests.' in content and content.count('requests.') > 2:
            optimizations.append({
                'type': 'concurrency',
                'benefit': 'high',
                'file': file_path,
                'description': 'Consider using async/await or threading for concurrent requests'
            })
        
        return optimizations
    
    def _assess_performance_impact(self, performance_issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Évalue l'impact global sur les performances"""
        
        impact_assessment = {
            'overall_impact': 'low',
            'critical_areas': [],
            'performance_risk': 'low'
        }
        
        high_impact_count = len([i for i in performance_issues if i.get('impact') == 'high'])
        medium_impact_count = len([i for i in performance_issues if i.get('impact') == 'medium'])
        
        if high_impact_count > 2:
            impact_assessment['overall_impact'] = 'high'
            impact_assessment['performance_risk'] = 'high'
        elif high_impact_count > 0 or medium_impact_count > 3:
            impact_assessment['overall_impact'] = 'medium'
            impact_assessment['performance_risk'] = 'medium'
        
        # Identifier les zones critiques
        issue_types = {}
        for issue in performance_issues:
            issue_type = issue.get('type', 'unknown')
            if issue_type not in issue_types:
                issue_types[issue_type] = []
            issue_types[issue_type].append(issue)
        
        for issue_type, issues in issue_types.items():
            if len(issues) > 1 or any(i.get('impact') == 'high' for i in issues):
                impact_assessment['critical_areas'].append(issue_type)
        
        return impact_assessment
    
    def _generate_performance_recommendations(self, issues: List[Dict[str, Any]], optimizations: List[Dict[str, Any]]) -> List[str]:
        """Génère des recommandations de performance"""
        
        recommendations = []
        
        # Recommandations basées sur les issues
        high_impact_issues = [i for i in issues if i.get('impact') == 'high']
        if high_impact_issues:
            recommendations.append(f"⚡ HIGH PRIORITY: Address {len(high_impact_issues)} high-impact performance issues")
        
        # Recommandations par type d'issue
        issue_types = [issue.get('type') for issue in issues]
        
        if 'algorithmic_complexity' in issue_types:
            recommendations.append("🔄 Optimize algorithms to reduce time complexity")
        
        if 'database_n_plus_one' in issue_types:
            recommendations.append("🗃️ Implement query batching or eager loading")
        
        if 'synchronous_io' in issue_types:
            recommendations.append("⚡ Consider asynchronous I/O operations")
        
        # Recommandations basées sur les optimisations
        high_benefit_opts = [o for o in optimizations if o.get('benefit') == 'high']
        if high_benefit_opts:
            recommendations.append(f"🚀 Implement {len(high_benefit_opts)} high-benefit optimizations")
        
        # Recommandations générales
        recommendations.extend([
            "📊 Implement performance monitoring and profiling",
            "🧪 Create performance benchmarks and tests",
            "📈 Monitor key performance metrics in production"
        ])
        
        return recommendations
