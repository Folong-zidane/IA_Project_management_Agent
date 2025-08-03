"""
Gestionnaire de snapshots d'état de projet.

Ce module gère la création, comparaison et restauration de snapshots
complets de l'état d'un projet à différents moments.
"""

import os
import json
import logging
import hashlib
import zipfile
import shutil
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
import tempfile

from persistence.database import DatabaseManager
from persistence.models import Snapshot

logger = logging.getLogger(__name__)

@dataclass
class FileSnapshot:
    path: str
    size: int
    modified_time: datetime
    hash_md5: str
    hash_sha256: str
    content_preview: str
    file_type: str

@dataclass
class ProjectSnapshot:
    snapshot_id: str
    project_id: str
    timestamp: datetime
    description: str
    author: str
    version: str
    files: List[FileSnapshot]
    metadata: Dict[str, Any]
    size_bytes: int
    compressed_size: int
    file_count: int

@dataclass
class SnapshotComparison:
    snapshot_a_id: str
    snapshot_b_id: str
    comparison_timestamp: datetime
    files_added: List[str]
    files_removed: List[str]
    files_modified: List[Dict[str, Any]]
    files_unchanged: List[str]
    summary: Dict[str, Any]

class SnapshotManager:
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.snapshots: Dict[str, ProjectSnapshot] = {}
        self.max_snapshots_per_project = 20
        self.storage_path = Path("data/snapshots")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.compression_enabled = True

    def create_snapshot(self, project_path: str, project_id: str, 
                       description: str = "", author: str = "system") -> Optional[str]:
        try:
            logger.info(f"Création du snapshot pour le projet {project_id}")
            timestamp = datetime.now()
            snapshot_id = f"{project_id}_{timestamp.strftime('%Y%m%d_%H%M%S')}"
            files = []
            total_size = 0

            for root, dirs, filenames in os.walk(project_path):
                dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__', 'build', 'dist', 'target']]
                for filename in filenames:
                    file_path = os.path.join(root, filename)
                    relative_path = os.path.relpath(file_path, project_path)
                    if self._should_ignore_file(file_path):
                        continue
                    try:
                        file_snapshot = self._create_file_snapshot(file_path, relative_path)
                        files.append(file_snapshot)
                        total_size += file_snapshot.size
                    except Exception as e:
                        logger.warning(f"Impossible de créer le snapshot du fichier {file_path}: {e}")

            project_snapshot = ProjectSnapshot(
                snapshot_id=snapshot_id,
                project_id=project_id,
                timestamp=timestamp,
                description=description,
                author=author,
                version="1.0",
                files=files,
                metadata={
                    'project_path': project_path,
                    'total_files': len(files),
                    'languages': self._detect_languages(files),
                    'creation_method': 'full_scan'
                },
                size_bytes=total_size,
                compressed_size=0,
                file_count=len(files)
            )

            if self._save_snapshot(project_snapshot, project_path):
                self.snapshots[snapshot_id] = project_snapshot
                self._cleanup_old_snapshots(project_id)
                logger.info(f"Snapshot créé: {snapshot_id} ({len(files)} fichiers, {total_size} bytes)")
                return snapshot_id
            return None
        except Exception as e:
            logger.error(f"Erreur lors de la création du snapshot: {e}")
            return None

    def get_snapshot(self, snapshot_id: str) -> Optional[ProjectSnapshot]:
        if snapshot_id in self.snapshots:
            return self.snapshots[snapshot_id]
        return self._load_snapshot(snapshot_id)

    def list_snapshots(self, project_id: str) -> List[Dict[str, Any]]:
        snapshots = []
        try:
            project_dir = self.storage_path / project_id
            if not project_dir.exists():
                return snapshots
            for snapshot_file in project_dir.glob("*.json"):
                try:
                    with open(snapshot_file, 'r', encoding='utf-8') as f:
                        snapshot_data = json.load(f)
                    snapshots.append({
                        'snapshot_id': snapshot_data['snapshot_id'],
                        'timestamp': snapshot_data['timestamp'],
                        'description': snapshot_data['description'],
                        'author': snapshot_data['author'],
                        'file_count': snapshot_data['file_count'],
                        'size_bytes': snapshot_data['size_bytes'],
                        'compressed_size': snapshot_data.get('compressed_size', 0)
                    })
                except Exception as e:
                    logger.warning(f"Erreur lors du chargement de {snapshot_file}: {e}")
            snapshots.sort(key=lambda x: x['timestamp'], reverse=True)
        except Exception as e:
            logger.error(f"Erreur lors de la liste des snapshots: {e}")
        return snapshots

    def compare_snapshots(self, snapshot_a_id: str, snapshot_b_id: str) -> Optional[SnapshotComparison]:
        try:
            snapshot_a = self.get_snapshot(snapshot_a_id)
            snapshot_b = self.get_snapshot(snapshot_b_id)
            if not snapshot_a or not snapshot_b:
                logger.error("Un ou plusieurs snapshots non trouvés")
                return None
            files_a = {f.path: f for f in snapshot_a.files}
            files_b = {f.path: f for f in snapshot_b.files}
            files_added = [path for path in files_b if path not in files_a]
            files_removed = [path for path in files_a if path not in files_b]
            files_modified = []
            files_unchanged = []
            for path in files_a:
                if path in files_b:
                    file_a = files_a[path]
                    file_b = files_b[path]
                    if file_a.hash_sha256 != file_b.hash_sha256:
                        files_modified.append({
                            'path': path,
                            'size_change': file_b.size - file_a.size,
                            'modified_time_a': file_a.modified_time.isoformat(),
                            'modified_time_b': file_b.modified_time.isoformat(),
                            'hash_a': file_a.hash_sha256[:8],
                            'hash_b': file_b.hash_sha256[:8]
                        })
                    else:
                        files_unchanged.append(path)
            total_changes = len(files_added) + len(files_removed) + len(files_modified)
            size_change = sum(files_b[f].size for f in files_added) - sum(files_a[f].size for f in files_removed)
            size_change += sum(mod['size_change'] for mod in files_modified)
            summary = {
                'total_changes': total_changes,
                'files_added_count': len(files_added),
                'files_removed_count': len(files_removed),
                'files_modified_count': len(files_modified),
                'files_unchanged_count': len(files_unchanged),
                'size_change_bytes': size_change,
                'change_percentage': (total_changes / max(len(files_a), 1)) * 100
            }
            comparison = SnapshotComparison(
                snapshot_a_id=snapshot_a_id,
                snapshot_b_id=snapshot_b_id,
                comparison_timestamp=datetime.now(),
                files_added=files_added,
                files_removed=files_removed,
                files_modified=files_modified,
                files_unchanged=files_unchanged,
                summary=summary
            )
            logger.info(f"Comparaison terminée: {total_changes} changements détectés")
            return comparison
        except Exception as e:
            logger.error(f"Erreur lors de la comparaison: {e}")
            return None

    def get_timeline(self, project_id: str, days: int = 30) -> List[Dict[str, Any]]:
        timeline = []
        try:
            snapshots = self.list_snapshots(project_id)
            cutoff_date = datetime.now() - timedelta(days=days)
            for snapshot in snapshots:
                snapshot_date = datetime.fromisoformat(snapshot['timestamp'])
                if snapshot_date >= cutoff_date:
                    timeline.append({
                        'date': snapshot_date.date().isoformat(),
                        'time': snapshot_date.time().isoformat(),
                        'snapshot_id': snapshot['snapshot_id'],
                        'description': snapshot['description'],
                        'author': snapshot['author'],
                        'file_count': snapshot['file_count'],
                        'impact_score': self._calculate_impact_score(snapshot)
                    })
            timeline_by_date = {}
            for item in timeline:
                date = item['date']
                if date not in timeline_by_date:
                    timeline_by_date[date] = []
                timeline_by_date[date].append(item)
            return [
                {
                    'date': date,
                    'snapshots': snapshots_list,
                    'total_snapshots': len(snapshots_list)
                }
                for date, snapshots_list in sorted(timeline_by_date.items(), reverse=True)
            ]
        except Exception as e:
            logger.error(f"Erreur lors de la création de la timeline: {e}")
            return []

    def get_latest_snapshot(self, project_id: str) -> Optional[ProjectSnapshot]:
        snapshots_summary = self.list_snapshots(project_id)
        if not snapshots_summary:
            return None
        latest_snapshot_id = snapshots_summary[0]['snapshot_id']
        return self.get_snapshot(latest_snapshot_id)

    def restore_snapshot(self, snapshot_id: str, target_path: str) -> bool:
        try:
            snapshot = self.get_snapshot(snapshot_id)
            if not snapshot:
                logger.error(f"Snapshot {snapshot_id} non trouvé")
                return False
            target_dir = Path(target_path)
            target_dir.mkdir(parents=True, exist_ok=True)
            project_dir = self.storage_path / snapshot.project_id
            archive_path = project_dir / f"{snapshot_id}.zip"
            if archive_path.exists():
                with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                    zip_ref.extractall(target_dir)
                logger.info(f"Snapshot {snapshot_id} restauré depuis l'archive vers {target_path}")
                return True
            else:
                logger.warning(f"Archive non trouvée pour {snapshot_id}")
                return False
        except Exception as e:
            logger.error(f"Erreur lors de la restauration: {e}")
            return False

    def delete_snapshot(self, snapshot_id: str) -> bool:
        try:
            snapshot = self.get_snapshot(snapshot_id)
            if not snapshot:
                return False
            project_dir = self.storage_path / snapshot.project_id
            metadata_file = project_dir / f"{snapshot_id}.json"
            archive_file = project_dir / f"{snapshot_id}.zip"
            if metadata_file.exists():
                metadata_file.unlink()
            if archive_file.exists():
                archive_file.unlink()
            if snapshot_id in self.snapshots:
                del self.snapshots[snapshot_id]
            logger.info(f"Snapshot {snapshot_id} supprimé")
            return True
        except Exception as e:
            logger.error(f"Erreur lors de la suppression: {e}")
            return False

    def export_snapshot(self, snapshot_id: str, export_path: str) -> bool:
        try:
            snapshot = self.get_snapshot(snapshot_id)
            if not snapshot:
                return False
            project_dir = self.storage_path / snapshot.project_id
            archive_path = project_dir / f"{snapshot_id}.zip"
            if archive_path.exists():
                shutil.copy2(archive_path, export_path)
                logger.info(f"Snapshot exporté vers {export_path}")
                return True
            else:
                logger.error(f"Archive du snapshot {snapshot_id} non trouvée")
                return False
        except Exception as e:
            logger.error(f"Erreur lors de l'export: {e}")
            return False

    def import_snapshot(self, import_path: str, project_id: str) -> Optional[str]:
        try:
            if not os.path.exists(import_path):
                logger.error(f"Fichier d'import non trouvé: {import_path}")
                return None
            timestamp = datetime.now()
            snapshot_id = f"{project_id}_imported_{timestamp.strftime('%Y%m%d_%H%M%S')}"
            project_dir = self.storage_path / project_id
            project_dir.mkdir(exist_ok=True)
            archive_path = project_dir / f"{snapshot_id}.zip"
            shutil.copy2(import_path, archive_path)
            with tempfile.TemporaryDirectory() as temp_dir:
                with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                    zip_ref.extractall(temp_dir)
                created_id = self.create_snapshot(
                    temp_dir, 
                    project_id, 
                    f"Importé depuis {os.path.basename(import_path)}",
                    "import"
                )
                if created_id:
                    new_archive_path = project_dir / f"{created_id}.zip"
                    if new_archive_path.exists():
                        new_archive_path.unlink()
                    shutil.move(archive_path, new_archive_path)
                    logger.info(f"Snapshot importé: {created_id}")
                    return created_id
            return None
        except Exception as e:
            logger.error(f"Erreur lors de l'import: {e}")
            return None

    def _create_file_snapshot(self, file_path: str, relative_path: str) -> FileSnapshot:
        stat = os.stat(file_path)
        with open(file_path, 'rb') as f:
            content = f.read()
            md5_hash = hashlib.md5(content).hexdigest()
            sha256_hash = hashlib.sha256(content).hexdigest()
        content_preview = ""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content_preview = f.read(500)
        except Exception:
            content_preview = "[Fichier binaire]"
        return FileSnapshot(
            path=relative_path,
            size=stat.st_size,
            modified_time=datetime.fromtimestamp(stat.st_mtime),
            hash_md5=md5_hash,
            hash_sha256=sha256_hash,
            content_preview=content_preview,
            file_type=self._detect_file_type(file_path)
        )

    def _should_ignore_file(self, file_path: str) -> bool:
        ignore_patterns = [
            '.git', '.svn', '.hg',
            '__pycache__', '.pyc', '.pyo',
            'node_modules', '.npm',
            '.DS_Store', 'Thumbs.db',
            '.log', '.tmp', '.temp',
            '.class', '.o', '.obj'
        ]
        file_path_lower = file_path.lower()
        return any(pattern in file_path_lower for pattern in ignore_patterns)

    def _detect_file_type(self, file_path: str) -> str:
        extension = Path(file_path).suffix.lower()
        type_mapping = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.h': 'header',
            '.css': 'stylesheet',
            '.html': 'markup',
            '.json': 'data',
            '.xml': 'markup',
            '.yaml': 'config',
            '.yml': 'config',
            '.md': 'documentation',
            '.txt': 'text',
            '.sql': 'database',
            '.png': 'image',
            '.jpg': 'image',
            '.jpeg': 'image',
            '.gif': 'image',
            '.pdf': 'document'
        }
        return type_mapping.get(extension, 'unknown')

    def _detect_languages(self, files: List[FileSnapshot]) -> List[str]:
        languages = set()
        for file_snapshot in files:
            if file_snapshot.file_type in ['python', 'javascript', 'typescript', 'java', 'cpp', 'c']:
                languages.add(file_snapshot.file_type)
        return list(languages)

    def _calculate_impact_score(self, snapshot: Dict[str, Any]) -> float:
        file_count = snapshot.get('file_count', 0)
        size_mb = snapshot.get('size_bytes', 0) / (1024 * 1024)
        score = (file_count * 0.1) + (size_mb * 0.01)
        return min(score, 10.0)

    def _save_snapshot(self, snapshot: ProjectSnapshot, project_path: str) -> bool:
        try:
            project_dir = self.storage_path / snapshot.project_id
            project_dir.mkdir(exist_ok=True)
            metadata_file = project_dir / f"{snapshot.snapshot_id}.json"
            with open(metadata_file, 'w', encoding='utf-8') as f:
                json.dump(asdict(snapshot), f, indent=2, ensure_ascii=False, default=str)
            if self.compression_enabled:
                archive_path = project_dir / f"{snapshot.snapshot_id}.zip"
                with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                    for root, dirs, files in os.walk(project_path):
                        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', '__pycache__', 'build', 'dist']]
                        for file in files:
                            file_path = os.path.join(root, file)
                            if not self._should_ignore_file(file_path):
                                arcname = os.path.relpath(file_path, project_path)
                                zip_file.write(file_path, arcname)
                snapshot.compressed_size = os.path.getsize(archive_path)
                with open(metadata_file, 'w', encoding='utf-8') as f:
                    json.dump(asdict(snapshot), f, indent=2, ensure_ascii=False, default=str)
            return True
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde du snapshot: {e}")
            return False

    def _load_snapshot(self, snapshot_id: str) -> Optional[ProjectSnapshot]:
        try:
            for project_dir in self.storage_path.iterdir():
                if project_dir.is_dir():
                    metadata_file = project_dir / f"{snapshot_id}.json"
                    if metadata_file.exists():
                        with open(metadata_file, 'r', encoding='utf-8') as f:
                            snapshot_data = json.load(f)
                        files = []
                        for file_data in snapshot_data['files']:
                            file_snapshot = FileSnapshot(
                                path=file_data['path'],
                                size=file_data['size'],
                                modified_time=datetime.fromisoformat(file_data['modified_time']),
                                hash_md5=file_data['hash_md5'],
                                hash_sha256=file_data['hash_sha256'],
                                content_preview=file_data['content_preview'],
                                file_type=file_data['file_type']
                            )
                            files.append(file_snapshot)
                        snapshot = ProjectSnapshot(
                            snapshot_id=snapshot_data['snapshot_id'],
                            project_id=snapshot_data['project_id'],
                            timestamp=datetime.fromisoformat(snapshot_data['timestamp']),
                            description=snapshot_data['description'],
                            author=snapshot_data['author'],
                            version=snapshot_data['version'],
                            files=files,
                            metadata=snapshot_data['metadata'],
                            size_bytes=snapshot_data['size_bytes'],
                            compressed_size=snapshot_data.get('compressed_size', 0),
                            file_count=snapshot_data['file_count']
                        )
                        self.snapshots[snapshot_id] = snapshot
                        return snapshot
            return None
        except Exception as e:
            logger.error(f"Erreur lors du chargement du snapshot {snapshot_id}: {e}")
            return None

    def _cleanup_old_snapshots(self, project_id: str):
        try:
            snapshots = self.list_snapshots(project_id)
            if len(snapshots) > self.max_snapshots_per_project:
                snapshots_to_delete = snapshots[self.max_snapshots_per_project:]
                for snapshot in snapshots_to_delete:
                    self.delete_snapshot(snapshot['snapshot_id'])
                logger.info(f"Nettoyage: {len(snapshots_to_delete)} anciens snapshots supprimés")
        except Exception as e:
            logger.error(f"Erreur lors du nettoyage: {e}")