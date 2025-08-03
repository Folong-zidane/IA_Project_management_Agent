"""
Moteur de différences intelligentes pour analyser les changements
"""
import hashlib
import difflib
import ast
import re
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class ChangeType(Enum):
    ADDED = "added"
    REMOVED = "removed"
    MODIFIED = "modified"
    MOVED = "moved"
    RENAMED = "renamed"


@dataclass
class CodeChange:
    """Représente un changement de code"""
    change_type: ChangeType
    file_path: str
    line_number: int
    old_content: str
    new_content: str
    impact_score: float
    affected_functions: List[str]
    affected_classes: List[str]
    dependencies_impact: List[str]


@dataclass
class DiffResult:
    """Résultat d'analyse de différences"""
    file_path: str
    changes: List[CodeChange]
    overall_impact: float
    breaking_changes: bool
    summary: str
    recommendations: List[str]


class DiffEngine:
    """Moteur d'analyse de différences intelligent"""
    
    def __init__(self):
        self.language_parsers = {
            '.py': self._parse_python,
            '.js': self._parse_javascript,
            '.ts': self._parse_typescript,
            '.java': self._parse_java,
            '.cpp': self._parse_cpp,
            '.c': self._parse_cpp
        }
        
    def compute_diff(self, old_content: str, new_content: str, 
                    file_path: str = "") -> DiffResult:
        """Calcule un diff intelligent entre deux contenus"""
        
        # Calculer le diff ligne par ligne
        diff_lines = list(difflib.unified_diff(
            old_content.splitlines(keepends=True),
            new_content.splitlines(keepends=True),
            fromfile=f"old/{file_path}",
            tofile=f"new/{file_path}",
            lineterm='',
            n=3
        ))
        
        # Analyser les changements
        changes = self._analyze_changes(old_content, new_content, file_path, diff_lines)
        
        # Calculer l'impact global
        overall_impact = self._calculate_overall_impact(changes)
        
        # Détecter les changements cassants
        breaking_changes = self._detect_breaking_changes(changes)
        
        # Générer un résumé
        summary = self._generate_summary(changes, overall_impact)
        
        # Générer des recommandations
        recommendations = self._generate_recommendations(changes, breaking_changes)
        
        return DiffResult(
            file_path=file_path,
            changes=changes,
            overall_impact=overall_impact,
            breaking_changes=breaking_changes,
            summary=summary,
            recommendations=recommendations
        )
    
    def calculate_hash(self, content: str) -> str:
        """Calcule le hash d'un contenu"""
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def analyze_impact_on_dependencies(self, file_path: str, changes: List[CodeChange],
                                     dependency_graph: Dict[str, List[str]]) -> Dict[str, float]:
        """Analyse l'impact des changements sur les dépendances"""
        
        impact_scores = {}
        
        # Récupérer les fichiers dépendants
        dependents = dependency_graph.get(file_path, [])
        
        for dependent in dependents:
            impact_score = 0.0
            
            for change in changes:
                # Impact basé sur le type de changement
                if change.change_type == ChangeType.REMOVED:
                    impact_score += 0.8  # Suppression = fort impact
                elif change.change_type == ChangeType.MODIFIED:
                    impact_score += 0.4  # Modification = impact moyen
                elif change.change_type == ChangeType.ADDED:
                    impact_score += 0.1  # Ajout = faible impact
                
                # Impact basé sur les fonctions/classes affectées
                if change.affected_functions or change.affected_classes:
                    impact_score += 0.3
            
            impact_scores[dependent] = min(impact_score, 1.0)
        
        return impact_scores
    
    def get_change_statistics(self, changes: List[CodeChange]) -> Dict[str, Any]:
        """Récupère les statistiques des changements"""
        
        stats = {
            "total_changes": len(changes),
            "by_type": {},
            "lines_added": 0,
            "lines_removed": 0,
            "functions_affected": set(),
            "classes_affected": set(),
            "avg_impact": 0.0
        }
        
        for change in changes:
            # Compter par type
            change_type = change.change_type.value
            stats["by_type"][change_type] = stats["by_type"].get(change_type, 0) + 1
            
            # Compter les lignes
            if change.change_type == ChangeType.ADDED:
                stats["lines_added"] += len(change.new_content.splitlines())
            elif change.change_type == ChangeType.REMOVED:
                stats["lines_removed"] += len(change.old_content.splitlines())
            
            # Collecter les fonctions et classes
            stats["functions_affected"].update(change.affected_functions)
            stats["classes_affected"].update(change.affected_classes)
        
        # Calculer l'impact moyen
        if changes:
            stats["avg_impact"] = sum(c.impact_score for c in changes) / len(changes)
        
        # Convertir les sets en listes pour la sérialisation
        stats["functions_affected"] = list(stats["functions_affected"])
        stats["classes_affected"] = list(stats["classes_affected"])
        
        return stats
    
    def _analyze_changes(self, old_content: str, new_content: str, 
                        file_path: str, diff_lines: List[str]) -> List[CodeChange]:
        """Analyse les changements détaillés"""
        
        changes = []
        current_line = 0
        
        # Analyser le diff ligne par ligne
        for line in diff_lines:
            if line.startswith('@@'):
                # Ligne de contexte - extraire le numéro de ligne
                match = re.search(r'-(\d+)', line)
                if match:
                    current_line = int(match.group(1))
            elif line.startswith('+') and not line.startswith('+++'):
                # Ligne ajoutée
                change = self._create_change(
                    ChangeType.ADDED, file_path, current_line,
                    "", line[1:], old_content, new_content
                )
                changes.append(change)
            elif line.startswith('-') and not line.startswith('---'):
                # Ligne supprimée
                change = self._create_change(
                    ChangeType.REMOVED, file_path, current_line,
                    line[1:], "", old_content, new_content
                )
                changes.append(change)
                current_line += 1
            elif not line.startswith(('+++', '---')):
                current_line += 1
        
        return changes
    
    def _create_change(self, change_type: ChangeType, file_path: str, line_number: int,
                      old_content: str, new_content: str, 
                      full_old_content: str, full_new_content: str) -> CodeChange:
        """Crée un objet CodeChange avec analyse contextuelle"""
        
        # Analyser les fonctions et classes affectées
        affected_functions, affected_classes = self._analyze_affected_symbols(
            file_path, line_number, full_old_content, full_new_content
        )
        
        # Calculer le score d'impact
        impact_score = self._calculate_change_impact(
            change_type, old_content, new_content, affected_functions, affected_classes
        )
        
        return CodeChange(
            change_type=change_type,
            file_path=file_path,
            line_number=line_number,
            old_content=old_content,
            new_content=new_content,
            impact_score=impact_score,
            affected_functions=affected_functions,
            affected_classes=affected_classes,
            dependencies_impact=[]  # À remplir par l'analyse des dépendances
        )
    
    def _analyze_affected_symbols(self, file_path: str, line_number: int,
                                 old_content: str, new_content: str) -> Tuple[List[str], List[str]]:
        """Analyse les symboles (fonctions/classes) affectés"""
        
        file_ext = self._get_file_extension(file_path)
        parser = self.language_parsers.get(file_ext, self._parse_generic)
        
        try:
            old_symbols = parser(old_content)
            new_symbols = parser(new_content)
            
            # Trouver les symboles affectés autour de la ligne modifiée
            affected_functions = []
            affected_classes = []
            
            for symbol_type, symbols in [("functions", old_symbols.get("functions", [])),
                                       ("classes", old_symbols.get("classes", []))]:
                for symbol in symbols:
                    if (symbol.get("start_line", 0) <= line_number <= 
                        symbol.get("end_line", float('inf'))):
                        if symbol_type == "functions":
                            affected_functions.append(symbol["name"])
                        else:
                            affected_classes.append(symbol["name"])
            
            return affected_functions, affected_classes
            
        except Exception:
            return [], []
    
    def _parse_python(self, content: str) -> Dict[str, List[Dict[str, Any]]]:
        """Parse le code Python pour extraire les symboles"""
        
        try:
            tree = ast.parse(content)
            functions = []
            classes = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append({
                        "name": node.name,
                        "start_line": node.lineno,
                        "end_line": getattr(node, 'end_lineno', node.lineno),
                        "args": [arg.arg for arg in node.args.args],
                        "decorators": [d.id if isinstance(d, ast.Name) else str(d) for d in node.decorator_list]
                    })
                elif isinstance(node, ast.ClassDef):
                    classes.append({
                        "name": node.name,
                        "start_line": node.lineno,
                        "end_line": getattr(node, 'end_lineno', node.lineno),
                        "bases": [base.id if isinstance(base, ast.Name) else str(base) for base in node.bases],
                        "methods": [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                    })
            
            return {"functions": functions, "classes": classes}
            
        except Exception:
            return {"functions": [], "classes": []}
    
    def _parse_javascript(self, content: str) -> Dict[str, List[Dict[str, Any]]]:
        """Parse le code JavaScript (implémentation basique)"""
        
        functions = []
        classes = []
        
        # Regex pour les fonctions
        func_pattern = r'function\s+(\w+)\s*$$[^)]*$$'
        for match in re.finditer(func_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            functions.append({
                "name": match.group(1),
                "start_line": line_num,
                "end_line": line_num,
                "type": "function"
            })
        
        # Regex pour les classes
        class_pattern = r'class\s+(\w+)'
        for match in re.finditer(class_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            classes.append({
                "name": match.group(1),
                "start_line": line_num,
                "end_line": line_num,
                "type": "class"
            })
        
        return {"functions": functions, "classes": classes}
    
    def _parse_typescript(self, content: str) -> Dict[str, List[Dict[str, Any]]]:
        """Parse le code TypeScript"""
        # Utiliser le même parser que JavaScript pour l'instant
        return self._parse_javascript(content)
    
    def _parse_java(self, content: str) -> Dict[str, List[Dict[str, Any]]]:
        """Parse le code Java (implémentation basique)"""
        
        functions = []
        classes = []
        
        # Regex pour les méthodes
        method_pattern = r'(public|private|protected)?\s*(static)?\s*\w+\s+(\w+)\s*$$[^)]*$$'
        for match in re.finditer(method_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            functions.append({
                "name": match.group(3),
                "start_line": line_num,
                "end_line": line_num,
                "visibility": match.group(1) or "package",
                "static": bool(match.group(2))
            })
        
        # Regex pour les classes
        class_pattern = r'(public|private)?\s*class\s+(\w+)'
        for match in re.finditer(class_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            classes.append({
                "name": match.group(2),
                "start_line": line_num,
                "end_line": line_num,
                "visibility": match.group(1) or "package"
            })
        
        return {"functions": functions, "classes": classes}
    
    def _parse_cpp(self, content: str) -> Dict[str, List[Dict[str, Any]]]:
        """Parse le code C++ (implémentation basique)"""
        
        functions = []
        classes = []
        
        # Regex pour les fonctions
        func_pattern = r'(\w+)\s+(\w+)\s*$$[^)]*$$\s*{'
        for match in re.finditer(func_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            functions.append({
                "name": match.group(2),
                "start_line": line_num,
                "end_line": line_num,
                "return_type": match.group(1)
            })
        
        # Regex pour les classes
        class_pattern = r'class\s+(\w+)'
        for match in re.finditer(class_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            classes.append({
                "name": match.group(1),
                "start_line": line_num,
                "end_line": line_num
            })
        
        return {"functions": functions, "classes": classes}
    
    def _parse_generic(self, content: str) -> Dict[str, List[Dict[str, Any]]]:
        """Parser générique pour les langages non supportés"""
        return {"functions": [], "classes": []}
    
    def _calculate_change_impact(self, change_type: ChangeType, old_content: str,
                               new_content: str, affected_functions: List[str],
                               affected_classes: List[str]) -> float:
        """Calcule le score d'impact d'un changement"""
        
        base_impact = {
            ChangeType.ADDED: 0.2,
            ChangeType.REMOVED: 0.8,
            ChangeType.MODIFIED: 0.5,
            ChangeType.MOVED: 0.3,
            ChangeType.RENAMED: 0.4
        }
        
        impact = base_impact.get(change_type, 0.5)
        
        # Bonus pour les fonctions/classes affectées
        impact += len(affected_functions) * 0.1
        impact += len(affected_classes) * 0.15
        
        # Bonus pour la taille du changement
        content_size = max(len(old_content), len(new_content))
        if content_size > 100:
            impact += 0.1
        if content_size > 500:
            impact += 0.1
        
        return min(impact, 1.0)
    
    def _calculate_overall_impact(self, changes: List[CodeChange]) -> float:
        """Calcule l'impact global des changements"""
        
        if not changes:
            return 0.0
        
        # Impact moyen pondéré
        total_impact = sum(change.impact_score for change in changes)
        avg_impact = total_impact / len(changes)
        
        # Bonus pour le nombre de changements
        volume_bonus = min(len(changes) * 0.05, 0.3)
        
        return min(avg_impact + volume_bonus, 1.0)
    
    def _detect_breaking_changes(self, changes: List[CodeChange]) -> bool:
        """Détecte les changements cassants"""
        
        for change in changes:
            # Suppression de fonction/classe = changement cassant
            if (change.change_type == ChangeType.REMOVED and 
                (change.affected_functions or change.affected_classes)):
                return True
            
            # Modification de signature = potentiellement cassant
            if (change.change_type == ChangeType.MODIFIED and
                change.impact_score > 0.7):
                return True
        
        return False
    
    def _generate_summary(self, changes: List[CodeChange], overall_impact: float) -> str:
        """Génère un résumé des changements"""
        
        if not changes:
            return "Aucun changement détecté"
        
        stats = self.get_change_statistics(changes)
        
        summary_parts = []
        summary_parts.append(f"{stats['total_changes']} changement(s) détecté(s)")
        
        if stats['lines_added'] > 0:
            summary_parts.append(f"{stats['lines_added']} ligne(s) ajoutée(s)")
        if stats['lines_removed'] > 0:
            summary_parts.append(f"{stats['lines_removed']} ligne(s) supprimée(s)")
        
        if stats['functions_affected']:
            summary_parts.append(f"{len(stats['functions_affected'])} fonction(s) affectée(s)")
        if stats['classes_affected']:
            summary_parts.append(f"{len(stats['classes_affected'])} classe(s) affectée(s)")
        
        impact_level = "faible" if overall_impact < 0.3 else "moyen" if overall_impact < 0.7 else "élevé"
        summary_parts.append(f"Impact {impact_level} ({overall_impact:.2f})")
        
        return " - ".join(summary_parts)
    
    def _generate_recommendations(self, changes: List[CodeChange], breaking_changes: bool) -> List[str]:
        """Génère des recommandations basées sur les changements"""
        
        recommendations = []
        
        if breaking_changes:
            recommendations.append("⚠️ Changements cassants détectés - Mettre à jour la documentation")
            recommendations.append("🧪 Exécuter tous les tests pour vérifier la compatibilité")
        
        stats = self.get_change_statistics(changes)
        
        if stats['functions_affected']:
            recommendations.append("📝 Documenter les changements de fonctions")
        
        if stats['lines_added'] > stats['lines_removed'] * 2:
            recommendations.append("🔍 Vérifier si le code ajouté peut être optimisé")
        
        if stats['avg_impact'] > 0.6:
            recommendations.append("👥 Faire réviser les changements par un autre développeur")
        
        if len(changes) > 20:
            recommendations.append("📦 Considérer diviser les changements en plusieurs commits")
        
        return recommendations
    
    def _get_file_extension(self, file_path: str) -> str:
        """Récupère l'extension d'un fichier"""
        import os
        return os.path.splitext(file_path)[1].lower()
