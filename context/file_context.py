"""
Gestionnaire de contexte spécifique aux fichiers.

Ce module gère les métadonnées des fichiers, l'analyse de code,
les métriques de qualité et l'historique des modifications.
"""

import os
import json
import logging
import hashlib
import ast
import re
from datetime import datetime
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
from collections import defaultdict

logger = logging.getLogger(__name__)

@dataclass
class FileMetadata:
    """Métadonnées d'un fichier"""
    path: str
    name: str
    extension: str
    size: int
    created_at: datetime
    modified_at: datetime
    accessed_at: datetime
    file_type: str
    encoding: str
    hash_md5: str
    hash_sha256: str

@dataclass
class CodeAnalysis:
    """Analyse de code d'un fichier"""
    language: str
    lines_total: int
    lines_code: int
    lines_comment: int
    lines_blank: int
    functions: List[Dict[str, Any]]
    classes: List[Dict[str, Any]]
    imports: List[str]
    exports: List[str]
    complexity_cyclomatic: int
    complexity_cognitive: int
    maintainability_index: float

@dataclass
class QualityMetrics:
    """Métriques de qualité d'un fichier"""
    readability_score: float
    maintainability_score: float
    complexity_score: float
    test_coverage: float
    code_smells: List[Dict[str, Any]]
    security_issues: List[Dict[str, Any]]
    performance_issues: List[Dict[str, Any]]
    style_violations: List[Dict[str, Any]]

@dataclass
class FileVersion:
    """Version d'un fichier"""
    version_id: str
    timestamp: datetime
    hash_content: str
    size: int
    changes_summary: str
    author: Optional[str]
    commit_id: Optional[str]

