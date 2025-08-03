"""
Tests for Integrations Module
"""

import unittest
import tempfile
import shutil
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import requests

from integrations.file_importer import FileImporter
from integrations.model_importer import ModelImporter, ModelConfig, ModelProvider, ModelType
from integrations.git_integration import GitIntegration
from integrations.api_client import APIClient, APIEndpoint, HTTPMethod

class TestFileImporter(unittest.TestCase):
    """Test FileImporter functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.importer = FileImporter()
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
    
    def test_import_json_file(self):
        """Test importing JSON file"""
        # Create test JSON file
        test_data = {"name": "test", "value": 42}
        json_file = Path(self.temp_dir) / "test.json"
        
        with open(json_file, 'w') as f:
            json.dump(test_data, f)
        
        # Import the file
        result = self.importer.import_file(str(json_file))
        
        self.assertTrue(result["success"])
        self.assertEqual(result["data"], test_data)
        self.assertEqual(result["format"], "json")
    
    def test_import_csv_file(self):
        """Test importing CSV file"""
        # Create test CSV file
        csv_content = "name,age,city\nJohn,30,NYC\nJane,25,LA"
        csv_file = Path(self.temp_dir) / "test.csv"
        
        with open(csv_file, 'w') as f:
            f.write(csv_content)
        
        # Import the file
        result = self.importer.import_file(str(csv_file))
        
        self.assertTrue(result["success"])
        self.assertEqual(len(result["data"]), 2)
        self.assertEqual(result["data"][0]["name"], "John")
    
    def test_import_directory(self):
        """Test importing entire directory"""
        # Create test files
        (Path(self.temp_dir) / "file1.txt").write_text("Content 1")
        (Path(self.temp_dir) / "file2.txt").write_text("Content 2")
        
        # Import directory
        results = self.importer.import_directory(self.temp_dir, pattern="*.txt")
        
        self.assertEqual(len(results), 2)
        self.assertTrue(all(r["success"] for r in results))

class TestModelImporter(unittest.TestCase):
    """Test ModelImporter functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.importer = ModelImporter(config_dir=self.temp_dir)
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
    
    def test_create_model_config(self):
        """Test creating model configuration"""
        model = ModelConfig(
            name="test_model",
            provider=ModelProvider.OPENAI,
            model_type=ModelType.CHAT,
            model_id="gpt-3.5-turbo",
            api_key="test_key"
        )
        
        self.assertEqual(model.name, "test_model")
        self.assertEqual(model.provider, ModelProvider.OPENAI)
        self.assertEqual(model.model_type, ModelType.CHAT)
    
    def test_save_and_load_model(self):
        """Test saving and loading model configuration"""
        model = ModelConfig(
            name="save_test",
            provider=ModelProvider.OPENAI,
            model_type=ModelType.CHAT,
            model_id="gpt-4"
        )
        
        # Save model
        success = self.importer.save_model(model)
        self.assertTrue(success)
        
        # Load model
        loaded_model = self.importer.get_model("save_test")
        self.assertIsNotNone(loaded_model)
        self.assertEqual(loaded_model.name, "save_test")
        self.assertEqual(loaded_model.model_id, "gpt-4")
    
    def test_import_openai_models(self):
        """Test importing OpenAI models"""
        models = self.importer.import_openai_models("test_api_key")
        
        self.assertGreater(len(models), 0)
        self.assertTrue(any(m.name == "gpt-4" for m in models))
        self.assertTrue(all(m.provider == ModelProvider.OPENAI for m in models))
    
    @patch('integrations.model_importer.requests.get')
    def test_import_huggingface_model(self, mock_get):
        """Test importing Hugging Face model"""
        # Mock API response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "tags": ["text-generation"],
            "downloads": 1000,
            "likes": 50
        }
        mock_get.return_value = mock_response
        
        model = self.importer.import_huggingface_model("microsoft/DialoGPT-medium")
        
        self.assertIsNotNone(model)
        self.assertEqual(model.provider, ModelProvider.HUGGINGFACE)
        self.assertEqual(model.model_id, "microsoft/DialoGPT-medium")

