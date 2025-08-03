"""
Tests for Core Module
"""

import unittest
import tempfile
import shutil
from pathlib import Path
import json
import sqlite3
from datetime import datetime

from core.project_manager import ProjectManager
from core.context_manager import ContextManager
from core.memory_system import MemorySystem
from core.diff_engine import DiffEngine
from core.cache_manager import CacheManager
from core.database_manager import DatabaseManager
from core.models import Project, Agent, Task

class TestProjectManager(unittest.TestCase):
    """Test ProjectManager functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.project_manager = ProjectManager(base_path=self.temp_dir)
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
    
    def test_create_project(self):
        """Test project creation"""
        project = self.project_manager.create_project(
            name="test_project",
            description="Test project description",
            project_type="web_app"
        )
        
        self.assertIsNotNone(project)
        self.assertEqual(project.name, "test_project")
        self.assertEqual(project.description, "Test project description")
        self.assertEqual(project.project_type, "web_app")
        
        # Check if project directory was created
        project_path = Path(self.temp_dir) / "test_project"
        self.assertTrue(project_path.exists())
    
    def test_load_project(self):
        """Test project loading"""
        # Create a project first
        original_project = self.project_manager.create_project(
            name="load_test",
            description="Load test project"
        )
        
        # Load the project
        loaded_project = self.project_manager.load_project("load_test")
        
        self.assertIsNotNone(loaded_project)
        self.assertEqual(loaded_project.name, original_project.name)
        self.assertEqual(loaded_project.description, original_project.description)
    
    def test_list_projects(self):
        """Test listing projects"""
        # Create multiple projects
        self.project_manager.create_project("project1", "Description 1")
        self.project_manager.create_project("project2", "Description 2")
        self.project_manager.create_project("project3", "Description 3")
        
        projects = self.project_manager.list_projects()
        
        self.assertEqual(len(projects), 3)
        project_names = [p.name for p in projects]
        self.assertIn("project1", project_names)
        self.assertIn("project2", project_names)
        self.assertIn("project3", project_names)
    
    def test_delete_project(self):
        """Test project deletion"""
        # Create a project
        self.project_manager.create_project("delete_test", "Delete test project")
        
        # Verify it exists
        self.assertIsNotNone(self.project_manager.load_project("delete_test"))
        
        # Delete it
        success = self.project_manager.delete_project("delete_test")
        self.assertTrue(success)
        
        # Verify it's gone
        self.assertIsNone(self.project_manager.load_project("delete_test"))

class TestContextManager(unittest.TestCase):
    """Test ContextManager functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.context_manager = ContextManager(project_path=self.temp_dir)
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
    
    def test_add_file_context(self):
        """Test adding file context"""
        # Create a test file
        test_file = Path(self.temp_dir) / "test.py"
        test_file.write_text("def hello():\n    return 'Hello World'")
        
        # Add file context
        context = self.context_manager.add_file_context(str(test_file))
        
        self.assertIsNotNone(context)
        self.assertEqual(context.file_path, str(test_file))
        self.assertIn("hello", context.content)
    
    def test_get_project_context(self):
        """Test getting project context"""
        # Create some test files
        (Path(self.temp_dir) / "main.py").write_text("print('main')")
        (Path(self.temp_dir) / "utils.py").write_text("def util(): pass")
        
        # Get project context
        context = self.context_manager.get_project_context()
        
        self.assertIsNotNone(context)
        self.assertGreater(len(context.files), 0)

class TestMemorySystem(unittest.TestCase):
    """Test MemorySystem functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.memory_system = MemorySystem(storage_path=self.temp_dir)
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
    
    def test_store_memory(self):
        """Test storing memory"""
        memory_id = self.memory_system.store_memory(
            content="Test memory content",
            memory_type="conversation",
            metadata={"agent": "test_agent"}
        )
        
        self.assertIsNotNone(memory_id)
        
        # Retrieve the memory
        memory = self.memory_system.get_memory(memory_id)
        self.assertIsNotNone(memory)
        self.assertEqual(memory.content, "Test memory content")
    
    def test_search_memories(self):
        """Test searching memories"""
        # Store multiple memories
        self.memory_system.store_memory("Python programming", "knowledge")
        self.memory_system.store_memory("JavaScript development", "knowledge")
        self.memory_system.store_memory("Python testing", "knowledge")
        
        # Search for Python-related memories
        results = self.memory_system.search_memories("Python")
        
        self.assertGreater(len(results), 0)
        self.assertTrue(any("Python" in r.content for r in results))

class TestDiffEngine(unittest.TestCase):
    """Test DiffEngine functionality"""
    
    def setUp(self):
        self.diff_engine = DiffEngine()
    
    def test_text_diff(self):
        """Test text difference calculation"""
        text1 = "Hello World\nThis is line 2"
        text2 = "Hello Universe\nThis is line 2\nNew line 3"
        
        diff = self.diff_engine.calculate_diff(text1, text2)
        
        self.assertIsNotNone(diff)
        self.assertIn("World", diff.removed_lines[0])
        self.assertIn("Universe", diff.added_lines[0])
    
    def test_file_diff(self):
        """Test file difference calculation"""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f1:
            f1.write("Original content\nLine 2")
            file1_path = f1.name
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f2:
            f2.write("Modified content\nLine 2\nLine 3")
            file2_path = f2.name
        
        try:
            diff = self.diff_engine.calculate_file_diff(file1_path, file2_path)
            
            self.assertIsNotNone(diff)
            self.assertGreater(len(diff.changes), 0)
        finally:
            Path(file1_path).unlink()
            Path(file2_path).unlink()

class TestCacheManager(unittest.TestCase):
    """Test CacheManager functionality"""
    
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.cache_manager = CacheManager(cache_dir=self.temp_dir)
    
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
    
    def test_cache_operations(self):
        """Test basic cache operations"""
        # Store data in cache
        test_data = {"key": "value", "number": 42}
        self.cache_manager.set("test_key", test_data)
        
        # Retrieve data from cache
        cached_data = self.cache_manager.get("test_key")
        
        self.assertEqual(cached_data, test_data)
    
    def test_cache_expiration(self):
        """Test cache expiration"""
        import time
        
        # Store data with short TTL
        self.cache_manager.set("expire_test", "data", ttl=1)
        
        # Should be available immediately
        self.assertEqual(self.cache_manager.get("expire_test"), "data")
        
        # Wait for expiration
        time.sleep(2)
        
        # Should be None after expiration
        self.assertIsNone(self.cache_manager.get("expire_test"))

if __name__ == '__main__':
    unittest.main()
