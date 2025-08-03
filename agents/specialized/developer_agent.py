"""
Agent développeur spécialisé dans la génération de code
"""
import json
import os
import re
import ast
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from core.diff_engine import DiffEngine
from core.models import CodeSnapshot, ComponentType
from agents.specialized_agents import BaseSpecializedAgent
from core.database_manager import DatabaseManager
import logging
logger = logging.getLogger(__name__)
class DeveloperAgent(BaseSpecializedAgent):
    """Agent développeur avec capacités de génération de code"""
    
    logger = logging.getLogger(__name__)

    def execute_specialized_task(self, task_description: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Exécute une tâche de développement."""
        task_type = self._classify_development_task(task_description)
        
        # S'assurer que context n'est pas None
        context = context or {}

        if task_type == "code_generation":
            return self._generate_code(task_description, context)
        elif task_type == "code_review":
            return self._review_code(task_description, context)
        elif task_type == "debugging":
            return self._debug_code(task_description, context)
        elif task_type == "refactoring":
            return self._refactor_code(task_description, context)
        elif task_type == "testing":
            return self._generate_tests(task_description, context)
        else:
            # Comportement par défaut pour les tâches non classifiées
            return {
                'success': True,
                'message': f"Tâche de développement générale '{task_description}' reçue.",
                'next_focus': 'Attente de clarification ou de tâche plus spécifique.'
            }

    def _classify_development_task(self, task_description: str) -> str:
        task_lower = task_description.lower()
        if any(word in task_lower for word in ["create", "implement", "build", "develop", "write"]):
            return "code_generation"
        if any(word in task_lower for word in ["review", "check", "analyze"]):
            return "code_review"
        if any(word in task_lower for word in ["fix", "debug", "error", "bug"]):
            return "debugging"
        if any(word in task_lower for word in ["refactor", "improve", "optimize", "clean"]):
            return "refactoring"
        if any(word in task_lower for word in ["test", "unit test", "integration test"]):
            return "testing"
        return "general"



    # Dans la classe DeveloperAgent

    def _generate_code(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Génère du code en utilisant le LLM pour répondre à la description de la tâche."""
        
        self.logger.info(f"Début de la génération de code réelle pour : {task_description}")

        # 1. Préparer le contexte pour le prompt
        project_metadata = context.get('metadata', {})
        project_name = project_metadata.get('name', 'mon-projet')
        tech_stack = project_metadata.get('tech_stack', ['react'])
        
        # Contexte des fichiers existants
        existing_files_summary = "Le projet est actuellement vide. Crée une structure de base complète."
        if context.get('files'):
            existing_files_summary = "Fichiers existants:\n" + "\n".join(context['files'].keys())

        # 2. Construire un prompt puissant pour le LLM
        prompt = f"""
        Tu es un développeur full-stack expert. Ta mission est de générer la structure de fichiers et le code initial pour un nouveau projet.

        DÉTAILS DU PROJET :
        - Nom : "{project_name}"
        - Description : "{project_metadata.get('description', 'Non fournie')}"
        - Technologies : {', '.join(tech_stack)}

        CONTEXTE ACTUEL :
        {existing_files_summary}

        TA TÂCHE SPÉCIFIQUE :
        "{task_description}"

        INSTRUCTIONS DE SORTIE :
        Ta réponse doit être UNIQUEMENT un objet JSON valide, sans aucun texte explicatif avant ou après.
        Cet objet JSON doit représenter la structure complète des fichiers et des dossiers.
        - Les clés sont les noms des fichiers ou des dossiers.
        - Les valeurs sont :
        - Un autre objet JSON pour un dossier.
        - Une chaîne de caractères contenant le code complet pour un fichier.
        
        Assure-toi que le code généré est un bon point de départ, incluant les configurations de base (comme package.json pour un projet React).
        """

        try:
            # 3. Appeler l'agent AutoGen (le LLM) pour obtenir une réponse
            self.logger.info("Envoi du prompt au LLM...")
            response_str = self.autogen_agent.generate_reply(messages=[{"role": "user", "content": prompt}])
            self.logger.info("Réponse reçue du LLM.")

            # 4. Nettoyer et parser la réponse JSON
            cleaned_response = self._clean_llm_json_response(response_str)
            file_structure_nested = json.loads(cleaned_response)
            
            # 5. Aplatir la structure pour la rendre plus facile à utiliser
            generated_files_flat = self._flatten_file_structure(file_structure_nested)
            
            # 6. Retourner le résultat structuré
            return {
                "success": True,
                "task_type": "code_generation",
                "files_generated": generated_files_flat, # Dictionnaire de { "chemin/fichier.js": "contenu..." }
                "message": f"{len(generated_files_flat)} fichiers ont été générés par le LLM."
            }

        except Exception as e:
            self.logger.error(f"Erreur lors de la génération de code : {e}", exc_info=True)
            return {"success": False, "message": str(e)}

# --- AJOUTEZ CES DEUX MÉTHODES HELPER À VOTRE CLASSE DeveloperAgent ---

    def _clean_llm_json_response(self, response: str) -> str:
        """Nettoie une réponse de LLM pour extraire un bloc de code JSON."""
        match = re.search(r'```json\s*(\{.*?\})\s*```', response, re.DOTALL)
        if match:
            return match.group(1)
        # Si pas de ```json, on prend le premier objet JSON trouvé
        match = re.search(r'(\{.*?\})', response, re.DOTALL)
        if match:
            return match.group(1)
        return response.strip()

    def _flatten_file_structure(self, structure: Dict[str, Any], path: str = "") -> Dict[str, str]:
        """Aplatit une structure de fichiers récursive en un dictionnaire de chemins."""
        flat_structure = {}
        for name, content in structure.items():
            # Utilise os.path.join pour gérer correctement les séparateurs de chemin
            current_path = os.path.join(path, name)
            if isinstance(content, dict):
                flat_structure.update(self._flatten_file_structure(content, current_path))
            elif isinstance(content, str):
                flat_structure[current_path] = content
        return flat_structure


  
   

    def _determine_language_from_files(self, file_analysis: Dict[str, Any], context: Dict[str, Any]) -> str:
        """Détermine le langage basé sur les fichiers existants"""
        
        # Compter les langages dans les fichiers analysés
        language_counts = {}
        for file_info in file_analysis.get('analyzed_files', []):
            lang = file_info.get('language', 'unknown')
            if lang != 'unknown':
                language_counts[lang] = language_counts.get(lang, 0) + 1
        
        # Si un langage domine, l'utiliser
        if language_counts:
            dominant_language = max(language_counts.items(), key=lambda x: x[1])[0]
            return dominant_language
                
        # Sinon, utiliser la tech stack du projet
        tech_stack = context.get('project_info', {}).get('tech_stack', [])
        return self._determine_language([], context)

    def _generate_quality_recommendations(self, file_analysis: Dict[str, Any]) -> List[str]:
        """Génère des recommandations de qualité"""
        recommendations = []
        
        # Vérifier le nombre de fichiers
        total_files = len(file_analysis.get('analyzed_files', []))
        if total_files > 50:
            recommendations.append("Consider splitting the project into smaller modules")
        
        # Vérifier les dépendances
        dependencies = file_analysis.get('dependencies', [])
        if len(dependencies) > 20:
            recommendations.append("High number of dependencies detected - consider reducing")
        
        # Vérifier la présence de tests
        has_tests = any('test' in f.get('path', '').lower() for f in file_analysis.get('analyzed_files', []))
        if not has_tests:
            recommendations.append("No test files detected - add unit tests")
        
        return recommendations

    def _find_similar_patterns(self, requirement: Dict[str, Any], file_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Trouve des patterns similaires dans les fichiers existants"""
        similar_patterns = []
        
        req_type = requirement.get('type')
        req_name = requirement.get('name', '').lower()
        
        for file_info in file_analysis.get('analyzed_files', []):
            file_path = file_info.get('path', '')
            
            # Chercher des patterns similaires basés sur le type
            if req_type == 'class':
                # Chercher des classes similaires
                for relevant_file in file_analysis.get('analyzed_files', []):
                    if 'model' in req_name and 'model' in relevant_file.get('path', '').lower():
                        similar_patterns.append({
                            'type': 'naming_convention',
                            'pattern': 'model_pattern',
                            'example_file': relevant_file.get('path')
                        })
            
            elif req_type == 'function':
                # Chercher des fonctions similaires
                if 'api' in req_name or 'endpoint' in req_name:
                    similar_patterns.append({
                        'type': 'api_pattern',
                        'pattern': 'rest_endpoint',
                        'conventions': ['use_http_verbs', 'return_json']
                    })
        
        return similar_patterns

    def _generate_class_with_context(self, requirement: Dict[str, Any], language: str, patterns: List[Dict[str, Any]]) -> str:
        """Génère une classe en tenant compte du contexte et des patterns"""
        
        class_name = requirement["name"]
        description = requirement.get("description", "")
        
        # Adapter le code selon les patterns trouvés
        if any(p.get('pattern') == 'model_pattern' for p in patterns):
            # Générer selon le pattern model
            if language == "python":
                return self._generate_python_model_class(class_name, description)
            elif language == "javascript":
                return self._generate_javascript_model_class(class_name, description)
        
        # Sinon, utiliser la génération standard
        return self._generate_class(requirement, language)


    def _generate_python_model_class(self, class_name: str, description: str) -> str:
            """Génère une classe model Python avec les bonnes pratiques"""
            return f'''"""
        {description}
        """
        from dataclasses import dataclass
        from typing import Optional, List, Dict, Any
        from datetime import datetime

        @dataclass
        class {class_name}:
            """
            {description}
            
            Attributes:
                id: Unique identifier
                created_at: Creation timestamp
                updated_at: Last update timestamp
            """
            id: Optional[str] = None
            created_at: Optional[datetime] = None
            updated_at: Optional[datetime] = None
            
            def __post_init__(self):
                """Initialize timestamps if not provided"""
                if self.created_at is None:
                    self.created_at = datetime.now()
                if self.updated_at is None:
                    self.updated_at = datetime.now()
            
            def to_dict(self) -> Dict[str, Any]:
                """Convert to dictionary representation"""
                return {{
                    'id': self.id,
                    'created_at': self.created_at.isoformat() if self.created_at else None,
                    'updated_at': self.updated_at.isoformat() if self.updated_at else None,
                }}
            
            @classmethod
            def from_dict(cls, data: Dict[str, Any]) -> '{class_name}':
                """Create instance from dictionary"""
                return cls(
                    id=data.get('id'),
                    created_at=datetime.fromisoformat(data['created_at']) if data.get('created_at') else None,
                    updated_at=datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None,
                )
            def __str__(self):'''

    def _generate_javascript_model_class(self, class_name: str, description: str) -> str:
            """Génère une classe model JavaScript avec les bonnes pratiques"""
            return f'''/**
        * {description}
        */
        class {class_name} {{
            /**
            * Create a new {class_name} instance
            * @param {{Object}} data - Initial data
            */
            constructor(data = {{}}) {{
                this.id = data.id || null;
                this.createdAt = data.createdAt || new Date();
                this.updatedAt = data.updatedAt || new Date();
            }}
            
            /**
            * Convert to plain object
            * @returns {{Object}} Plain object representation
            */
            toJSON() {{
                return {{
                    id: this.id,
                    createdAt: this.createdAt.toISOString(),
                    updatedAt: this.updatedAt.toISOString(),
                }};
            }}
            
            /**
            * Create instance from plain object
            * @param {{Object}} data - Plain object data
            * @returns {{{class_name}}} New instance
            */
            static fromJSON(data) {{
                return new {class_name}({{
                    ...data,
                    createdAt: data.createdAt ? new Date(data.createdAt) : undefined,
                    updatedAt: data.updatedAt ? new Date(data.updatedAt) : undefined,
                }});
            }}
    
            /**
            * Validate the instance
            * @returns {{boolean}} True if valid
            */
            validate() {{
                // Add validation logic here
                return true;
            }}
        }}

        module.exports = {class_name};
        '''



    
    
    def _extract_error_info(self, task_description: str) -> Dict[str, Any]:
        """Extrait les informations d'erreur de la description"""
        error_info = {
            "error_message": "",
            "error_type": "unknown",
            "line": None,
            "detected_errors": []
        }
        
        # Patterns pour détecter les types d'erreur
        error_patterns = {
            "syntax_error": r"SyntaxError|syntax error|invalid syntax",
            "name_error": r"NameError|name .* is not defined|undefined",
            "type_error": r"TypeError|type error|incompatible type",
            "value_error": r"ValueError|invalid value",
            "import_error": r"ImportError|ModuleNotFoundError|cannot import"
        }
        
        for error_type, pattern in error_patterns.items():
            if re.search(pattern, task_description, re.IGNORECASE):
                error_info["detected_errors"].append(error_type)
                error_info["error_type"] = error_type
        
        # Extraire le message d'erreur
        error_match = re.search(r"error:?\s*(.+)", task_description, re.IGNORECASE)
        if error_match:
            error_info["error_message"] = error_match.group(1)
        
        # Extraire le numéro de ligne si présent
        line_match = re.search(r"line\s*(\d+)", task_description, re.IGNORECASE)
        if line_match:
            error_info["line"] = int(line_match.group(1))
        
        return error_info


    def _debug_code(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Debug du code"""
        
        error_info = self._extract_error_info(task_description)
        code_context = context.get("code", "")
        
        # Analyser l'erreur
        error_analysis = self._analyze_error(error_info, code_context)
        
        # Proposer des solutions
        solutions = self._propose_solutions(error_analysis)
        
        # Générer le code corrigé si possible
        fixed_code = None
        if solutions and code_context:
            fixed_code = self._apply_fix(code_context, solutions[0])
        
        return {
            "success": True,
            "task_type": "debugging",
            "error_analysis": error_analysis,
            "proposed_solutions": solutions,
            "fixed_code": fixed_code,
            "confidence": self._calculate_fix_confidence(error_analysis, solutions)
        }
    

    def _review_code(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Effectue une revue de code avec contexte des fichiers"""
        
        # Analyser les fichiers pertinents
        file_analysis = self._analyze_relevant_files(context)
        files_to_review = context.get("relevant_files", {})
        
        review_results = {}
        
        for file_path, file_info in files_to_review.items():
            file_context = file_info.get('context', {})
            
            # Utiliser les métriques de qualité existantes
            existing_metrics = file_context.get('quality_metrics', {})
            
            # Effectuer une revue détaillée
            review = self._analyze_code_file_with_context(file_path, file_context, existing_metrics)
            review_results[file_path] = review
            
            # Tracker les problèmes trouvés
            if review.get('issues'):
                self._track_file_modification(file_path, "review_completed", {
                    "issues_found": len(review.get('issues', [])),
                    "critical_issues": len([i for i in review.get('issues', []) if i.get('severity') == 'critical'])
                })
        
        # Résumé global avec contexte
        total_issues = sum(len(r.get("issues", [])) for r in review_results.values())
        critical_issues = sum(
            len([i for i in r.get("issues", []) if i.get("severity") == "critical"])
            for r in review_results.values()
        )
        
        # Comparer avec les métriques du projet
        project_summary = context.get('project_info', {})
        
        return {
            "success": True,
            "task_type": "code_review",
            "files_reviewed": len(files_to_review),
            "total_issues": total_issues,
            "critical_issues": critical_issues,
            "review_results": review_results,
            "file_analysis": file_analysis,
            "quality_comparison": self._compare_quality_metrics(review_results, project_summary),
            "recommendations": self._generate_review_recommendations_with_context(review_results, file_analysis)
        }

    def _analyze_code_file_with_context(self, file_path: str, file_context: Dict[str, Any], existing_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Analyse un fichier avec son contexte existant"""
        
        # Commencer avec les métriques existantes
        analysis = {
            "file_path": file_path,
            "language": file_context.get('code_analysis', {}).get('language', 'unknown'),
            "lines_of_code": file_context.get('code_analysis', {}).get('lines_code', 0),
            "existing_quality_score": existing_metrics.get('maintainability_score', 0),
            "issues": [],
            "metrics": {},
            "suggestions": []
        }
        
        # Ajouter les problèmes existants non résolus
        for issue_type in ['code_smells', 'security_issues', 'performance_issues']:
            existing_issues = existing_metrics.get(issue_type, [])
            for issue in existing_issues:
                analysis['issues'].append({
                    **issue,
                    'source': 'existing_analysis',
                    'previously_detected': True
                })
        
        # Effectuer une nouvelle analyse si le contenu est disponible
        content_preview = file_context.get('content_preview', '')
        if content_preview:
            new_analysis = self._analyze_code_file(file_path, content_preview)
            
            # Fusionner avec l'analyse existante
            for new_issue in new_analysis.get('issues', []):
                # Vérifier si c'est un nouveau problème
                is_new = True
                for existing_issue in analysis['issues']:
                    if (existing_issue.get('type') == new_issue.get('type') and 
                        existing_issue.get('line') == new_issue.get('line')):
                        is_new = False
                        break
                
                if is_new:
                    new_issue['source'] = 'current_review'
                    new_issue['newly_detected'] = True
                    analysis['issues'].append(new_issue)
        
        # Générer des suggestions basées sur le contexte
        analysis['suggestions'] = self._generate_contextual_suggestions(analysis, file_context)
        
        return analysis
    
    def _compare_quality_metrics(self, review_results: Dict[str, Any], project_summary: Dict[str, Any]) -> Dict[str, Any]:
        """Compare les métriques de qualité avec les standards du projet"""
        
        comparison = {
            "meets_standards": True,
            "deviations": [],
            "improvements": [],
            "regressions": []
        }
        
        # Calculer les métriques moyennes des fichiers revus
        if review_results:
            avg_issues_per_file = sum(len(r.get('issues', [])) for r in review_results.values()) / len(review_results)
            
            # Comparer avec les standards du projet (si définis)
            project_standards = project_summary.get('quality_standards', {})
            max_issues_per_file = project_standards.get('max_issues_per_file', 10)
            
            if avg_issues_per_file > max_issues_per_file:
                comparison['meets_standards'] = False
                comparison['deviations'].append({
                    'metric': 'issues_per_file',
                    'actual': avg_issues_per_file,
                    'expected': max_issues_per_file
                })
        
        return comparison

    def _refactor_code(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Refactorise le code"""
        
        code_to_refactor = context.get("code", "")
        refactoring_goals = self._extract_refactoring_goals(task_description)
        
        # Analyser le code existant
        code_analysis = self._analyze_code_structure(code_to_refactor)
        
        # Identifier les opportunités de refactoring
        opportunities = self._identify_refactoring_opportunities(code_analysis, refactoring_goals)
        
        # Appliquer les refactorings
        refactored_code = self._apply_refactorings(code_to_refactor, opportunities)
        
        return {
            "success": True,
            "task_type": "refactoring",
            "original_code": code_to_refactor,
            "refactored_code": refactored_code,
            "refactoring_applied": opportunities,
            "improvements": self._calculate_improvements(code_analysis, refactored_code)
        }

        
    def _generate_contextual_suggestions(self, analysis: Dict[str, Any], file_context: Dict[str, Any]) -> List[str]:
        """Génère des suggestions contextuelles pour un fichier"""
        suggestions = []
        
        # Suggestions basées sur le type de fichier
        file_type = file_context.get('metadata', {}).get('file_type', '')
        
        if file_type == 'python':
            if analysis.get('lines_of_code', 0) > 300:
                suggestions.append("Consider splitting this module into smaller, focused modules")
            
            # Vérifier les imports
            imports = file_context.get('code_analysis', {}).get('imports', [])
            if len(imports) > 20:
                suggestions.append("High number of imports detected - consider refactoring dependencies")
        
        elif file_type == 'javascript':
            # Vérifier l'utilisation de patterns modernes
            if 'var ' in file_context.get('content_preview', ''):
                suggestions.append("Migrate from 'var' to 'let' and 'const' for better scoping")
        
        # Suggestions basées sur la complexité
        complexity = file_context.get('code_analysis', {}).get('complexity_cyclomatic', 0)
        if complexity > 15:
            suggestions.append(f"High cyclomatic complexity ({complexity}) - consider breaking down complex functions")
        
        # Suggestions basées sur les dépendances
        dependencies = file_context.get('dependencies', [])
        if len(dependencies) > 10:
            suggestions.append("Consider reducing external dependencies for better maintainability")
        
        return suggestions
    
    def _generate_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Génère des tests"""
        
        code_to_test = context.get("code", "")
        test_type = self._determine_test_type(task_description)
        
        # Analyser le code à tester
        testable_elements = self._extract_testable_elements(code_to_test)
        
        # Générer les tests
        test_files = {}
        
        for element in testable_elements:
            test_code = self._generate_test_for_element(element, test_type)
            test_filename = f"test_{element['name']}.py"
            test_files[test_filename] = test_code
        
        return {
            "success": True,
            "task_type": "testing",
            "test_type": test_type,
            "test_files": test_files,
            "coverage_estimate": self._estimate_test_coverage(testable_elements, test_files)
        }

    def _generate_review_recommendations_with_context(self, review_results: Dict[str, Any], file_analysis: Dict[str, Any]) -> List[str]:
        """Génère des recommandations de revue avec contexte"""
        recommendations = []
        
        # Analyser les tendances dans les problèmes
        all_issues = []
        for result in review_results.values():
            all_issues.extend(result.get('issues', []))
        
        # Grouper par type de problème
        issue_patterns = {}
        for issue in all_issues:
            issue_type = issue.get('type', 'unknown')
            issue_patterns[issue_type] = issue_patterns.get(issue_type, 0) + 1
        
        # Recommandations basées sur les patterns
        if issue_patterns.get('security', 0) > 2:
            recommendations.append("🔒 Security: Implement security code review checklist")
        
        if issue_patterns.get('performance', 0) > 3:
            recommendations.append("⚡ Performance: Add performance benchmarks to CI/CD")
        
        # Recommandations basées sur l'analyse des fichiers
        if file_analysis.get('total_files', 0) > 20:
            recommendations.append("📁 Consider modularizing the codebase for better organization")
        
        # Recommandations basées sur les dépendances
        unique_deps = set(file_analysis.get('dependencies', []))
        if len(unique_deps) > 30:
            recommendations.append("📦 Review and consolidate dependencies")
        
        return recommendations
    
    def _extract_requirements(self, task_description: str) -> List[Dict[str, Any]]:
        """Extrait les exigences de la description"""
        
        requirements = []
        
        # Recherche de patterns courants
        class_matches = re.findall(r'class\s+(\w+)', task_description, re.IGNORECASE)
        for class_name in class_matches:
            requirements.append({
                "type": "class",
                "name": class_name,
                "description": f"Create class {class_name}"
            })
        
        function_matches = re.findall(r'function\s+(\w+)', task_description, re.IGNORECASE)
        for func_name in function_matches:
            requirements.append({
                "type": "function",
                "name": func_name,
                "description": f"Create function {func_name}"
            })
        
        # Si aucun pattern spécifique, créer une exigence générale
        if not requirements:
            requirements.append({
                "type": "module",
                "name": "main",
                "description": task_description
            })
        
        return requirements
    
    def _determine_language(self, requirements: List[Dict], context: Dict[str, Any]) -> str:
        """Détermine le langage de programmation à utiliser"""
        
        # Vérifier le contexte du projet
        tech_stack = context.get("tech_stack", [])
        
        if "python" in tech_stack:
            return "python"
        elif "javascript" in tech_stack or "node" in tech_stack:
            return "javascript"
        elif "java" in tech_stack:
            return "java"
        elif "cpp" in tech_stack or "c++" in tech_stack:
            return "cpp"
        else:
            return "python"  # Par défaut
    
    def _generate_class(self, requirement: Dict[str, Any], language: str) -> str:
        """Génère une classe"""
        
        class_name = requirement["name"]
        description = requirement.get("description", "")
        
        if language == "python":
            return f'''class {class_name}:
    """
    {description}
    """
    
    def __init__(self):
        """Initialize {class_name}"""
        pass
    
    def __str__(self):
        return f"{class_name}()"
    
    def __repr__(self):
        return self.__str__()
'''
        
        elif language == "javascript":
            return f'''class {class_name} {{
    /**
     * {description}
     */
    constructor() {{
        // Initialize {class_name}
    }}
    
    toString() {{
        return `{class_name}()`;
    }}
}}

module.exports = {class_name};
'''
        
        elif language == "java":
            return f'''public class {class_name} {{
    /**
     * {description}
     */
    
    public {class_name}() {{
        // Initialize {class_name}
    }}
    
    @Override
    public String toString() {{
        return "{class_name}()";
    }}
}}
'''
        
        return f"// {class_name} - {description}"
    
    def _generate_function(self, requirement: Dict[str, Any], language: str) -> str:
        """Génère une fonction"""
        
        func_name = requirement["name"]
        description = requirement.get("description", "")
        
        if language == "python":
            return f'''def {func_name}():
    """
    {description}
    """
    # TODO: Implement {func_name}
    pass
'''
        
        elif language == "javascript":
            return f'''/**
 * {description}
 */
function {func_name}() {{
    // TODO: Implement {func_name}
}}

module.exports = {func_name};
'''
        
        elif language == "java":
            return f'''/**
 * {description}
 */
public static void {func_name}() {{
    // TODO: Implement {func_name}
}}
'''
        
        return f"// {func_name} - {description}"
    
    def _generate_module(self, requirement: Dict[str, Any], language: str) -> str:
        """Génère un module"""
        
        module_name = requirement["name"]
        description = requirement.get("description", "")
        
        if language == "python":
            return f'''"""
{module_name} module
{description}
"""

def main():
    """Main function"""
    print("Hello from {module_name}")

if __name__ == "__main__":
    main()
'''
        
        elif language == "javascript":
            return f'''/**
 * {module_name} module
 * {description}
 */

function main() {{
    console.log("Hello from {module_name}");
}}

if (require.main === module) {{
    main();
}}

module.exports = {{ main }};
'''
        
        return f"// {module_name} - {description}"
    
    
    def _analyze_code_file(self, file_path: str, content: str) -> Dict[str, Any]:
        """Analyse un fichier de code"""
        
        analysis = {
            "file_path": file_path,
            "language": self._detect_language(file_path),
            "lines_of_code": len(content.splitlines()),
            "issues": [],
            "metrics": {},
            "suggestions": []
        }
        
        # Analyser selon le langage
        if analysis["language"] == "python":
            analysis.update(self._analyze_python_code(content))
        elif analysis["language"] == "javascript":
            analysis.update(self._analyze_javascript_code(content))
        
        return analysis
    
    def _analyze_python_code(self, code: str) -> Dict[str, Any]:
        """Analyse spécifique au code Python"""
        
        issues = []
        metrics = {}
        
        try:
            tree = ast.parse(code)
            
            # Compter les éléments
            functions = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
            classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
            
            metrics["functions_count"] = len(functions)
            metrics["classes_count"] = len(classes)
            
            # Vérifier les bonnes pratiques
            for func in functions:
                if not ast.get_docstring(func):
                    issues.append({
                        "type": "missing_docstring",
                        "severity": "medium",
                        "line": func.lineno,
                        "message": f"Function '{func.name}' is missing a docstring"
                    })
            
            for cls in classes:
                if not ast.get_docstring(cls):
                    issues.append({
                        "type": "missing_docstring",
                        "severity": "medium", 
                        "line": cls.lineno,
                        "message": f"Class '{cls.name}' is missing a docstring"
                    })
            
        except SyntaxError as e:
            issues.append({
                "type": "syntax_error",
                "severity": "critical",
                "line": e.lineno,
                "message": f"Syntax error: {e.msg}"
            })
        
        return {"issues": issues, "metrics": metrics}
    
    def _analyze_javascript_code(self, code: str) -> Dict[str, Any]:
        """Analyse spécifique au code JavaScript"""
        
        issues = []
        metrics = {}
        
        # Analyse basique avec regex
        functions = re.findall(r'function\s+(\w+)', code)
        classes = re.findall(r'class\s+(\w+)', code)
        
        metrics["functions_count"] = len(functions)
        metrics["classes_count"] = len(classes)
        
        # Vérifier les bonnes pratiques
        if "var " in code:
            issues.append({
                "type": "deprecated_var",
                "severity": "low",
                "message": "Use 'let' or 'const' instead of 'var'"
            })
        
        if "eval(" in code:
            issues.append({
                "type": "security_risk",
                "severity": "high",
                "message": "Avoid using eval() - security risk"
            })
        
        return {"issues": issues, "metrics": metrics}
    
    def _detect_language(self, file_path: str) -> str:
        """Détecte le langage d'un fichier"""
        
        extension = file_path.split('.')[-1].lower()
        
        language_map = {
            "py": "python",
            "js": "javascript",
            "ts": "typescript",
            "java": "java",
            "cpp": "cpp",
            "c": "c"
        }
        
        return language_map.get(extension, "unknown")
    
    def _load_code_templates(self) -> Dict[str, Dict[str, str]]:
        """Charge les templates de code"""
        
        return {
            "python": {
                "class": '''class {name}:
    """
    {description}
    """
    
    def __init__(self):
        pass
''',
                "function": '''def {name}():
    """
    {description}
    """
    pass
'''
            },
            "javascript": {
                "class": '''class {name} {{
    /**
     * {description}
     */
    constructor() {{
        
    }}
}}
''',
                "function": '''/**
 * {description}
 */
function {name}() {{
    
}}
'''
            }
        }
    
    def _generate_filename(self, name: str, language: str) -> str:
        """Génère un nom de fichier approprié selon le langage"""
        # Extensions par langage
        extensions = {
            'python': '.py',
            'javascript': '.js',
            'typescript': '.ts',
            'java': '.java',
            'cpp': '.cpp',
            'csharp': '.cs',
            'go': '.go',
            'rust': '.rs'
        }
        
        # Convertir le nom en snake_case pour Python, camelCase pour JS, etc.
        if language == 'python':
            filename = self._to_snake_case(name)
        elif language in ['javascript', 'typescript']:
            filename = self._to_camel_case(name)
        elif language == 'java':
            filename = name[0].upper() + name[1:] if name else name
        else:
            filename = name.lower()
        
        return filename + extensions.get(language, '.txt')
        
    def _extract_error_message(self, text: str) -> str:
        """Extrait le message d'erreur du texte"""
        
        # Chercher des patterns de messages d'erreur
        error_patterns = [
            r"Error:\s*(.+)",
            r"Exception:\s*(.+)",
            r"Traceback.*?(\w+Error:\s*.+)",
        ]
        
        for pattern in error_patterns:
            match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return ""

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