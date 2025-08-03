"""
Tests for Agents Module
"""

import unittest
import tempfile
import shutil
from unittest.mock import Mock, patch
import json

from agents.base_agent import BaseAgent
from agents.factory import AgentFactory
from agents.registry import AgentRegistry
from agents.specialized.developer_agent import DeveloperAgent
from agents.specialized.architect_agent import ArchitectAgent

class TestBaseAgent(unittest.TestCase):
    """Test BaseAgent functionality"""
    
    def setUp(self):
        self.agent = BaseAgent(
            agent_id="test_agent",
            name="Test Agent",
            role="tester",
            capabilities=["testing", "validation"]
        )
    
    def test_agent_initialization(self):
        """Test agent initialization"""
        self.assertEqual(self.agent.agent_id, "test_agent")
        self.assertEqual(self.agent.name, "Test Agent")
        self.assertEqual(self.agent.role, "tester")
        self.assertIn("testing", self.agent.capabilities)
    
    def test_agent_state_management(self):
        """Test agent state management"""
        # Test initial state
        self.assertEqual(self.agent.status, "idle")
        
        # Test state changes
        self.agent.set_status("working")
        self.assertEqual(self.agent.status, "working")
        
        self.agent.set_status("idle")
        self.assertEqual(self.agent.status, "idle")
    
    @patch('agents.base_agent.requests.post')
    def test_process_task(self, mock_post):
        """Test task processing"""
        # Mock API response
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Task completed successfully"}}]
        }
        mock_response.status_code = 200
        mock_post.return_value = mock_response
        
        # Process a test task
        task = {
            "id": "task_1",
            "type": "analysis",
            "description": "Analyze test code",
            "context": {"file": "test.py"}
        }
        
        result = self.agent.process_task(task)
        
        self.assertIsNotNone(result)
        self.assertEqual(result["status"], "completed")

class TestAgentFactory(unittest.TestCase):
    """Test AgentFactory functionality"""
    
    def setUp(self):
        self.factory = AgentFactory()
    
    def test_create_developer_agent(self):
        """Test creating developer agent"""
        agent = self.factory.create_agent(
            agent_type="developer",
            agent_id="dev_1",
            name="Developer Agent",
            config={"language": "python"}
        )
        
        self.assertIsInstance(agent, DeveloperAgent)
        self.assertEqual(agent.agent_id, "dev_1")
        self.assertEqual(agent.name, "Developer Agent")
    
    def test_create_architect_agent(self):
        """Test creating architect agent"""
        agent = self.factory.create_agent(
            agent_type="architect",
            agent_id="arch_1",
            name="Architect Agent",
            config={"focus": "system_design"}
        )
        
        self.assertIsInstance(agent, ArchitectAgent)
        self.assertEqual(agent.agent_id, "arch_1")
        self.assertEqual(agent.name, "Architect Agent")
    
    def test_invalid_agent_type(self):
        """Test creating invalid agent type"""
        with self.assertRaises(ValueError):
            self.factory.create_agent(
                agent_type="invalid_type",
                agent_id="invalid_1",
                name="Invalid Agent"
            )

class TestAgentRegistry(unittest.TestCase):
    """Test AgentRegistry functionality"""
    
    def setUp(self):
        self.registry = AgentRegistry()
        self.factory = AgentFactory()
    
    def test_register_agent(self):
        """Test agent registration"""
        agent = self.factory.create_agent(
            agent_type="developer",
            agent_id="dev_test",
            name="Test Developer"
        )
        
        self.registry.register_agent(agent)
        
        # Verify agent is registered
        registered_agent = self.registry.get_agent("dev_test")
        self.assertIsNotNone(registered_agent)
        self.assertEqual(registered_agent.agent_id, "dev_test")
    
    def test_list_agents(self):
        """Test listing agents"""
        # Register multiple agents
        dev_agent = self.factory.create_agent("developer", "dev_1", "Dev 1")
        arch_agent = self.factory.create_agent("architect", "arch_1", "Arch 1")
        
        self.registry.register_agent(dev_agent)
        self.registry.register_agent(arch_agent)
        
        # List all agents
        agents = self.registry.list_agents()
        self.assertEqual(len(agents), 2)
        
        # List by role
        dev_agents = self.registry.list_agents(role="developer")
        self.assertEqual(len(dev_agents), 1)
        self.assertEqual(dev_agents[0].role, "developer")
    
    def test_unregister_agent(self):
        """Test agent unregistration"""
        agent = self.factory.create_agent("developer", "temp_dev", "Temp Dev")
        self.registry.register_agent(agent)
        
        # Verify agent exists
        self.assertIsNotNone(self.registry.get_agent("temp_dev"))
        
        # Unregister agent
        success = self.registry.unregister_agent("temp_dev")
        self.assertTrue(success)
        
        # Verify agent is gone
        self.assertIsNone(self.registry.get_agent("temp_dev"))

class TestSpecializedAgents(unittest.TestCase):
    """Test specialized agent implementations"""
    
    def setUp(self):
        self.factory = AgentFactory()
    
    def test_developer_agent_capabilities(self):
        """Test developer agent specific capabilities"""
        agent = self.factory.create_agent(
            agent_type="developer",
            agent_id="dev_test",
            name="Test Developer",
            config={"language": "python", "frameworks": ["flask", "django"]}
        )
        
        self.assertIn("code_generation", agent.capabilities)
        self.assertIn("code_review", agent.capabilities)
        self.assertIn("debugging", agent.capabilities)
    
    def test_architect_agent_capabilities(self):
        """Test architect agent specific capabilities"""
        agent = self.factory.create_agent(
            agent_type="architect",
            agent_id="arch_test",
            name="Test Architect",
            config={"focus": "microservices"}
        )
        
        self.assertIn("system_design", agent.capabilities)
        self.assertIn("architecture_review", agent.capabilities)
        self.assertIn("technology_selection", agent.capabilities)
    
    @patch('agents.specialized.developer_agent.requests.post')
    def test_developer_code_generation(self, mock_post):
        """Test developer agent code generation"""
        # Mock API response
        mock_response = Mock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "def hello():\n    return 'Hello World'"}}]
        }
        mock_response.status_code = 200
        mock_post.return_value = mock_response
        
        agent = self.factory.create_agent("developer", "dev_gen", "Code Generator")
        
        task = {
            "type": "code_generation",
            "description": "Create a hello world function",
            "language": "python"
        }
        
        result = agent.process_task(task)
        
        self.assertIsNotNone(result)
        self.assertIn("def hello", result.get("generated_code", ""))

if __name__ == '__main__':
    unittest.main()
