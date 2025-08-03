"""
File import system for various file formats and sources.
"""

import os
import json
import csv
import xml.etree.ElementTree as ET
import zipfile
import tarfile
from typing import Dict, List, Optional, Any, Union
from pathlib import Path
from dataclasses import dataclass
import logging
import mimetypes
import chardet

logger = logging.getLogger(__name__)

@dataclass
class ImportResult:
    """Result of file import operation."""
    success: bool
    file_path: str
    content_type: str
    size_bytes: int
    encoding: str = "utf-8"
    data: Any = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class FileImporter:
    """Handles importing files from various sources and formats."""
    
    def __init__(self, max_file_size: int = 100 * 1024 * 1024):  # 100MB default
        self.max_file_size = max_file_size
        self.supported_formats = {
            '.json': self._import_json,
            '.csv': self._import_csv,
            '.xml': self._import_xml,
            '.txt': self._import_text,
            '.md': self._import_text,
            '.py': self._import_text,
            '.js': self._import_text,
            '.ts': self._import_text,
            '.html': self._import_text,
            '.css': self._import_text,
            '.yaml': self._import_yaml,
            '.yml': self._import_yaml,
            '.zip': self._import_zip,
            '.tar': self._import_tar,
            '.tar.gz': self._import_tar
        }
        
    def import_file(self, file_path: Union[str, Path], 
                   encoding: Optional[str] = None) -> ImportResult:
        """Import a single file."""
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                return ImportResult(
                    success=False,
                    file_path=str(file_path),
                    content_type="unknown",
                    size_bytes=0,
                    error="File not found"
                )
                
            # Check file size
            size_bytes = file_path.stat().st_size
            if size_bytes > self.max_file_size:
                return ImportResult(
                    success=False,
                    file_path=str(file_path),
                    content_type="unknown",
                    size_bytes=size_bytes,
                    error=f"File too large: {size_bytes} bytes (max: {self.max_file_size})"
                )
                
            # Detect content type
            content_type, _ = mimetypes.guess_type(str(file_path))
            if not content_type:
                content_type = "application/octet-stream"
                
            # Detect encoding for text files
            if not encoding and content_type.startswith('text/'):
                encoding = self._detect_encoding(file_path)
                
            # Get file extension
            ext = file_path.suffix.lower()
            if ext == '.gz' and file_path.stem.endswith('.tar'):
                ext = '.tar.gz'
                
            # Import based on format
            if ext in self.supported_formats:
                data = self.supported_formats[ext](file_path, encoding)
            else:
                # Default to binary import
                data = self._import_binary(file_path)
                
            return ImportResult(
                success=True,
                file_path=str(file_path),
                content_type=content_type,
                size_bytes=size_bytes,
                encoding=encoding or "binary",
                data=data,
                metadata={
                    "extension": ext,
                    "name": file_path.name,
                    "stem": file_path.stem,
                    "modified_time": file_path.stat().st_mtime
                }
            )
            
        except Exception as e:
            logger.error(f"Error importing file {file_path}: {e}")
            return ImportResult(
                success=False,
                file_path=str(file_path),
                content_type="unknown",
                size_bytes=0,
                error=str(e)
            )
            
    def import_directory(self, dir_path: Union[str, Path], 
                        recursive: bool = True,
                        file_patterns: Optional[List[str]] = None) -> List[ImportResult]:
        """Import all files from a directory."""
        results = []
        dir_path = Path(dir_path)
        
        if not dir_path.exists() or not dir_path.is_dir():
            return [ImportResult(
                success=False,
                file_path=str(dir_path),
                content_type="unknown",
                size_bytes=0,
                error="Directory not found"
            )]
            
        try:
            # Get file list
            if recursive:
                files = dir_path.rglob('*')
            else:
                files = dir_path.glob('*')
                
            # Filter files
            files = [f for f in files if f.is_file()]
            
            # Apply patterns if specified
            if file_patterns:
                filtered_files = []
                for pattern in file_patterns:
                    filtered_files.extend(dir_path.glob(pattern))
                files = list(set(filtered_files))
                
            # Import each file
            for file_path in files:
                result = self.import_file(file_path)
                results.append(result)
                
        except Exception as e:
            logger.error(f"Error importing directory {dir_path}: {e}")
            results.append(ImportResult(
                success=False,
                file_path=str(dir_path),
                content_type="unknown",
                size_bytes=0,
                error=str(e)
            ))
            
        return results
        
    def _detect_encoding(self, file_path: Path) -> str:
        """Detect file encoding."""
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read(10000)  # Read first 10KB
                result = chardet.detect(raw_data)
                return result.get('encoding', 'utf-8')
        except Exception:
            return 'utf-8'
            
    def _import_json(self, file_path: Path, encoding: Optional[str] = None) -> Any:
        """Import JSON file."""
        with open(file_path, 'r', encoding=encoding or 'utf-8') as f:
            return json.load(f)
            
    def _import_csv(self, file_path: Path, encoding: Optional[str] = None) -> List[Dict[str, Any]]:
        """Import CSV file."""
        data = []
        with open(file_path, 'r', encoding=encoding or 'utf-8', newline='') as f:
            # Try to detect delimiter
            sample = f.read(1024)
            f.seek(0)
            
            sniffer = csv.Sniffer()
            delimiter = sniffer.sniff(sample).delimiter
            
            reader = csv.DictReader(f, delimiter=delimiter)
            for row in reader:
                data.append(dict(row))
                
        return data
        
    def _import_xml(self, file_path: Path, encoding: Optional[str] = None) -> Dict[str, Any]:
        """Import XML file."""
        tree = ET.parse(file_path)
        root = tree.getroot()
        
        def xml_to_dict(element):
            result = {}
            
            # Add attributes
            if element.attrib:
                result['@attributes'] = element.attrib
                
            # Add text content
            if element.text and element.text.strip():
                if len(element) == 0:
                    return element.text.strip()
                result['#text'] = element.text.strip()
                
            # Add child elements
            for child in element:
                child_data = xml_to_dict(child)
                if child.tag in result:
                    if not isinstance(result[child.tag], list):
                        result[child.tag] = [result[child.tag]]
                    result[child.tag].append(child_data)
                else:
                    result[child.tag] = child_data
                    
            return result
            
        return {root.tag: xml_to_dict(root)}
        
    def _import_text(self, file_path: Path, encoding: Optional[str] = None) -> str:
        """Import text file."""
        with open(file_path, 'r', encoding=encoding or 'utf-8') as f:
            return f.read()
            
    def _import_yaml(self, file_path: Path, encoding: Optional[str] = None) -> Any:
        """Import YAML file."""
        try:
            import yaml
            with open(file_path, 'r', encoding=encoding or 'utf-8') as f:
                return yaml.safe_load(f)
        except ImportError:
            logger.warning("PyYAML not installed, treating as text file")
            return self._import_text(file_path, encoding)
            
    def _import_binary(self, file_path: Path) -> bytes:
        """Import binary file."""
        with open(file_path, 'rb') as f:
            return f.read()
            
    def _import_zip(self, file_path: Path, encoding: Optional[str] = None) -> Dict[str, Any]:
        """Import ZIP archive."""
        data = {
            'files': {},
            'metadata': {
                'total_files': 0,
                'total_size': 0
            }
        }
        
        with zipfile.ZipFile(file_path, 'r') as zip_file:
            for info in zip_file.infolist():
                if not info.is_dir():
                    try:
                        content = zip_file.read(info.filename)
                        
                        # Try to decode as text if possible
                        try:
                            if encoding:
                                decoded_content = content.decode(encoding)
                            else:
                                decoded_content = content.decode('utf-8')
                            data['files'][info.filename] = decoded_content
                        except UnicodeDecodeError:
                            # Store as binary
                            data['files'][info.filename] = content
                            
                        data['metadata']['total_files'] += 1
                        data['metadata']['total_size'] += info.file_size
                        
                    except Exception as e:
                        logger.warning(f"Error reading {info.filename} from ZIP: {e}")
                        
        return data
        
    # Fichier : integrations/file_importer.py

    def _import_tar(self, file_path: Path, encoding: Optional[str] = None) -> Dict[str, Any]:
        """Import TAR archive."""
        data = {
            'files': {},
            'metadata': {
                'total_files': 0,
                'total_size': 0
            }
        }
        
        mode = 'r:gz' if file_path.suffix == '.gz' else 'r'
        
        with tarfile.open(file_path, mode) as tar_file:
            for member in tar_file.getmembers():
                if member.isfile():
                    try:
                        # CORRECTION : Vérifier si extractfile() retourne un objet valide avant de lire.
                        extracted_file = tar_file.extractfile(member)
                        
                        if extracted_file is not None:
                            content = extracted_file.read()
                            
                            # Try to decode as text if possible
                            try:
                                if encoding:
                                    decoded_content = content.decode(encoding)
                                else:
                                    decoded_content = content.decode('utf-8')
                                data['files'][member.name] = decoded_content
                            except UnicodeDecodeError:
                                # Store as binary
                                data['files'][member.name] = content
                                
                            data['metadata']['total_files'] += 1
                            data['metadata']['total_size'] += member.size
                        else:
                            logger.warning(f"Could not extract file-like object for member {member.name} from TAR archive.")
                            
                    except Exception as e:
                        # Cet `except` attrape maintenant les erreurs potentielles de .read() ou .decode()
                        logger.warning(f"Error reading {member.name} from TAR: {e}")
                        
        return data
            
    def export_data(self, data: Any, output_path: Union[str, Path], 
                   format: Optional[str] = None) -> bool:
        """Export data to file."""
        try:
            output_path = Path(output_path)
            
            if format is None:
                format = output_path.suffix.lower().lstrip('.')
                
            if format == 'json':
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                    
            elif format == 'csv':
                if isinstance(data, list) and data and isinstance(data[0], dict):
                    with open(output_path, 'w', encoding='utf-8', newline='') as f:
                        writer = csv.DictWriter(f, fieldnames=data[0].keys())
                        writer.writeheader()
                        writer.writerows(data)
                else:
                    raise ValueError("CSV export requires list of dictionaries")
                    
            elif format in ['txt', 'md']:
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(str(data))
                    
            elif format == 'yaml':
                try:
                    import yaml
                    with open(output_path, 'w', encoding='utf-8') as f:
                        yaml.dump(data, f, default_flow_style=False)
                except ImportError:
                    raise ValueError("PyYAML not installed for YAML export")
                    
            else:
                raise ValueError(f"Unsupported export format: {format}")
                
            logger.info(f"Data exported to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting data: {e}")
            return False
            
    def get_supported_formats(self) -> List[str]:
        """Get list of supported file formats."""
        return list(self.supported_formats.keys())
        
    def validate_file(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """Validate file before import."""
        file_path = Path(file_path)
        
        validation = {
            'exists': file_path.exists(),
            'is_file': file_path.is_file() if file_path.exists() else False,
            'size_bytes': 0,
            'size_ok': False,
            'format_supported': False,
            'readable': False,
            'encoding': None
        }
        
        if validation['exists'] and validation['is_file']:
            try:
                stat = file_path.stat()
                validation['size_bytes'] = stat.st_size
                validation['size_ok'] = stat.st_size <= self.max_file_size
                
                ext = file_path.suffix.lower()
                validation['format_supported'] = ext in self.supported_formats
                
                # Test readability
                try:
                    with open(file_path, 'rb') as f:
                        f.read(1)
                    validation['readable'] = True
                    
                    # Detect encoding for text files
                    content_type, _ = mimetypes.guess_type(str(file_path))
                    if content_type and content_type.startswith('text/'):
                        validation['encoding'] = self._detect_encoding(file_path)
                        
                except Exception:
                    validation['readable'] = False
                    
            except Exception as e:
                logger.error(f"Error validating file {file_path}: {e}")
                
        return validation
