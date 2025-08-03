"""
Suivi des dépendances entre fichiers et composants.

Ce module analyse les dépendances, construit des graphes de dépendances,
détecte les cycles et calcule l'impact des modifications.
"""

import os
import json
import logging
import re
from datetime import datetime
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
from collections import defaultdict, deque
import networkx as nx

logger = logging.getLogger(__name__)

@dataclass
class Dependency:
    """Représente une dépendance entre deux fichiers"""
    source_file: str
    target_file: str
    dependency_type: str  # import, include, reference, etc.
    line_number: int
    context: str
    strength: float  # 0.0 à 1.0, force de la dépendance

@dataclass
class DependencyNode:
    """Nœud dans le graphe de dépendances"""
    file_path: str
    node_type: str  # file, module, class, function
    dependencies_in: List[str]
    dependencies_out: List[str]
    impact_score: float
    criticality: str  # low, medium, high, critical

@dataclass
class CyclicDependency:
    """Dépendance cyclique détectée"""
    cycle_id: str
    files_in_cycle: List[str]
    cycle_length: int
    severity: str
    suggested_fixes: List[str]

class DependencyTracker:
    """Gestionnaire de suivi des dépendances"""
    
    def __init__(self, storage_path: str = "data/dependencies"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.dependencies: Dict[str, List[Dependency]] = {}
        self.dependency_graph = nx.DiGraph()
        self.nodes: Dict[str, DependencyNode] = {}
        self.cycles: List[CyclicDependency] = []
        
    def analyze_project_dependencies(self, project_path: str, project_id: str) -> Dict[str, Any]:
        """Analyse toutes les dépendances d'un projet"""
        try:
            logger.info(f"Analyse des dépendances du projet: {project_path}")
            
            # Réinitialiser
            self.dependencies.clear()
            self.dependency_graph.clear()
            self.nodes.clear()
            self.cycles.clear()
            
            # Analyser tous les fichiers
            supported_extensions = {'.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', '.c', '.h'}
            
            for root, dirs, files in os.walk(project_path):
                # Ignorer certains dossiers
                dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__', 'build', 'dist']]
                
                for file in files:
                    file_path = os.path.join(root, file)
                    if Path(file_path).suffix in supported_extensions:
                        self._analyze_file_dependencies(file_path, project_path)
            
            # Construire le graphe
            self._build_dependency_graph()
            
            # Calculer les métriques
            self._calculate_impact_scores()
            
            # Détecter les cycles
            self._detect_cycles()
            
            # Sauvegarder
            self._save_dependencies(project_id)
            
            # Retourner le résumé
            return self._generate_dependency_summary()
            
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse des dépendances: {e}")
            return {}
    
    def get_file_dependencies(self, file_path: str) -> Dict[str, Any]:
        """Récupère les dépendances d'un fichier spécifique"""
        dependencies_out = []
        dependencies_in = []
        
        # Dépendances sortantes
        if file_path in self.dependencies:
            dependencies_out = [asdict(dep) for dep in self.dependencies[file_path]]
        
        # Dépendances entrantes
        for source_file, deps in self.dependencies.items():
            for dep in deps:
                if dep.target_file == file_path:
                    dependencies_in.append({
                        'source_file': source_file,
                        'dependency_type': dep.dependency_type,
                        'line_number': dep.line_number,
                        'strength': dep.strength
                    })
        
        return {
            'file_path': file_path,
            'dependencies_out': dependencies_out,
            'dependencies_in': dependencies_in,
            'impact_score': self.nodes.get(file_path, DependencyNode('', '', [], [], 0.0, 'low')).impact_score,
            'criticality': self.nodes.get(file_path, DependencyNode('', '', [], [], 0.0, 'low')).criticality
        }
    
    def get_impact_analysis(self, file_path: str) -> Dict[str, Any]:
        """Analyse l'impact d'une modification sur un fichier"""
        if file_path not in self.dependency_graph:
            return {'affected_files': [], 'impact_score': 0.0}
        
        # Trouver tous les fichiers qui dépendent de ce fichier (directement ou indirectement)
        affected_files = []
        visited = set()
        
        def dfs_impact(current_file, depth=0, max_depth=10):
            if depth > max_depth or current_file in visited:
                return
            
            visited.add(current_file)
            
            # Ajouter les dépendants directs
            for dependent in self.dependency_graph.successors(current_file):
                if dependent not in affected_files:
                    affected_files.append({
                        'file_path': dependent,
                        'distance': depth + 1,
                        'impact_type': 'direct' if depth == 0 else 'indirect'
                    })
                
                # Récursion pour les dépendants indirects
                dfs_impact(dependent, depth + 1, max_depth)
        
        dfs_impact(file_path)
        
        # Calculer le score d'impact global
        impact_score = len(affected_files) * 0.1
        for affected in affected_files:
            if affected['impact_type'] == 'direct':
                impact_score += 1.0
            else:
                impact_score += 0.5 / affected['distance']
        
        return {
            'file_path': file_path,
            'affected_files': affected_files,
            'total_affected': len(affected_files),
            'impact_score': min(impact_score, 10.0),  # Limiter à 10
            'risk_level': self._calculate_risk_level(impact_score)
        }
    
    def get_critical_files(self, top_n: int = 10) -> List[Dict[str, Any]]:
        """Identifie les fichiers les plus critiques"""
        critical_files = []
        
        for file_path, node in self.nodes.items():
            critical_files.append({
                'file_path': file_path,
                'impact_score': node.impact_score,
                'criticality': node.criticality,
                'dependencies_in_count': len(node.dependencies_in),
                'dependencies_out_count': len(node.dependencies_out),
                'centrality': self._calculate_centrality(file_path)
            })
        
        # Trier par score d'impact
        critical_files.sort(key=lambda x: x['impact_score'], reverse=True)
        
        return critical_files[:top_n]
    
    def detect_circular_dependencies(self) -> List[Dict[str, Any]]:
        """Détecte les dépendances circulaires"""
        return [asdict(cycle) for cycle in self.cycles]
    
    def suggest_refactoring(self, file_path: str) -> List[Dict[str, Any]]:
        """Suggère des refactorisations basées sur les dépendances"""
        suggestions = []
        
        if file_path not in self.nodes:
            return suggestions
        
        node = self.nodes[file_path]
        
        # Trop de dépendances sortantes
        if len(node.dependencies_out) > 10:
            suggestions.append({
                'type': 'extract_module',
                'priority': 'medium',
                'description': f'Fichier avec {len(node.dependencies_out)} dépendances sortantes. Considérer extraire certaines fonctionnalités.',
                'affected_dependencies': node.dependencies_out[:5]
            })
        
        # Trop de dépendances entrantes
        if len(node.dependencies_in) > 15:
            suggestions.append({
                'type': 'split_responsibilities',
                'priority': 'high',
                'description': f'Fichier très couplé avec {len(node.dependencies_in)} dépendants. Considérer diviser les responsabilités.',
                'affected_dependents': node.dependencies_in[:5]
            })
        
        # Fichier dans un cycle
        for cycle in self.cycles:
            if file_path in cycle.files_in_cycle:
                suggestions.append({
                    'type': 'break_cycle',
                    'priority': 'high',
                    'description': f'Fichier dans un cycle de dépendances avec {len(cycle.files_in_cycle)} fichiers.',
                    'cycle_files': cycle.files_in_cycle,
                    'suggested_fixes': cycle.suggested_fixes
                })
        
        return suggestions
    
    def export_dependency_graph(self, output_path: str, format: str = 'dot') -> bool:
        """Exporte le graphe de dépendances"""
        try:
            if format == 'dot':
                # Format Graphviz DOT
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write("digraph Dependencies {\n")
                    f.write("  rankdir=TB;\n")
                    f.write("  node [shape=box, style=rounded];\n")
                    
                    # Nœuds avec couleurs selon la criticité
                    for file_path, node in self.nodes.items():
                        color = {
                            'low': 'lightblue',
                            'medium': 'yellow',
                            'high': 'orange',
                            'critical': 'red'
                        }.get(node.criticality, 'lightgray')
                        
                        label = os.path.basename(file_path)
                        f.write(f'  "{file_path}" [label="{label}", fillcolor={color}, style=filled];\n')
                    
                    # Arêtes
                    for source_file, deps in self.dependencies.items():
                        for dep in deps:
                            style = "solid" if dep.strength > 0.7 else "dashed"
                            f.write(f'  "{source_file}" -> "{dep.target_file}" [style={style}];\n')
                    
                    f.write("}\n")
            
            elif format == 'json':
                # Format JSON
                graph_data = {
                    'nodes': [
                        {
                            'id': file_path,
                            'label': os.path.basename(file_path),
                            'impact_score': node.impact_score,
                            'criticality': node.criticality
                        }
                        for file_path, node in self.nodes.items()
                    ],
                    'edges': [
                        {
                            'source': source_file,
                            'target': dep.target_file,
                            'type': dep.dependency_type,
                            'strength': dep.strength
                        }
                        for source_file, deps in self.dependencies.items()
                        for dep in deps
                    ]
                }
                
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(graph_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Graphe de dépendances exporté: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de l'export: {e}")
            return False
    
    def _analyze_file_dependencies(self, file_path: str, project_root: str):
        """Analyse les dépendances d'un fichier"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            extension = Path(file_path).suffix.lower()
            dependencies = []
            
            if extension == '.py':
                dependencies = self._analyze_python_dependencies(file_path, content, project_root)
            elif extension in ['.js', '.ts', '.jsx', '.tsx']:
                dependencies = self._analyze_javascript_dependencies(file_path, content, project_root)
            elif extension == '.java':
                dependencies = self._analyze_java_dependencies(file_path, content, project_root)
            elif extension in ['.cpp', '.c', '.h']:
                dependencies = self._analyze_cpp_dependencies(file_path, content, project_root)
            
            if dependencies:
                self.dependencies[file_path] = dependencies
                
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse de {file_path}: {e}")
    
    def _analyze_python_dependencies(self, file_path: str, content: str, project_root: str) -> List[Dependency]:
        """Analyse les dépendances Python"""
        dependencies = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Import standard
            import_match = re.match(r'import\s+([^\s,]+)', line)
            if import_match:
                module_name = import_match.group(1)
                target_file = self._resolve_python_import(module_name, file_path, project_root)
                if target_file:
                    dependencies.append(Dependency(
                        source_file=file_path,
                        target_file=target_file,
                        dependency_type='import',
                        line_number=i + 1,
                        context=line,
                        strength=0.8
                    ))
            
            # From import
            from_match = re.match(r'from\s+([^\s]+)\s+import', line)
            if from_match:
                module_name = from_match.group(1)
                target_file = self._resolve_python_import(module_name, file_path, project_root)
                if target_file:
                    dependencies.append(Dependency(
                        source_file=file_path,
                        target_file=target_file,
                        dependency_type='from_import',
                        line_number=i + 1,
                        context=line,
                        strength=0.9
                    ))
        
        return dependencies
    
    def _analyze_javascript_dependencies(self, file_path: str, content: str, project_root: str) -> List[Dependency]:
        """Analyse les dépendances JavaScript/TypeScript"""
        dependencies = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Import ES6
            import_match = re.search(r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]', line)
            if import_match:
                module_path = import_match.group(1)
                target_file = self._resolve_javascript_import(module_path, file_path, project_root)
                if target_file:
                    dependencies.append(Dependency(
                        source_file=file_path,
                        target_file=target_file,
                        dependency_type='es6_import',
                        line_number=i + 1,
                        context=line,
                        strength=0.9
                    ))
            
            # Require CommonJS
            require_match = re.search(r'require\s*$$\s*[\'"]([^\'"]+)[\'"]\s*$$', line)
            if require_match:
                module_path = require_match.group(1)
                target_file = self._resolve_javascript_import(module_path, file_path, project_root)
                if target_file:
                    dependencies.append(Dependency(
                        source_file=file_path,
                        target_file=target_file,
                        dependency_type='require',
                        line_number=i + 1,
                        context=line,
                        strength=0.8
                    ))
        
        return dependencies
    
    def _analyze_java_dependencies(self, file_path: str, content: str, project_root: str) -> List[Dependency]:
        """Analyse les dépendances Java"""
        dependencies = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Import Java
            import_match = re.match(r'import\s+([^;]+);', line)
            if import_match:
                class_name = import_match.group(1)
                target_file = self._resolve_java_import(class_name, file_path, project_root)
                if target_file:
                    dependencies.append(Dependency(
                        source_file=file_path,
                        target_file=target_file,
                        dependency_type='import',
                        line_number=i + 1,
                        context=line,
                        strength=0.8
                    ))
        
        return dependencies
    
    def _analyze_cpp_dependencies(self, file_path: str, content: str, project_root: str) -> List[Dependency]:
        """Analyse les dépendances C/C++"""
        dependencies = []
        lines = content.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Include
            include_match = re.match(r'#include\s*[<"]([^>"]+)[>"]', line)
            if include_match:
                header_name = include_match.group(1)
                target_file = self._resolve_cpp_include(header_name, file_path, project_root)
                if target_file:
                    dependencies.append(Dependency(
                        source_file=file_path,
                        target_file=target_file,
                        dependency_type='include',
                        line_number=i + 1,
                        context=line,
                        strength=0.9
                    ))
        
        return dependencies
    
    def _resolve_python_import(self, module_name: str, source_file: str, project_root: str) -> Optional[str]:
        """Résout un import Python vers un fichier"""
        # Import relatif
        if module_name.startswith('.'):
            source_dir = os.path.dirname(source_file)
            # Simplification: chercher le fichier .py correspondant
            relative_path = module_name.replace('.', os.sep) + '.py'
            target_path = os.path.join(source_dir, relative_path)
            if os.path.exists(target_path):
                return target_path
        
        # Import absolu dans le projet
        module_path = module_name.replace('.', os.sep)
        possible_paths = [
            os.path.join(project_root, module_path + '.py'),
            os.path.join(project_root, module_path, '__init__.py')
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        return None
    
    def _resolve_javascript_import(self, module_path: str, source_file: str, project_root: str) -> Optional[str]:
        """Résout un import JavaScript vers un fichier"""
        source_dir = os.path.dirname(source_file)
        
        # Import relatif
        if module_path.startswith('./') or module_path.startswith('../'):
            target_path = os.path.normpath(os.path.join(source_dir, module_path))
            
            # Essayer différentes extensions
            extensions = ['', '.js', '.ts', '.jsx', '.tsx', '/index.js', '/index.ts']
            for ext in extensions:
                full_path = target_path + ext
                if os.path.exists(full_path):
                    return full_path
        
        # Import depuis node_modules (ignorer pour l'instant)
        return None
    
    def add_file(self, file_path: str, dependencies: List[str]):
        """Ajoute un fichier et ses dépendances au tracker."""
        
        # S'assurer que le nœud existe dans le graphe
        if not self.dependency_graph.has_node(file_path):
            self.dependency_graph.add_node(file_path)
            self.nodes[file_path] = DependencyNode(
                file_path=file_path,
                node_type='file',
                dependencies_in=[],
                dependencies_out=[],
                impact_score=0.0,
                criticality='low'
            )
        
        # Ajouter les dépendances sortantes
        for dep_path in dependencies:
            if not self.dependency_graph.has_node(dep_path):
                self.dependency_graph.add_node(dep_path)
            
            self.dependency_graph.add_edge(file_path, dep_path)
            
            # Mettre à jour les listes dans les nœuds
            if dep_path not in self.nodes[file_path].dependencies_out:
                self.nodes[file_path].dependencies_out.append(dep_path)
            
            if dep_path not in self.nodes:
                 self.nodes[dep_path] = DependencyNode(
                    file_path=dep_path, node_type='file',
                    dependencies_in=[], dependencies_out=[], impact_score=0.0, criticality='low'
                )

            if file_path not in self.nodes[dep_path].dependencies_in:
                self.nodes[dep_path].dependencies_in.append(file_path)

    def get_dependencies(self, file_path: str) -> List[str]:
        """Récupère les dépendances sortantes d'un fichier."""
        if file_path in self.nodes:
            return self.nodes[file_path].dependencies_out
        return []

    def get_dependents(self, file_path: str) -> List[str]:
        """Récupère les fichiers qui dépendent du fichier donné (dépendances entrantes)."""
        if file_path in self.nodes:
            return self.nodes[file_path].dependencies_in
        return []


    def _resolve_java_import(self, class_name: str, source_file: str, project_root: str) -> Optional[str]:
        """Résout un import Java vers un fichier"""
        # Convertir le nom de classe en chemin de fichier
        class_path = class_name.replace('.', os.sep) + '.java'
        
        # Chercher dans le projet
        for root, dirs, files in os.walk(project_root):
            if class_path.endswith(os.path.join(*class_path.split(os.sep)[-2:])):
                potential_file = os.path.join(root, os.path.basename(class_path))
                if os.path.exists(potential_file):
                    return potential_file
        
        return None
    
    def _resolve_cpp_include(self, header_name: str, source_file: str, project_root: str) -> Optional[str]:
        """Résout un include C/C++ vers un fichier"""
        source_dir = os.path.dirname(source_file)
        
        # Include relatif
        if not header_name.startswith('/'):
            target_path = os.path.join(source_dir, header_name)
            if os.path.exists(target_path):
                return target_path
        
        # Chercher dans le projet
        for root, dirs, files in os.walk(project_root):
            if header_name in files:
                return os.path.join(root, header_name)
        
        return None
    
    def _build_dependency_graph(self):
        """Construit le graphe de dépendances"""
        # Ajouter tous les nœuds
        all_files = set()
        for source_file, deps in self.dependencies.items():
            all_files.add(source_file)
            for dep in deps:
                all_files.add(dep.target_file)
        
        for file_path in all_files:
            self.dependency_graph.add_node(file_path)
            
            # Créer le nœud de données
            deps_out = []
            deps_in = []
            
            if file_path in self.dependencies:
                deps_out = [dep.target_file for dep in self.dependencies[file_path]]
            
            for source_file, deps in self.dependencies.items():
                for dep in deps:
                    if dep.target_file == file_path:
                        deps_in.append(source_file)
            
            self.nodes[file_path] = DependencyNode(
                file_path=file_path,
                node_type='file',
                dependencies_in=deps_in,
                dependencies_out=deps_out,
                impact_score=0.0,  # Calculé plus tard
                criticality='low'  # Calculé plus tard
            )
        
        # Ajouter les arêtes
        for source_file, deps in self.dependencies.items():
            for dep in deps:
                self.dependency_graph.add_edge(source_file, dep.target_file, weight=dep.strength)
    
    def _calculate_impact_scores(self):
        """Calcule les scores d'impact pour tous les nœuds"""
        if not self.dependency_graph.nodes():
            return
        
        # Calculer la centralité
        try:
            centrality = nx.betweenness_centrality(self.dependency_graph)
            pagerank = nx.pagerank(self.dependency_graph)
        except:
            centrality = {node: 0.0 for node in self.dependency_graph.nodes()}
            pagerank = {node: 1.0/len(self.dependency_graph.nodes()) for node in self.dependency_graph.nodes()}
        
        for file_path, node in self.nodes.items():
            # Score basé sur le nombre de dépendants
            dependents_score = len(node.dependencies_in) * 0.3
            
            # Score basé sur la centralité
            centrality_score = centrality.get(file_path, 0.0) * 5.0
            
            # Score basé sur PageRank
            pagerank_score = pagerank.get(file_path, 0.0) * 10.0
            
            # Score composite
            impact_score = dependents_score + centrality_score + pagerank_score
            
            node.impact_score = impact_score
            
            # Déterminer la criticité
            if impact_score > 5.0:
                node.criticality = 'critical'
            elif impact_score > 3.0:
                node.criticality = 'high'
            elif impact_score > 1.0:
                node.criticality = 'medium'
            else:
                node.criticality = 'low'
    
    def _detect_cycles(self):
        """Détecte les cycles dans le graphe de dépendances"""
        try:
            cycles = list(nx.simple_cycles(self.dependency_graph))
            
            for i, cycle in enumerate(cycles):
                if len(cycle) > 1:  # Ignorer les auto-références
                    severity = 'high' if len(cycle) > 3 else 'medium'
                    
                    # Suggérer des corrections
                    suggested_fixes = []
                    if len(cycle) == 2:
                        suggested_fixes.append("Extraire une interface ou classe abstraite commune")
                        suggested_fixes.append("Utiliser l'injection de dépendance")
                    else:
                        suggested_fixes.append("Réorganiser l'architecture en couches")
                        suggested_fixes.append("Introduire un médiateur ou un bus d'événements")
                    
                    cyclic_dep = CyclicDependency(
                        cycle_id=f"cycle_{i}",
                        files_in_cycle=cycle,
                        cycle_length=len(cycle),
                        severity=severity,
                        suggested_fixes=suggested_fixes
                    )
                    
                    self.cycles.append(cyclic_dep)
                    
        except Exception as e:
            logger.error(f"Erreur lors de la détection de cycles: {e}")
    
    def _calculate_centrality(self, file_path: str) -> float:
        """Calcule la centralité d'un nœud"""
        if file_path not in self.dependency_graph:
            return 0.0
        
        try:
            centrality = nx.betweenness_centrality(self.dependency_graph)
            return centrality.get(file_path, 0.0)
        except:
            return 0.0
    
    def _calculate_risk_level(self, impact_score: float) -> str:
        """Calcule le niveau de risque basé sur le score d'impact"""
        if impact_score > 7.0:
            return 'critical'
        elif impact_score > 4.0:
            return 'high'
        elif impact_score > 2.0:
            return 'medium'
        else:
            return 'low'
    
    def _generate_dependency_summary(self) -> Dict[str, Any]:
        """Génère un résumé des dépendances"""
        total_files = len(self.nodes)
        total_dependencies = sum(len(deps) for deps in self.dependencies.values())
        
        # Compter par criticité
        criticality_counts = defaultdict(int)
        for node in self.nodes.values():
            criticality_counts[node.criticality] += 1
        
        return {
            'total_files': total_files,
            'total_dependencies': total_dependencies,
            'average_dependencies_per_file': total_dependencies / max(total_files, 1),
            'cyclic_dependencies': len(self.cycles),
            'criticality_distribution': dict(criticality_counts),
            'most_critical_files': [
                {'file': fp, 'score': node.impact_score}
                for fp, node in sorted(self.nodes.items(), key=lambda x: x[1].impact_score, reverse=True)[:5]
            ],
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    def _save_dependencies(self, project_id: str):
        """Sauvegarde les dépendances"""
        try:
            project_dir = self.storage_path / project_id
            project_dir.mkdir(exist_ok=True)
            
            # Sauvegarder les dépendances
            deps_file = project_dir / "dependencies.json"
            deps_data = {}
            for source_file, deps in self.dependencies.items():
                deps_data[source_file] = [asdict(dep) for dep in deps]
            
            with open(deps_file, 'w', encoding='utf-8') as f:
                json.dump(deps_data, f, indent=2, ensure_ascii=False, default=str)
            
            # Sauvegarder les nœuds
            nodes_file = project_dir / "nodes.json"
            nodes_data = {fp: asdict(node) for fp, node in self.nodes.items()}
            with open(nodes_file, 'w', encoding='utf-8') as f:
                json.dump(nodes_data, f, indent=2, ensure_ascii=False, default=str)
            
            # Sauvegarder les cycles
            cycles_file = project_dir / "cycles.json"
            cycles_data = [asdict(cycle) for cycle in self.cycles]
            with open(cycles_file, 'w', encoding='utf-8') as f:
                json.dump(cycles_data, f, indent=2, ensure_ascii=False, default=str)
                
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde: {e}")