class TestGitIntegration(unittest.TestCase):
    """Test GitIntegration functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.git = GitIntegration(repo_path=self.temp_dir)
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
    
    @patch('integrations.git_integration.subprocess.run')
    def test_init_repo(self, mock_run):
        """Test repository initialization"""
        # Mock successful git init
        mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
        
        success = self.git.init_repo()
        self.assertTrue(success)
    
    @patch('integrations.git_integration.subprocess.run')
    def test_get_status(self, mock_run):
        """Test getting git status"""
        # Mock git commands
        def mock_git_command(*args, **kwargs):
            command = args[0]
            if "branch" in command and "--show-current" in command:
                return Mock(returncode=0, stdout="main", stderr="")
            elif "status" in command and "--porcelain" in command:
                return Mock(returncode=0, stdout="M  file1.py\n?? file2.py", stderr="")
            elif "rev-list" in command:
                return Mock(returncode=0, stdout="1\t0", stderr="")
            return Mock(returncode=0, stdout="", stderr="")
        
        mock_run.side_effect = mock_git_command
        
        status = self.git.get_status()
        
        self.assertIsNotNone(status)
        self.assertEqual(status.branch, "main")
        self.assertIn("file1.py", status.modified_files)
        self.assertIn("file2.py", status.untracked_files)
    
    @patch('integrations.git_integration.subprocess.run')
    def test_commit_changes(self, mock_run):
        """Test committing changes"""
        # Mock successful commit
        mock_run.return_value = Mock(returncode=0, stdout="", stderr="")
        
        success = self.git.commit("Test commit message")
        self.assertTrue(success)

class TestAPIClient(unittest.TestCase):
    """Test APIClient functionality"""
    
    def setUp(self):
        self.client = APIClient(base_url="https://api.example.com")
    
    def test_register_endpoint(self):
        """Test endpoint registration"""
        endpoint = APIEndpoint(
            name="test_endpoint",
            url="/test",
            method=HTTPMethod.GET
        )
        
        self.client.register_endpoint(endpoint)
        
        self.assertIn("test_endpoint", self.client.endpoints)
        self.assertEqual(self.client.endpoints["test_endpoint"].url, "/test")
    
    @patch('integrations.api_client.requests.Session.request')
    def test_api_call(self, mock_request):
        """Test making API call"""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.ok = True
        mock_response.json.return_value = {"result": "success"}
        mock_response.headers = {"content-type": "application/json"}
        mock_request.return_value = mock_response
        
        # Register endpoint
        endpoint = APIEndpoint(
            name="test_api",
            url="/api/test",
            method=HTTPMethod.GET
        )
        self.client.register_endpoint(endpoint)
        
        # Make API call
        response = self.client.call_endpoint("test_api")
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["result"], "success")
        self.assertIsNone(response.error)
    
    def test_rate_limiting(self):
        """Test rate limiting functionality"""
        endpoint = APIEndpoint(
            name="rate_limited",
            url="/limited",
            method=HTTPMethod.GET,
            rate_limit=1  # 1 request per minute
        )
        self.client.register_endpoint(endpoint)
        
        # First request should succeed (in terms of rate limiting)
        self.assertTrue(self.client._check_rate_limit("rate_limited", endpoint))
        
        # Update rate limit counter
        self.client._update_rate_limit("rate_limited")
        
        # Second request should be rate limited
        self.assertFalse(self.client._check_rate_limit("rate_limited", endpoint))
    
    def test_cache_functionality(self):
        """Test response caching"""
        cache_key = self.client._get_cache_key("http://test.com", "GET", {"param": "value"})
        
        # Cache key should be consistent
        cache_key2 = self.client._get_cache_key("http://test.com", "GET", {"param": "value"})
        self.assertEqual(cache_key, cache_key2)
        
        # Different parameters should generate different keys
        cache_key3 = self.client._get_cache_key("http://test.com", "GET", {"param": "different"})
        self.assertNotEqual(cache_key, cache_key3)

if __name__ == '__main__':
    unittest.main()