class FileContextManager:
    """Gestionnaire de contexte des fichiers"""
    
    def __init__(self, storage_path: str = "data/file_context"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.file_contexts: Dict[str, Dict[str, Any]] = {}
        self.file_metadata: Dict[str, FileMetadata] = {}
        self.code_analysis: Dict[str, CodeAnalysis] = {}
        self.quality_metrics: Dict[str, QualityMetrics] = {}
        self.file_versions: Dict[str, List[FileVersion]] = {}
        
    def analyze_file(self, file_path: str, project_id: Optional[str] = None) -> Dict[str, Any]:
        """Analyse complète d'un fichier"""
        try:
            if not os.path.exists(file_path):
                logger.error(f"Fichier non ""trouvé: {file_path}")
                return {}
            
            # Métadonnées de base
            metadata = self._extract_metadata(file_path)
            self.file_metadata[file_path] = metadata
            
            # Analyse du code et des métriques de qualité
            code_analysis = self._analyze_code(file_path)
            quality_metrics = None # Initialiser à None
            
            if code_analysis:
                self.code_analysis[file_path] = code_analysis
                
                # Calculez les métriques de qualité uniquement si l'analyse a réussi
                quality_metrics = self._calculate_quality_metrics(file_path, code_analysis)
                if quality_metrics:
                    self.quality_metrics[file_path] = quality_metrics
            
            # Contexte complet
            context = {
                'metadata': asdict(metadata),
                'code_analysis': asdict(code_analysis) if code_analysis else None,
                'quality_metrics': asdict(quality_metrics) if quality_metrics else None,
                'dependencies': self._extract_dependencies(file_path),
                'dependents': [],  # À remplir par le dependency tracker
                'last_analyzed': datetime.now().isoformat()
            }
            
            self.file_contexts[file_path] = context
            
            # Sauvegarder si projet spécifié
            if project_id:
                self._save_file_context(file_path, project_id)
            
            logger.info(f"Fichier analysé: {file_path}")
            return context
            
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse du fichier {file_path}: {e}")
            return {}
    
    def get_file_context(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Récupère le contexte d'un fichier"""
        return self.file_contexts.get(file_path)
    
    def get_project_files_summary(self, project_id: str) -> Dict[str, Any]:
        """Récupère un résumé des fichiers du projet"""
        try:
            project_files = self._load_project_files(project_id)
            
            if not project_files:
                return {
                    'total_files': 0,
                    'languages': [],
                    'total_lines': 0,
                    'average_complexity': 0.0,
                    'files_by_type': {}
                }
            
            # Statistiques globales
            total_files = len(project_files)
            languages = set()
            total_lines = 0
            complexities = []
            files_by_type = defaultdict(int)
            
            for file_path, context in project_files.items():
                # Langue
                if context.get('code_analysis'):
                    languages.add(context['code_analysis']['language'])
                    total_lines += context['code_analysis']['lines_total']
                    complexities.append(context['code_analysis']['complexity_cyclomatic'])
                
                # Type de fichier
                if context.get('metadata'):
                    ext = context['metadata']['extension']
                    files_by_type[ext] += 1
            
            return {
                'total_files': total_files,
                'languages': list(languages),
                'total_lines': total_lines,
                'average_complexity': sum(complexities) / len(complexities) if complexities else 0.0,
                'files_by_type': dict(files_by_type),
                'last_updated': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erreur lors du résumé des fichiers: {e}")
            return {}
    
    def search_in_files(self, project_id: str, query: str, file_types: List[str] = []) -> List[Dict[str, Any]]:
        """Recherche dans les fichiers du projet"""
        results = []
        
        try:
            project_files = self._load_project_files(project_id)
            query_lower = query.lower()
            
            for file_path, context in project_files.items():
                # Filtrer par type de fichier si spécifié
                if file_types:
                    ext = context.get('metadata', {}).get('extension', '')
                    if ext not in file_types:
                        continue
                
                # Recherche dans le nom du fichier
                file_name = os.path.basename(file_path).lower()
                if query_lower in file_name:
                    results.append({
                        'file_path': file_path,
                        'match_type': 'filename',
                        'match_text': file_name,
                        'context': context
                    })
                
                # Recherche dans le contenu (si disponible)
                if os.path.exists(file_path):
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            lines = content.split('\n')
                            
                            for i, line in enumerate(lines):
                                if query_lower in line.lower():
                                    results.append({
                                        'file_path': file_path,
                                        'match_type': 'content',
                                        'match_text': line.strip(),
                                        'line_number': i + 1,
                                        'context': context
                                    })
                    except:
                        pass  # Ignorer les erreurs de lecture
            
            return results
            
        except Exception as e:
            logger.error(f"Erreur lors de la recherche: {e}")
            return []
    
    def track_file_changes(self, file_path: str, author: str = "", commit_id: str = "") -> bool:
        """Suit les modifications d'un fichier"""
        try:
            if not os.path.exists(file_path):
                return False
            
            # Calculer le hash du contenu actuel
            with open(file_path, 'rb') as f:
                content = f.read()
                content_hash = hashlib.sha256(content).hexdigest()
            
            # Vérifier si le fichier a changé
            if file_path in self.file_versions:
                last_version = self.file_versions[file_path][-1]
                if last_version.hash_content == content_hash:
                    return True  # Pas de changement
            
            # Créer une nouvelle version
            version = FileVersion(
                version_id=f"{file_path}_{datetime.now().timestamp()}",
                timestamp=datetime.now(),
                hash_content=content_hash,
                size=len(content),
                changes_summary=self._calculate_changes_summary(file_path, content_hash),
                author=author,
                commit_id=commit_id
            )
            
            if file_path not in self.file_versions:
                self.file_versions[file_path] = []
            
            self.file_versions[file_path].append(version)
            
            # Garder seulement les 10 dernières versions
            if len(self.file_versions[file_path]) > 10:
                self.file_versions[file_path] = self.file_versions[file_path][-10:]
            
            logger.info(f"Version trackée pour {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors du tracking: {e}")
            return False
    
    def get_file_history(self, file_path: str) -> List[FileVersion]:
        """Récupère l'historique d'un fichier"""
        return self.file_versions.get(file_path, [])
    
    def _extract_metadata(self, file_path: str) -> FileMetadata:
        """Extrait les métadonnées d'un fichier"""
        stat = os.stat(file_path)
        path_obj = Path(file_path)
        
        # Calculer les hashs
        with open(file_path, 'rb') as f:
            content = f.read()
            md5_hash = hashlib.md5(content).hexdigest()
            sha256_hash = hashlib.sha256(content).hexdigest()
        
        # Détecter l'encodage
        encoding = 'utf-8'  # Par défaut
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                f.read()
        except UnicodeDecodeError:
            encoding = 'latin-1'
        
        return FileMetadata(
            path=file_path,
            name=path_obj.name,
            extension=path_obj.suffix,
            size=stat.st_size,
            created_at=datetime.fromtimestamp(stat.st_ctime),
            modified_at=datetime.fromtimestamp(stat.st_mtime),
            accessed_at=datetime.fromtimestamp(stat.st_atime),
            file_type=self._detect_file_type(path_obj.suffix),
            encoding=encoding,
            hash_md5=md5_hash,
            hash_sha256=sha256_hash
        )
    
    def _analyze_code(self, file_path: str) -> Optional[CodeAnalysis]:
        """Analyse le code d'un fichier"""
        try:
            extension = Path(file_path).suffix.lower()
            
            if extension == '.py':
                return self._analyze_python_code(file_path)
            elif extension in ['.js', '.ts', '.jsx', '.tsx']:
                return self._analyze_javascript_code(file_path)
            elif extension in ['.java']:
                return self._analyze_java_code(file_path)
            else:
                return self._analyze_generic_code(file_path)
                
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse de code: {e}")
            return None
    
    def _analyze_python_code(self, file_path: str) -> CodeAnalysis:
        """Analyse spécifique pour Python"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        lines = content.split('\n')
        lines_total = len(lines)
        lines_blank = sum(1 for line in lines if not line.strip())
        lines_comment = sum(1 for line in lines if line.strip().startswith('#'))
        lines_code = lines_total - lines_blank - lines_comment
        
        # Analyse AST pour Python
        functions = []
        classes = []
        imports = []
        
        try:
            tree = ast.parse(content)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append({
                        'name': node.name,
                        'line': node.lineno,
                        'args': len(node.args.args),
                        'decorators': len(node.decorator_list)
                    })
                elif isinstance(node, ast.ClassDef):
                    classes.append({
                        'name': node.name,
                        'line': node.lineno,
                        'methods': len([n for n in node.body if isinstance(n, ast.FunctionDef)]),
                        'decorators': len(node.decorator_list)
                    })
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module)
        except:
            pass  # Ignorer les erreurs de parsing
        
        return CodeAnalysis(
            language='python',
            lines_total=lines_total,
            lines_code=lines_code,
            lines_comment=lines_comment,
            lines_blank=lines_blank,
            functions=functions,
            classes=classes,
            imports=imports,
            exports=[],  # Python n'a pas d'exports explicites
            complexity_cyclomatic=self._calculate_cyclomatic_complexity(content, 'python'),
            complexity_cognitive=self._calculate_cognitive_complexity(content, 'python'),
            maintainability_index=self._calculate_maintainability_index(lines_code, functions, classes)
        )
    
    def _analyze_javascript_code(self, file_path: str) -> CodeAnalysis:
        """Analyse spécifique pour JavaScript/TypeScript"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        lines = content.split('\n')
        lines_total = len(lines)
        lines_blank = sum(1 for line in lines if not line.strip())
        lines_comment = sum(1 for line in lines if line.strip().startswith('//') or line.strip().startswith('/*'))
        lines_code = lines_total - lines_blank - lines_comment
        
        # Analyse basique avec regex
        functions = []
        classes = []
        imports = []
        exports = []
        
        # Fonctions
        func_pattern = r'(?:function\s+(\w+)|(\w+)\s*[:=]\s*(?:function|$$[^)]*$$\s*=>))'
        for match in re.finditer(func_pattern, content):
            func_name = match.group(1) or match.group(2)
            if func_name:
                functions.append({'name': func_name, 'line': content[:match.start()].count('\n') + 1})
        
        # Classes
        class_pattern = r'class\s+(\w+)'
        for match in re.finditer(class_pattern, content):
            classes.append({'name': match.group(1), 'line': content[:match.start()].count('\n') + 1})
        
        # Imports
        import_pattern = r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]'
        for match in re.finditer(import_pattern, content):
            imports.append(match.group(1))
        
        # Exports
        export_pattern = r'export\s+(?:default\s+)?(?:function\s+(\w+)|class\s+(\w+)|const\s+(\w+))'
        for match in re.finditer(export_pattern, content):
            export_name = match.group(1) or match.group(2) or match.group(3)
            if export_name:
                exports.append(export_name)
        
        return CodeAnalysis(
            language='javascript',
            lines_total=lines_total,
            lines_code=lines_code,
            lines_comment=lines_comment,
            lines_blank=lines_blank,
            functions=functions,
            classes=classes,
            imports=imports,
            exports=exports,
            complexity_cyclomatic=self._calculate_cyclomatic_complexity(content, 'javascript'),
            complexity_cognitive=self._calculate_cognitive_complexity(content, 'javascript'),
            maintainability_index=self._calculate_maintainability_index(lines_code, functions, classes)
        )
    
    def _analyze_java_code(self, file_path: str) -> CodeAnalysis:
        """Analyse spécifique pour Java"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        lines = content.split('\n')
        lines_total = len(lines)
        lines_blank = sum(1 for line in lines if not line.strip())
        lines_comment = sum(1 for line in lines if line.strip().startswith('//') or line.strip().startswith('/*'))
        lines_code = lines_total - lines_blank - lines_comment
        
        # Analyse basique avec regex
        functions = []
        classes = []
        imports = []
        
        # Méthodes
        method_pattern = r'(?:public|private|protected)?\s*(?:static)?\s*\w+\s+(\w+)\s*$$[^)]*$$\s*{'
        for match in re.finditer(method_pattern, content):
            functions.append({'name': match.group(1), 'line': content[:match.start()].count('\n') + 1})
        
        # Classes
        class_pattern = r'(?:public\s+)?class\s+(\w+)'
        for match in re.finditer(class_pattern, content):
            classes.append({'name': match.group(1), 'line': content[:match.start()].count('\n') + 1})
        
        # Imports
        import_pattern = r'import\s+([^;]+);'
        for match in re.finditer(import_pattern, content):
            imports.append(match.group(1))
        
        return CodeAnalysis(
            language='java',
            lines_total=lines_total,
            lines_code=lines_code,
            lines_comment=lines_comment,
            lines_blank=lines_blank,
            functions=functions,
            classes=classes,
            imports=imports,
            exports=[],  # Java n'a pas d'exports comme JS
            complexity_cyclomatic=self._calculate_cyclomatic_complexity(content, 'java'),
            complexity_cognitive=self._calculate_cognitive_complexity(content, 'java'),
            maintainability_index=self._calculate_maintainability_index(lines_code, functions, classes)
        )
    
    def _analyze_generic_code(self, file_path: str) -> CodeAnalysis:
        """Analyse générique pour les autres types de fichiers"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        lines = content.split('\n')
        lines_total = len(lines)
        lines_blank = sum(1 for line in lines if not line.strip())
        lines_comment = 0  # Difficile à détecter génériquement
        lines_code = lines_total - lines_blank
        
        return CodeAnalysis(
            language='unknown',
            lines_total=lines_total,
            lines_code=lines_code,
            lines_comment=lines_comment,
            lines_blank=lines_blank,
            functions=[],
            classes=[],
            imports=[],
            exports=[],
            complexity_cyclomatic=0,
            complexity_cognitive=0,
            maintainability_index=0.0
        )
    
    def _calculate_quality_metrics(self, file_path: str, code_analysis: CodeAnalysis) -> Optional[QualityMetrics]:
        """Calcule les métriques de qualité"""
        if not code_analysis:
            return None
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Scores basiques
            readability_score = self._calculate_readability_score(content, code_analysis)
            maintainability_score = code_analysis.maintainability_index / 100.0
            complexity_score = min(code_analysis.complexity_cyclomatic / 10.0, 1.0)
            
            # Détection des problèmes
            code_smells = self._detect_code_smells(content, code_analysis)
            security_issues = self._detect_security_issues(content, code_analysis.language)
            performance_issues = self._detect_performance_issues(content, code_analysis.language)
            style_violations = self._detect_style_violations(content, code_analysis.language)
            
            return QualityMetrics(
                readability_score=readability_score,
                maintainability_score=maintainability_score,
                complexity_score=complexity_score,
                test_coverage=0.0,  # À calculer séparément
                code_smells=code_smells,
                security_issues=security_issues,
                performance_issues=performance_issues,
                style_violations=style_violations
            )
            
        except Exception as e:
            logger.error(f"Erreur lors du calcul des métriques: {e}")
            return None
    
    def _calculate_cyclomatic_complexity(self, content: str, language: str) -> int:
        """Calcule la complexité cyclomatique"""
        # Compter les points de décision
        decision_keywords = {
            'python': ['if', 'elif', 'while', 'for', 'except', 'and', 'or'],
            'javascript': ['if', 'else if', 'while', 'for', 'catch', '&&', '||', '?'],
            'java': ['if', 'else if', 'while', 'for', 'catch', '&&', '||', '?']
        }
        
        keywords = decision_keywords.get(language, decision_keywords['python'])
        complexity = 1  # Base complexity
        
        for keyword in keywords:
            complexity += content.count(keyword)
        
        return complexity
    
    def _calculate_cognitive_complexity(self, content: str, language: str) -> int:
        """Calcule la complexité cognitive"""
        # Simplification: utiliser la complexité cyclomatique comme base
        return self._calculate_cyclomatic_complexity(content, language)
    
    def _calculate_maintainability_index(self, lines_code: int, functions: List, classes: List) -> float:
        """Calcule l'index de maintenabilité"""
        if lines_code == 0:
            return 100.0
        
        # Formule simplifiée
        volume = lines_code * 4.7  # Approximation
        complexity = len(functions) + len(classes) + 1
        
        mi = max(0, (171 - 5.2 * (volume ** 0.23) - 0.23 * complexity - 16.2 * (lines_code ** 0.5)) * 100 / 171)
        return min(100.0, mi)
    
    def _calculate_readability_score(self, content: str, code_analysis: CodeAnalysis) -> float:
        """Calcule le score de lisibilité"""
        if code_analysis.lines_code == 0:
            return 1.0
        
        # Facteurs de lisibilité
        comment_ratio = code_analysis.lines_comment / code_analysis.lines_total
        avg_line_length = len(content) / code_analysis.lines_total
        function_density = len(code_analysis.functions) / max(code_analysis.lines_code, 1)
        
        # Score composite (0-1)
        score = (
            comment_ratio * 0.3 +  # 30% pour les commentaires
            (1 - min(avg_line_length / 100, 1)) * 0.3 +  # 30% pour la longueur des lignes
            min(function_density * 10, 1) * 0.4  # 40% pour la modularité
        )
        
        return max(0.0, min(1.0, score))
    
    def _detect_code_smells(self, content: str, code_analysis: CodeAnalysis) -> List[Dict[str, Any]]:
        """Détecte les code smells"""
        smells = []
        
        # Fonctions trop longues
        for func in code_analysis.functions:
            if func.get('lines', 0) > 50:
                smells.append({
                    'type': 'long_function',
                    'severity': 'medium',
                    'message': f"Fonction '{func['name']}' trop longue ({func.get('lines', 0)} lignes)",
                    'line': func.get('line', 0)
                })
        
        # Classes trop grandes
        for cls in code_analysis.classes:
            if cls.get('methods', 0) > 20:
                smells.append({
                    'type': 'large_class',
                    'severity': 'medium',
                    'message': f"Classe '{cls['name']}' trop grande ({cls.get('methods', 0)} méthodes)",
                    'line': cls.get('line', 0)
                })
        
        # TODO et FIXME
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if 'TODO' in line.upper():
                smells.append({
                    'type': 'todo',
                    'severity': 'low',
                    'message': 'TODO trouvé',
                    'line': i + 1
                })
            elif 'FIXME' in line.upper():
                smells.append({
                    'type': 'fixme',
                    'severity': 'medium',
                    'message': 'FIXME trouvé',
                    'line': i + 1
                })
        
        return smells
    
    def _detect_security_issues(self, content: str, language: str) -> List[Dict[str, Any]]:
        """Détecte les problèmes de sécurité"""
        issues = []
        
        security_patterns = {
            'python': [
                (r'eval\s*\(', 'eval usage', 'high'),
                (r'exec\s*\(', 'exec usage', 'high'),
                (r'pickle\.loads?\s*\(', 'pickle usage', 'medium'),
                (r'subprocess\.call\s*\(.*shell=True', 'shell injection risk', 'high')
            ],
            'javascript': [
                (r'eval\s*\(', 'eval usage', 'high'),
                (r'innerHTML\s*=', 'innerHTML usage', 'medium'),
                (r'document\.write\s*\(', 'document.write usage', 'medium')
            ]
        }
        
        patterns = security_patterns.get(language, [])
        lines = content.split('\n')
        
        for pattern, message, severity in patterns:
            for i, line in enumerate(lines):
                if re.search(pattern, line):
                    issues.append({
                        'type': 'security',
                        'severity': severity,
                        'message': f'Problème de sécurité: {message}',
                        'line': i + 1
                    })
        
        return issues
    
    def _detect_performance_issues(self, content: str, language: str) -> List[Dict[str, Any]]:
        """Détecte les problèmes de performance"""
        issues = []
        
        performance_patterns = {
            'python': [
                (r'for\s+\w+\s+in\s+range\s*\(\s*len\s*\(', 'inefficient loop', 'low'),
                (r'\.append\s*$$.*$$\s*$', 'list append in loop', 'low')
            ],
            'javascript': [
                (r'document\.getElementById', 'DOM query in loop', 'medium'),
                (r'console\.log', 'console.log in production', 'low')
            ]
        }
        
        patterns = performance_patterns.get(language, [])
        lines = content.split('\n')
        
        for pattern, message, severity in patterns:
            for i, line in enumerate(lines):
                if re.search(pattern, line):
                    issues.append({
                        'type': 'performance',
                        'severity': severity,
                        'message': f'Problème de performance: {message}',
                        'line': i + 1
                    })
        
        return issues
    
    def _detect_style_violations(self, content: str, language: str) -> List[Dict[str, Any]]:
        """Détecte les violations de style"""
        violations = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            # Lignes trop longues
            if len(line) > 120:
                violations.append({
                    'type': 'style',
                    'severity': 'low',
                    'message': f'Ligne trop longue ({len(line)} caractères)',
                    'line': i + 1
                })
            
            # Espaces en fin de ligne
            if line.endswith(' ') or line.endswith('\t'):
                violations.append({
                    'type': 'style',
                    'severity': 'low',
                    'message': 'Espaces en fin de ligne',
                    'line': i + 1
                })
        
        return violations
    
    def _extract_dependencies(self, file_path: str) -> List[str]:
        """Extrait les dépendances d'un fichier"""
        dependencies = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            extension = Path(file_path).suffix.lower()
            
            if extension == '.py':
                # Imports Python
                import_patterns = [
                    r'from\s+([^\s]+)\s+import',
                    r'import\s+([^\s,]+)'
                ]
                for pattern in import_patterns:
                    matches = re.findall(pattern, content)
                    dependencies.extend(matches)
            
            elif extension in ['.js', '.ts', '.jsx', '.tsx']:
                # Imports JavaScript/TypeScript
                import_pattern = r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]'
                matches = re.findall(import_pattern, content)
                dependencies.extend(matches)
            
            elif extension == '.java':
                # Imports Java
                import_pattern = r'import\s+([^;]+);'
                matches = re.findall(import_pattern, content)
                dependencies.extend(matches)
        
        except Exception as e:
            logger.error(f"Erreur lors de l'extraction des dépendances: {e}")
        
        return list(set(dependencies))  # Supprimer les doublons
    
    def _detect_file_type(self, extension: str) -> str:
        """Détecte le type de fichier"""
        type_mapping = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.jsx': 'react',
            '.tsx': 'react_typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.h': 'header',
            '.css': 'stylesheet',
            '.html': 'markup',
            '.xml': 'markup',
            '.json': 'data',
            '.yaml': 'config',
            '.yml': 'config',
            '.md': 'documentation',
            '.txt': 'text',
            '.sql': 'database'
        }
        
        return type_mapping.get(extension.lower(), 'unknown')
    
    def _calculate_changes_summary(self, file_path: str, new_hash: str) -> str:
        """Calcule un résumé des changements"""
        if file_path not in self.file_versions or not self.file_versions[file_path]:
            return "Première version"
        
        last_version = self.file_versions[file_path][-1]
        if last_version.hash_content == new_hash:
            return "Aucun changement"
        
        # Ici on pourrait implémenter une analyse diff plus sophistiquée
        return "Fichier modifié"
    
    def _save_file_context(self, file_path: str, project_id: str):
        """Sauvegarde le contexte d'un fichier"""
        try:
            project_dir = self.storage_path / project_id
            project_dir.mkdir(exist_ok=True)
            
            # Créer un nom de fichier sûr
            safe_name = file_path.replace('/', '_').replace('\\', '_').replace(':', '_')
            context_file = project_dir / f"{safe_name}.json"
            
            context = self.file_contexts.get(file_path, {})
            with open(context_file, 'w', encoding='utf-8') as f:
                json.dump(context, f, indent=2, ensure_ascii=False, default=str)
                
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde du contexte fichier: {e}")
    
    def _load_project_files(self, project_id: str) -> Dict[str, Dict[str, Any]]:
        """Charge les contextes des fichiers d'un projet"""
        project_files = {}
        
        try:
            project_dir = self.storage_path / project_id
            if not project_dir.exists():
                return project_files
            
            for context_file in project_dir.glob("*.json"):
                try:
                    with open(context_file, 'r', encoding='utf-8') as f:
                        context = json.load(f)
                        # Reconstituer le chemin original
                        file_path = context.get('metadata', {}).get('path', '')
                        if file_path:
                            project_files[file_path] = context
                except Exception as e:
                    logger.error(f"Erreur lors du chargement de {context_file}: {e}")
        
        except Exception as e:
            logger.error(f"Erreur lors du chargement des fichiers du projet: {e}")
        
        return project_files
