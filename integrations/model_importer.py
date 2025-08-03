"""
Model Importer for Multi-Agent System
Handles importing and managing AI models from various providers
"""

import os
import json
import yaml
import requests
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import logging
from pathlib import Path
import hashlib
import tempfile
import shutil


logger = logging.getLogger(__name__)

class ModelProvider(Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    HUGGINGFACE = "huggingface"
    LOCAL = "local"
    CUSTOM = "custom"

class ModelType(Enum):
    CHAT = "chat"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    IMAGE = "image"
    AUDIO = "audio"
    MULTIMODAL = "multimodal"

@dataclass
class ModelConfig:
    """Configuration for an AI model"""
    name: str
    provider: ModelProvider
    model_type: ModelType
    model_id: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    max_tokens: int = 4096
    temperature: float = 0.7
    top_p: float = 1.0
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    stop_sequences: Optional[List[str]] = None
    context_window: int = 4096
    cost_per_token: float = 0.0
    capabilities: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.stop_sequences is None:
            self.stop_sequences = []
        if self.capabilities is None:
            self.capabilities = []
        if self.metadata is None:
            self.metadata = {}

class ModelImporter:
    """Handles importing and managing AI models"""
    
    def __init__(self, config_dir: str = "config/models"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.models: Dict[str, ModelConfig] = {}
        self.load_models()
    
    def load_models(self):
        """Load all model configurations"""
        try:
            for config_file in self.config_dir.glob("*.json"):
                with open(config_file, 'r') as f:
                    data = json.load(f)
                    model = ModelConfig(**data)
                    self.models[model.name] = model
            
            for config_file in self.config_dir.glob("*.yaml"):
                with open(config_file, 'r') as f:
                    data = yaml.safe_load(f)
                    model = ModelConfig(**data)
                    self.models[model.name] = model
                    
            logger.info(f"Loaded {len(self.models)} model configurations")
        except Exception as e:
            logger.error(f"Error loading models: {e}")
    
    def save_model(self, model: ModelConfig, format: str = "json"):
        """Save a model configuration"""
        try:
            filename = f"{model.name}.{format}"
            filepath = self.config_dir / filename
            
            data = asdict(model)
            # Convert enums to strings
            data['provider'] = model.provider.value
            data['model_type'] = model.model_type.value
            
            if format == "json":
                with open(filepath, 'w') as f:
                    json.dump(data, f, indent=2)
            elif format == "yaml":
                with open(filepath, 'w') as f:
                    yaml.dump(data, f, default_flow_style=False)
            
            self.models[model.name] = model
            logger.info(f"Saved model configuration: {model.name}")
            return True
        except Exception as e:
            logger.error(f"Error saving model {model.name}: {e}")
            return False
    
    def import_openai_models(self, api_key: str) -> List[ModelConfig]:
        """Import available OpenAI models"""
        models = []
        try:
            # Common OpenAI models
            openai_models = [
                {"name": "gpt-4", "model_id": "gpt-4", "context_window": 8192, "cost_per_token": 0.00003},
                {"name": "gpt-4-turbo", "model_id": "gpt-4-turbo-preview", "context_window": 128000, "cost_per_token": 0.00001},
                {"name": "gpt-3.5-turbo", "model_id": "gpt-3.5-turbo", "context_window": 4096, "cost_per_token": 0.0000015},
                {"name": "text-embedding-ada-002", "model_id": "text-embedding-ada-002", "model_type": ModelType.EMBEDDING, "cost_per_token": 0.0000001},
                {"name": "dall-e-3", "model_id": "dall-e-3", "model_type": ModelType.IMAGE, "cost_per_token": 0.04}
            ]
            
            for model_data in openai_models:
                model = ModelConfig(
                    name=model_data["name"],
                    provider=ModelProvider.OPENAI,
                    model_type=ModelType(model_data.get("model_type", "chat")),
                    model_id=model_data["model_id"],
                    api_key=api_key,
                    context_window=model_data.get("context_window", 4096),
                    cost_per_token=model_data.get("cost_per_token", 0.0),
                    capabilities=["text_generation", "conversation"]
                )
                models.append(model)
                self.save_model(model)
            
            logger.info(f"Imported {len(models)} OpenAI models")
        except Exception as e:
            logger.error(f"Error importing OpenAI models: {e}")
        
        return models
    
    def import_huggingface_model(self, model_id: str, model_name: Optional[str] = None) -> Optional[ModelConfig]:
        """Import a model from Hugging Face"""
        try:
            if not model_name:
                model_name = model_id.split("/")[-1]
            
            # Try to get model info from HF API
            url = f"https://huggingface.co/api/models/{model_id}"
            response = requests.get(url, timeout=10)
            
            model_info = {}
            if response.status_code == 200:
                model_info = response.json()
            
            # Determine model type based on tags
            model_type = ModelType.CHAT
            tags = model_info.get("tags", [])
            if "text-generation" in tags:
                model_type = ModelType.COMPLETION
            elif "text2text-generation" in tags:
                model_type = ModelType.CHAT
            elif "sentence-transformers" in tags:
                model_type = ModelType.EMBEDDING
            
            model = ModelConfig(
                name=model_name,
                provider=ModelProvider.HUGGINGFACE,
                model_type=model_type,
                model_id=model_id,
                context_window=model_info.get("context_length", 2048),
                capabilities=tags,
                metadata={
                    "downloads": model_info.get("downloads", 0),
                    "likes": model_info.get("likes", 0),
                    "library_name": model_info.get("library_name", "transformers")
                }
            )
            
            self.save_model(model)
            logger.info(f"Imported Hugging Face model: {model_name}")
            return model
            
        except Exception as e:
            logger.error(f"Error importing HF model {model_id}: {e}")
            return None
    
    def import_local_model(self, model_path: Union[str, Path], model_name: str, model_type: ModelType = ModelType.CHAT) -> Optional[ModelConfig]:
        """
        Import a local model.
        
        Args:
            model_path: The path to the local model file (can be a string or a Path object).
            model_name: The name to assign to the model.
            model_type: The type of the model.
            
        Returns:
            A ModelConfig object if successful, otherwise None.
        """
        try:
            # CORRECTION : Le type hint est maintenant Union[str, Path].
            # La ligne suivante assure que nous travaillons bien avec un objet Path à l'intérieur de la fonction.
            model_path_obj = Path(model_path)
            
            if not model_path_obj.exists():
                logger.error(f"Model path does not exist: {model_path_obj}")
                return None
            
            # Calculate model hash for verification
            model_hash = self._calculate_file_hash(model_path_obj)
            
            model = ModelConfig(
                name=model_name,
                provider=ModelProvider.LOCAL,
                model_type=model_type,
                model_id=str(model_path_obj.absolute()),
                context_window=2048,  # Default for local models
                capabilities=["local_inference"],
                metadata={
                    "file_size": model_path_obj.stat().st_size,
                    "file_hash": model_hash,
                    "file_type": model_path_obj.suffix
                }
            )
            
            self.save_model(model)
            logger.info(f"Imported local model: {model_name}")
            return model
            
        except Exception as e:
            logger.error(f"Error importing local model {model_path}: {e}")
            return None
        
    def create_custom_model(self, name: str, base_url: str, model_id: str, 
                          model_type: ModelType = ModelType.CHAT, **kwargs) -> ModelConfig:
        """Create a custom model configuration"""
        model = ModelConfig(
            name=name,
            provider=ModelProvider.CUSTOM,
            model_type=model_type,
            model_id=model_id,
            base_url=base_url,
            **kwargs
        )
        
        self.save_model(model)
        logger.info(f"Created custom model: {name}")
        return model
    
    def get_model(self, name: str) -> Optional[ModelConfig]:
        """Get a model configuration by name"""
        return self.models.get(name)
    
    def list_models(self, provider: Optional[ModelProvider] = None, 
                   model_type: Optional[ModelType] = None) -> List[ModelConfig]:
        """List models with optional filtering"""
        models = list(self.models.values())
        
        if provider:
            models = [m for m in models if m.provider == provider]
        
        if model_type:
            models = [m for m in models if m.model_type == model_type]
        
        return models
    
    def remove_model(self, name: str) -> bool:
        """Remove a model configuration"""
        try:
            if name in self.models:
                del self.models[name]
                
                # Remove config files
                for ext in ["json", "yaml"]:
                    config_file = self.config_dir / f"{name}.{ext}"
                    if config_file.exists():
                        config_file.unlink()
                
                logger.info(f"Removed model: {name}")
                return True
            else:
                logger.warning(f"Model not found: {name}")
                return False
        except Exception as e:
            logger.error(f"Error removing model {name}: {e}")
            return False
    
    def validate_model(self, model: ModelConfig) -> Dict[str, Any]:
        """Validate a model configuration"""
        validation_result = {
            "valid": True,
            "errors": [],
            "warnings": []
        }
        
        try:
            # Check required fields
            if not model.name:
                validation_result["errors"].append("Model name is required")
            
            if not model.model_id:
                validation_result["errors"].append("Model ID is required")
            
            # Check API key for cloud providers
            if model.provider in [ModelProvider.OPENAI, ModelProvider.ANTHROPIC, ModelProvider.GOOGLE]:
                if not model.api_key:
                    validation_result["warnings"].append("API key not set for cloud provider")
            
            # Check local model file exists
            if model.provider == ModelProvider.LOCAL:
                model_path = Path(model.model_id)
                if not model_path.exists():
                    validation_result["errors"].append(f"Local model file not found: {model.model_id}")
            
            # Check custom model base URL
            if model.provider == ModelProvider.CUSTOM:
                if not model.base_url:
                    validation_result["errors"].append("Base URL required for custom models")
            
            validation_result["valid"] = len(validation_result["errors"]) == 0
            
        except Exception as e:
            validation_result["errors"].append(f"Validation error: {e}")
            validation_result["valid"] = False
        
        return validation_result
    
    def export_models(self, output_file: str, format: str = "json") -> bool:
        """Export all model configurations"""
        try:
            models_data = []
            for model in self.models.values():
                data = asdict(model)
                data['provider'] = model.provider.value
                data['model_type'] = model.model_type.value
                models_data.append(data)
            
            output_path = Path(output_file)
            
            if format == "json":
                with open(output_path, 'w') as f:
                    json.dump(models_data, f, indent=2)
            elif format == "yaml":
                with open(output_path, 'w') as f:
                    yaml.dump(models_data, f, default_flow_style=False)
            
            logger.info(f"Exported {len(models_data)} models to {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting models: {e}")
            return False
    
    def import_models_from_file(self, input_file: str) -> int:
        """Import model configurations from file"""
        try:
            input_path = Path(input_file)
            if not input_path.exists():
                logger.error(f"Import file not found: {input_file}")
                return 0
            
            with open(input_path, 'r') as f:
                if input_path.suffix == '.json':
                    models_data = json.load(f)
                elif input_path.suffix in ['.yaml', '.yml']:
                    models_data = yaml.safe_load(f)
                else:
                    logger.error(f"Unsupported file format: {input_path.suffix}")
                    return 0
            
            imported_count = 0
            for model_data in models_data:
                try:
                    # Convert string enums back to enum objects
                    model_data['provider'] = ModelProvider(model_data['provider'])
                    model_data['model_type'] = ModelType(model_data['model_type'])
                    
                    model = ModelConfig(**model_data)
                    self.save_model(model)
                    imported_count += 1
                except Exception as e:
                    logger.error(f"Error importing model {model_data.get('name', 'unknown')}: {e}")
            
            logger.info(f"Imported {imported_count} models from {input_file}")
            return imported_count
            
        except Exception as e:
            logger.error(f"Error importing models from file: {e}")
            return 0
    
    def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA256 hash of a file"""
        hash_sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()
    
    def get_model_stats(self) -> Dict[str, Any]:
        """Get statistics about imported models"""
        stats = {
            "total_models": len(self.models),
            "by_provider": {},
            "by_type": {},
            "total_cost_estimate": 0.0
        }
        
        for model in self.models.values():
            # Count by provider
            provider = model.provider.value
            stats["by_provider"][provider] = stats["by_provider"].get(provider, 0) + 1
            
            # Count by type
            model_type = model.model_type.value
            stats["by_type"][model_type] = stats["by_type"].get(model_type, 0) + 1
            
            # Sum cost estimates
            stats["total_cost_estimate"] += model.cost_per_token
        
        return stats
