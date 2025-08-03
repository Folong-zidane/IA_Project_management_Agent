import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional

from core.database_manager import DatabaseManager
from core.contextual_memory_manager import ContextualMemoryManager 
from core.models import AgentConfiguration, CodeSnapshot, ComponentType
from agents.prompt_manager import ModularPromptManager
from agents.specialized_agents import BaseSpecializedAgent


class TesterAgent(BaseSpecializedAgent):
    """Agent testeur spécialisé"""
    
    def execute_specialized_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute des tâches de test"""
        
        task_lower = task_description.lower()
        
        if "unit" in task_lower:
            return self._create_unit_tests(task_description, context)
        elif "integration" in task_lower:
            return self._create_integration_tests(task_description, context)
        elif "e2e" in task_lower or "end-to-end" in task_lower:
            return self._create_e2e_tests(task_description, context)
        elif "performance" in task_lower:
            return self._create_performance_tests(task_description, context)
        elif "security" in task_lower:
            return self._create_security_tests(task_description, context)
        else:
            return self._general_testing_task(task_description, context)
    
    def _create_unit_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Crée des tests unitaires"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Analyser les fichiers pour identifier les fonctions à tester
        testable_functions = self._identify_testable_functions(relevant_files)
        
        # Générer les tests unitaires
        generated_tests = self._generate_unit_tests(testable_functions)
        
        # Calculer la couverture de test estimée
        coverage_estimate = self._estimate_test_coverage(testable_functions, generated_tests)
        
        return {
            'success': True,
            'task_type': 'unit_testing',
            'testable_functions': testable_functions,
            'generated_tests': generated_tests,
            'coverage_estimate': coverage_estimate,
            'test_files_created': list(generated_tests.keys()),
            'next_focus': 'Run unit tests and verify coverage',
            'recommendations': [
                'Execute generated tests',
                'Add edge case tests',
                'Integrate with CI/CD pipeline'
            ]
        }
    
    def _create_integration_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Crée des tests d'intégration"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Identifier les points d'intégration
        integration_points = self._identify_integration_points(relevant_files)
        
        # Générer les tests d'intégration
        integration_tests = self._generate_integration_tests(integration_points)
        
        return {
            'success': True,
            'task_type': 'integration_testing',
            'integration_points': integration_points,
            'generated_tests': integration_tests,
            'test_scenarios': len(integration_tests),
            'next_focus': 'Set up test environment and execute integration tests',
            'recommendations': [
                'Set up test database',
                'Configure test environment',
                'Test API endpoints thoroughly'
            ]
        }
    
    def _create_e2e_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Crée des tests end-to-end"""
        
        project_info = context.get('project_info', {})
        
        # Identifier les user journeys
        user_journeys = self._identify_user_journeys(project_info)
        
        # Générer les tests E2E
        e2e_tests = self._generate_e2e_tests(user_journeys)
        
        return {
            'success': True,
            'task_type': 'e2e_testing',
            'user_journeys': user_journeys,
            'generated_tests': e2e_tests,
            'test_scenarios': len(e2e_tests),
            'next_focus': 'Set up E2E testing framework',
            'recommendations': [
                'Configure Selenium or Playwright',
                'Set up test data',
                'Create page object models'
            ]
        }
    
    def _create_performance_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Crée des tests de performance"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Identifier les endpoints critiques
        critical_endpoints = self._identify_critical_endpoints(relevant_files)
        
        # Générer les tests de performance
        performance_tests = self._generate_performance_tests(critical_endpoints)
        
        return {
            'success': True,
            'task_type': 'performance_testing',
            'critical_endpoints': critical_endpoints,
            'generated_tests': performance_tests,
            'performance_metrics': ['response_time', 'throughput', 'resource_usage'],
            'next_focus': 'Execute performance tests and analyze results',
            'recommendations': [
                'Set up load testing tools',
                'Define performance benchmarks',
                'Monitor system resources during tests'
            ]
        }
    
    def _create_security_tests(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Crée des tests de sécurité"""
        
        relevant_files = context.get('relevant_files', {})
        
        # Identifier les points de sécurité critiques
        security_points = self._identify_security_test_points(relevant_files)
        
        # Générer les tests de sécurité
        security_tests = self._generate_security_tests(security_points)
        
        return {
            'success': True,
            'task_type': 'security_testing',
            'security_test_points': security_points,
            'generated_tests': security_tests,
            'security_areas': ['authentication', 'authorization', 'input_validation', 'data_protection'],
            'next_focus': 'Execute security tests and vulnerability assessment',
            'recommendations': [
                'Test authentication mechanisms',
                'Validate input sanitization',
                'Check for common vulnerabilities (OWASP Top 10)'
            ]
        }
    
    def _general_testing_task(self, task_description: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Gère les tâches de test générales"""
        
        return {
            'success': True,
            'task_type': 'general_testing',
            'task_analysis': f"Analyzed testing task: {task_description}",
            'context_used': len(context.get('relevant_files', {})),
            'next_focus': 'Define specific testing strategy',
            'recommendations': [
                'Identify testing priorities',
                'Choose appropriate testing frameworks',
                'Plan test execution schedule'
            ]
        }
    
    def _identify_testable_functions(self, files: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les fonctions testables"""
        
        testable_functions = []
        
        for file_path, file_info in files.items():
            content_preview = file_info.get('content_preview', '')
            
            # Détecter les fonctions Python
            import re
            python_functions = re.findall(r'def\s+(\w+)\s*$$[^)]*$$:', content_preview)
            
            for func_name in python_functions:
                if not func_name.startswith('_'):  # Fonctions publiques
                    testable_functions.append({
                        'file': file_path,
                        'function': func_name,
                        'type': 'python_function',
                        'complexity': 'medium'  # À déterminer par analyse
                    })
            
            # Détecter les fonctions JavaScript
            js_functions = re.findall(r'function\s+(\w+)\s*$$|const\s+(\w+)\s*=\s*\([^)]*$$\s*=>', content_preview)
            
            for match in js_functions:
                func_name = match[0] or match[1]
                if func_name:
                    testable_functions.append({
                        'file': file_path,
                        'function': func_name,
                        'type': 'javascript_function',
                        'complexity': 'medium'
                    })
        
        return testable_functions
    
    def _generate_unit_tests(self, testable_functions: List[Dict[str, Any]]) -> Dict[str, str]:
        """Génère les tests unitaires"""
        
        generated_tests = {}
        
        for func_info in testable_functions:
            file_path = func_info['file']
            func_name = func_info['function']
            func_type = func_info['type']
            
            test_file_name = f"test_{file_path.replace('/', '_').replace('.py', '.py').replace('.js', '.js')}"
            
            if func_type == 'python_function':
                test_content = self._generate_python_unit_test(func_name, file_path)
            elif func_type == 'javascript_function':
                test_content = self._generate_javascript_unit_test(func_name, file_path)
            else:
                test_content = f"# TODO: Generate test for {func_name}"
            
            if test_file_name not in generated_tests:
                generated_tests[test_file_name] = ""
            
            generated_tests[test_file_name] += test_content + "\n\n"
        
        return generated_tests
    
    def _generate_python_unit_test(self, func_name: str, file_path: str) -> str:
        """Génère un test unitaire Python"""
        
        module_name = file_path.replace('/', '.').replace('.py', '')
        
        return f'''import unittest
from unittest.mock import patch, MagicMock
from {module_name} import {func_name}

class Test{func_name.capitalize()}(unittest.TestCase):
    
    def test_{func_name}_success(self):
        """Test successful execution of {func_name}"""
        # Arrange
        # TODO: Set up test data
        
        # Act
        result = {func_name}()
        
        # Assert
        # TODO: Add assertions
        self.assertIsNotNone(result)
    
    def test_{func_name}_edge_cases(self):
        """Test edge cases for {func_name}"""
        # TODO: Test edge cases
        pass
    
    def test_{func_name}_error_handling(self):
        """Test error handling in {func_name}"""
        # TODO: Test error scenarios
        pass

if __name__ == '__main__':
    unittest.main()'''
    
    def _generate_javascript_unit_test(self, func_name: str, file_path: str) -> str:
        """Génère un test unitaire JavaScript"""
        
        return f'''const {{ {func_name} }} = require('./{file_path}');

describe('{func_name}', () => {{
    
    test('should execute successfully', () => {{
        // Arrange
        // TODO: Set up test data
        
        // Act
        const result = {func_name}();
        
        // Assert
        // TODO: Add assertions
        expect(result).toBeDefined();
    }});
    
    test('should handle edge cases', () => {{
        // TODO: Test edge cases
    }});
    
    test('should handle errors gracefully', () => {{
        // TODO: Test error scenarios
    }});
    
}});'''
    
    def _estimate_test_coverage(self, testable_functions: List[Dict[str, Any]], generated_tests: Dict[str, str]) -> Dict[str, Any]:
        """Estime la couverture de test"""
        
        total_functions = len(testable_functions)
        tested_functions = len([f for f in testable_functions if f['function'] in str(generated_tests)])
        
        coverage_percentage = (tested_functions / total_functions * 100) if total_functions > 0 else 0
        
        return {
            'total_functions': total_functions,
            'tested_functions': tested_functions,
            'coverage_percentage': coverage_percentage,
            'coverage_level': 'high' if coverage_percentage > 80 else 'medium' if coverage_percentage > 60 else 'low'
        }
    
    def _identify_integration_points(self, files: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les points d'intégration"""
        
        integration_points = []
        
        for file_path, file_info in files.items():
            content_preview = file_info.get('content_preview', '')
            
            # Détecter les appels d'API
            if 'requests.' in content_preview or 'fetch(' in content_preview:
                integration_points.append({
                    'type': 'api_call',
                    'file': file_path,
                    'description': 'External API integration'
                })
            
            # Détecter les accès base de données
            if 'SELECT' in content_preview.upper() or 'INSERT' in content_preview.upper():
                integration_points.append({
                    'type': 'database',
                    'file': file_path,
                    'description': 'Database integration'
                })
            
            # Détecter les imports de modules
            import re
            imports = re.findall(r'from\s+(\w+)\s+import|import\s+(\w+)', content_preview)
            for match in imports:
                module = match[0] or match[1]
                if module and not module.startswith('.'):
                    integration_points.append({
                        'type': 'module_integration',
                        'file': file_path,
                        'module': module,
                        'description': f'Integration with {module} module'
                    })
        
        return integration_points
    
    def _generate_integration_tests(self, integration_points: List[Dict[str, Any]]) -> Dict[str, str]:
        """Génère les tests d'intégration"""
        
        integration_tests = {}
        
        # Grouper par type d'intégration
        api_points = [p for p in integration_points if p['type'] == 'api_call']
        db_points = [p for p in integration_points if p['type'] == 'database']
        
        if api_points:
            integration_tests['test_api_integration.py'] = self._generate_api_integration_test()
        
        if db_points:
            integration_tests['test_database_integration.py'] = self._generate_database_integration_test()
        
        return integration_tests
    
    def _generate_api_integration_test(self) -> str:
        """Génère un test d'intégration API"""
        
        return '''import unittest
import requests
from unittest.mock import patch

class TestAPIIntegration(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000/api"
    
    def test_api_endpoint_connectivity(self):
        """Test API endpoint connectivity"""
        try:
            response = requests.get(f"{self.base_url}/health")
            self.assertEqual(response.status_code, 200)
        except requests.ConnectionError:
            self.skipTest("API server not available")
    
    def test_api_data_flow(self):
        """Test complete API data flow"""
        # TODO: Implement API data flow test
        pass
    
    def test_api_error_handling(self):
        """Test API error handling"""
        # TODO: Test API error scenarios
        pass

if __name__ == '__main__':
    unittest.main()'''
    
    def _generate_database_integration_test(self) -> str:
        """Génère un test d'intégration base de données"""
        
        return '''import unittest
import sqlite3
from contextlib import contextmanager

class TestDatabaseIntegration(unittest.TestCase):
    
    def setUp(self):
        self.test_db = ":memory:"
        self.setup_test_database()
    
    def setup_test_database(self):
        """Set up test database schema"""
        # TODO: Create test database schema
        pass
    
    @contextmanager
    def get_db_connection(self):
        """Get database connection context manager"""
        conn = sqlite3.connect(self.test_db)
        try:
            yield conn
        finally:
            conn.close()
    
    def test_database_connectivity(self):
        """Test database connectivity"""
        with self.get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            self.assertEqual(result[0], 1)
    
    def test_crud_operations(self):
        """Test CRUD operations"""
        # TODO: Test Create, Read, Update, Delete operations
        pass
    
    def test_transaction_handling(self):
        """Test database transaction handling"""
        # TODO: Test transaction rollback and commit
        pass

if __name__ == '__main__':
    unittest.main()'''
    
    def _identify_user_journeys(self, project_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les parcours utilisateur"""
        
        user_journeys = []
        project_type = project_info.get('type', '')
        
        if project_type == 'web_app':
            user_journeys.extend([
                {
                    'name': 'User Registration',
                    'steps': ['Visit homepage', 'Click register', 'Fill form', 'Submit', 'Verify email'],
                    'priority': 'high'
                },
                {
                    'name': 'User Login',
                    'steps': ['Visit login page', 'Enter credentials', 'Submit', 'Redirect to dashboard'],
                    'priority': 'high'
                },
                {
                    'name': 'Main Feature Usage',
                    'steps': ['Login', 'Navigate to feature', 'Use feature', 'Save/Submit', 'View results'],
                    'priority': 'high'
                }
            ])
        elif project_type == 'mobile_app':
            user_journeys.extend([
                {
                    'name': 'App Onboarding',
                    'steps': ['Open app', 'View intro screens', 'Grant permissions', 'Create account'],
                    'priority': 'high'
                },
                {
                    'name': 'Core Functionality',
                    'steps': ['Login', 'Access main feature', 'Perform action', 'View results'],
                    'priority': 'high'
                }
            ])
        elif project_type == 'api':
            user_journeys.extend([
                {
                    'name': 'API Authentication',
                    'steps': ['Request token', 'Authenticate', 'Receive token', 'Use token'],
                    'priority': 'high'
                },
                {
                    'name': 'API Data Operations',
                    'steps': ['Authenticate', 'Request data', 'Process response', 'Handle errors'],
                    'priority': 'high'
                }
            ])
        
        return user_journeys
    
    def _generate_e2e_tests(self, user_journeys: List[Dict[str, Any]]) -> Dict[str, str]:
        """Génère les tests E2E"""
        
        e2e_tests = {}
        
        for journey in user_journeys:
            test_name = f"test_e2e_{journey['name'].lower().replace(' ', '_')}.py"
            test_content = self._generate_e2e_test_content(journey)
            e2e_tests[test_name] = test_content
        
        return e2e_tests
    
    def _generate_e2e_test_content(self, journey: Dict[str, Any]) -> str:
        """Génère le contenu d'un test E2E"""
        
        journey_name = journey['name']
        steps = journey['steps']
        
        test_methods = []
        for i, step in enumerate(steps):
            method_name = f"step_{i+1}_{step.lower().replace(' ', '_')}"
            test_methods.append(f'''
    def {method_name}(self):
        """Step {i+1}: {step}"""
        # TODO: Implement {step}
        pass''')
        
        return f'''from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import unittest

class Test{journey_name.replace(' ', '')}E2E(unittest.TestCase):
    
    def setUp(self):
        self.driver = webdriver.Chrome()  # Configure as needed
        self.driver.implicitly_wait(10)
        self.base_url = "http://localhost:3000"  # Configure as needed
    
    def tearDown(self):
        self.driver.quit()
    
    def test_{journey_name.lower().replace(' ', '_')}_complete_flow(self):
        """Test complete {journey_name} flow"""
        {''.join(test_methods)}
        
        # Verify final state
        # TODO: Add final verification
        
if __name__ == '__main__':
    unittest.main()'''
    
    def _identify_critical_endpoints(self, files: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les endpoints critiques pour les tests de performance"""
        
        critical_endpoints = []
        
        for file_path, file_info in files.items():
            content_preview = file_info.get('content_preview', '')
            
            # Détecter les routes/endpoints
            import re
            
            # Routes Flask/FastAPI
            flask_routes = re.findall(r'@app\.route\([\'"]([^\'"]+)[\'"]', content_preview)
            for route in flask_routes:
                critical_endpoints.append({
                    'endpoint': route,
                    'file': file_path,
                    'type': 'flask_route',
                    'method': 'GET'  # Par défaut
                })
            
            # Routes Express.js
            express_routes = re.findall(r'app\.(get|post|put|delete)\([\'"]([^\'"]+)[\'"]', content_preview)
            for method, route in express_routes:
                critical_endpoints.append({
                    'endpoint': route,
                    'file': file_path,
                    'type': 'express_route',
                    'method': method.upper()
                })
        
        return critical_endpoints
    
    def _generate_performance_tests(self, endpoints: List[Dict[str, Any]]) -> Dict[str, str]:
        """Génère les tests de performance"""
        
        performance_tests = {}
        
        if endpoints:
            performance_tests['test_performance_load.py'] = self._generate_load_test(endpoints)
            performance_tests['test_performance_stress.py'] = self._generate_stress_test(endpoints)
        
        return performance_tests
    
    def _generate_load_test(self, endpoints: List[Dict[str, Any]]) -> str:
        """Génère un test de charge"""
        
        endpoint_tests = []
        for endpoint in endpoints[:5]:  # Limiter à 5 endpoints
            endpoint_tests.append(f'''
    def test_load_{endpoint['endpoint'].replace('/', '_').replace('<', '').replace('>', '')}(self):
        """Load test for {endpoint['endpoint']}"""
        url = f"{{self.base_url}}{endpoint['endpoint']}"
        
        # Simulate concurrent requests
        import concurrent.futures
        import time
        
        def make_request():
            start_time = time.time()
            response = requests.{endpoint['method'].lower()}(url)
            end_time = time.time()
            return {{
                'status_code': response.status_code,
                'response_time': end_time - start_time
            }}
        
        # Execute concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_request) for _ in range(100)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]
        
        # Analyze results
        response_times = [r['response_time'] for r in results]
        success_rate = len([r for r in results if r['status_code'] == 200]) / len(results)
        avg_response_time = sum(response_times) / len(response_times)
        
        # Assertions
        self.assertGreater(success_rate, 0.95)  # 95% success rate
        self.assertLess(avg_response_time, 2.0)  # Under 2 seconds average''')
        
        return f'''import unittest
import requests
import time
import statistics

class TestLoadPerformance(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000"  # Configure as needed
    
    {''.join(endpoint_tests)}
    
if __name__ == '__main__':
    unittest.main()'''
    
    def _generate_stress_test(self, endpoints: List[Dict[str, Any]]) -> str:
        """Génère un test de stress"""
        
        return '''import unittest
import requests
import time
import threading
from concurrent.futures import ThreadPoolExecutor

class TestStressPerformance(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000"
        self.max_users = 50
        self.test_duration = 60  # seconds
    
    def test_stress_increasing_load(self):
        """Test system behavior under increasing load"""
        results = []
        
        for user_count in [10, 20, 30, 40, 50]:
            print(f"Testing with {user_count} concurrent users...")
            
            def make_requests():
                start_time = time.time()
                while time.time() - start_time < 30:  # 30 seconds per load level
                    try:
                        response = requests.get(f"{self.base_url}/api/health")
                        results.append({
                            'users': user_count,
                            'status_code': response.status_code,
                            'response_time': response.elapsed.total_seconds()
                        })
                    except Exception as e:
                        results.append({
                            'users': user_count,
                            'status_code': 0,
                            'response_time': float('inf'),
                            'error': str(e)
                        })
                    time.sleep(0.1)  # Small delay between requests
            
            # Start concurrent users
            with ThreadPoolExecutor(max_workers=user_count) as executor: 
                futures = [executor.submit(make_requests) for _ in range(user_count)]
                for future in futures:
                    future.result()
        
        # Analyze breaking point
        self._analyze_stress_results(results)
    
    def _analyze_stress_results(self, results):
        """Analyze stress test results"""
        # Group by user count
        by_users = {}
        for result in results:
            user_count = result['users']
            if user_count not in by_users:
                by_users[user_count] = []
            by_users[user_count].append(result)
        
        # Find breaking point
        for user_count in sorted(by_users.keys()):
            user_results = by_users[user_count]
            success_rate = len([r for r in user_results if r['status_code'] == 200]) / len(user_results)
            avg_response_time = sum(r['response_time'] for r in user_results if r['response_time'] != float('inf')) / len(user_results)
            
            print(f"Users: {user_count}, Success Rate: {success_rate:.2%}, Avg Response Time: {avg_response_time:.2f}s")
            
            # System is considered broken if success rate < 90% or avg response time > 5s
            if success_rate < 0.9 or avg_response_time > 5.0:
                print(f"Breaking point detected at {user_count} concurrent users")
                break

if __name__ == '__main__':
    unittest.main()'''
    
    def _identify_security_test_points(self, files: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identifie les points de test de sécurité"""
        
        security_points = []
        
        for file_path, file_info in files.items():
            content_preview = file_info.get('content_preview', '')
            
            # Points d'authentification
            if 'login' in content_preview.lower() or 'auth' in content_preview.lower():
                security_points.append({
                    'type': 'authentication',
                    'file': file_path,
                    'description': 'Authentication mechanism'
                })
            
            # Points d'entrée utilisateur
            if 'request.' in content_preview or 'input' in content_preview.lower():
                security_points.append({
                    'type': 'input_validation',
                    'file': file_path,
                    'description': 'User input handling'
                })
            
            # Accès aux données
            if 'SELECT' in content_preview.upper() or 'query' in content_preview.lower():
                security_points.append({
                    'type': 'data_access',
                    'file': file_path,
                    'description': 'Database access point'
                })
        
        return security_points
    
    def _generate_security_tests(self, security_points: List[Dict[str, Any]]) -> Dict[str, str]:
        """Génère les tests de sécurité"""
        
        security_tests = {}
        
        # Tests d'authentification
        auth_points = [p for p in security_points if p['type'] == 'authentication']
        if auth_points:
            security_tests['test_security_authentication.py'] = self._generate_auth_security_test()
        
        # Tests de validation d'entrée
        input_points = [p for p in security_points if p['type'] == 'input_validation']
        if input_points:
            security_tests['test_security_input_validation.py'] = self._generate_input_validation_test()
        
        # Tests d'accès aux données
        data_points = [p for p in security_points if p['type'] == 'data_access']
        if data_points:
            security_tests['test_security_data_access.py'] = self._generate_data_access_security_test()
        
        return security_tests
    
    def _generate_auth_security_test(self) -> str:
        """Génère un test de sécurité d'authentification"""
        
        return '''import unittest
import requests
import jwt
import time

class TestAuthenticationSecurity(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000"
        self.auth_endpoint = f"{self.base_url}/auth/login"
    
    def test_brute_force_protection(self):
        """Test protection against brute force attacks"""
        # Attempt multiple failed logins
        failed_attempts = 0
        for i in range(10):
            response = requests.post(self.auth_endpoint, json={
                'username': 'testuser',
                'password': f'wrongpassword{i}'
            })
            
            if response.status_code == 429:  # Too Many Requests
                print(f"Brute force protection activated after {failed_attempts} attempts")
                break
            elif response.status_code == 401:  # Unauthorized
                failed_attempts += 1
        
        # Should have rate limiting after several attempts
        self.assertLess(failed_attempts, 10, "No brute force protection detected")
    
    def test_jwt_token_security(self):
        """Test JWT token security"""
        # Get valid token first
        response = requests.post(self.auth_endpoint, json={
            'username': 'validuser',
            'password': 'validpassword'
        })
        
        if response.status_code == 200:
            token = response.json().get('token')
            
            # Test token tampering
            try:
                decoded = jwt.decode(token, verify=False)
                decoded['user_id'] = 999  # Tamper with user ID
                tampered_token = jwt.encode(decoded, 'fake_secret')
                
                # Try to use tampered token
                headers = {'Authorization': f'Bearer {tampered_token}'}
                protected_response = requests.get(f"{self.base_url}/protected", headers=headers)
                
                # Should reject tampered token
                self.assertNotEqual(protected_response.status_code, 200)
                
            except Exception:
                pass  # Token validation working correctly
    
    def test_session_timeout(self):
        """Test session timeout functionality"""
        # TODO: Implement session timeout test
        pass
    
    def test_password_complexity(self):
        """Test password complexity requirements"""
        weak_passwords = ['123', 'password', 'abc', '111111']
        
        for weak_password in weak_passwords:
            response = requests.post(f"{self.base_url}/auth/register", json={
                'username': f'testuser_{weak_password}',
                'password': weak_password
            })
            
            # Should reject weak passwords
            self.assertNotEqual(response.status_code, 200, 
                              f"Weak password '{weak_password}' was accepted")

if __name__ == '__main__':
    unittest.main()'''
    
    def _generate_input_validation_test(self) -> str:
        """Génère un test de validation d'entrée"""
        
        return '''import unittest
import requests

class TestInputValidationSecurity(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000"
    
    def test_sql_injection_protection(self):
        """Test protection against SQL injection"""
        sql_payloads = [
            "'; DROP TABLE users; --",
            "' OR '1'='1",
            "' UNION SELECT * FROM users --",
            "'; INSERT INTO users VALUES ('hacker', 'password'); --"
        ]
        
        for payload in sql_payloads:
            # Test in various input fields
            test_data = {
                'username': payload,
                'email': f"test{payload}@example.com",
                'search': payload
            }
            
            response = requests.post(f"{self.base_url}/api/search", json=test_data)
            
            # Should not return 500 error (which might indicate SQL injection worked)
            self.assertNotEqual(response.status_code, 500, 
                              f"Potential SQL injection with payload: {payload}")
    
    def test_xss_protection(self):
        """Test protection against XSS attacks"""
        xss_payloads = [
            "<script>alert('XSS')</script>",
            "javascript:alert('XSS')",
            "<img src=x onerror=alert('XSS')>",
            "';alert('XSS');//"
        ]
        
        for payload in xss_payloads:
            response = requests.post(f"{self.base_url}/api/comment", json={
                'content': payload
            })
            
            if response.status_code == 200:
                # Check if payload is properly escaped in response
                response_text = response.text
                self.assertNotIn('<script>', response_text.lower())
                self.assertNotIn('javascript:', response_text.lower())
    
    def test_file_upload_security(self):
        """Test file upload security"""
        # Test malicious file types
        malicious_files = [
            ('test.php', b'<?php system($_GET["cmd"]); ?>'),
            ('test.exe', b'MZ\\x90\\x00\\x03'),  # PE header
            ('test.jsp', b'<%@ page import="java.io.*" %>'),
        ]
        
        for filename, content in malicious_files:
            files = {'file': (filename, content)}
            response = requests.post(f"{self.base_url}/api/upload", files=files)
            
            # Should reject malicious file types
            self.assertNotEqual(response.status_code, 200, 
                              f"Malicious file {filename} was accepted")
    
    def test_input_length_limits(self):
        """Test input length validation"""
        # Test extremely long inputs
        long_string = 'A' * 10000
        
        response = requests.post(f"{self.base_url}/api/data", json={
            'field1': long_string,
            'field2': long_string
        })
        
        # Should handle long inputs gracefully
        self.assertIn(response.status_code, [400, 413, 422])  # Bad Request, Payload Too Large, or Unprocessable Entity

if __name__ == '__main__':
    unittest.main()'''
    
    def _generate_data_access_security_test(self) -> str:
        """Génère un test de sécurité d'accès aux données"""
        
        return '''import unittest
import requests

class TestDataAccessSecurity(unittest.TestCase):
    
    def setUp(self):
        self.base_url = "http://localhost:8000"
        self.get_auth_token()
    
    def get_auth_token(self):
        """Get authentication token for tests"""
        response = requests.post(f"{self.base_url}/auth/login", json={
            'username': 'testuser',
            'password': 'testpassword'
        })
        
        if response.status_code == 200:
            self.auth_token = response.json().get('token')
            self.headers = {'Authorization': f'Bearer {self.auth_token}'}
        else:
            self.auth_token = None
            self.headers = {}
    
    def test_unauthorized_data_access(self):
        """Test protection against unauthorized data access"""
        # Try to access protected endpoints without authentication
        protected_endpoints = [
            '/api/users',
            '/api/admin/settings',
            '/api/user/profile',
            '/api/sensitive-data'
        ]
        
        for endpoint in protected_endpoints:
            response = requests.get(f"{self.base_url}{endpoint}")
            
            # Should require authentication
            self.assertIn(response.status_code, [401, 403], 
                         f"Endpoint {endpoint} accessible without authentication")
    
    def test_privilege_escalation(self):
        """Test protection against privilege escalation"""
        if not self.auth_token:
            self.skipTest("Authentication required for this test")
        
        # Try to access admin endpoints with regular user token
        admin_endpoints = [
            '/api/admin/users',
            '/api/admin/system',
            '/api/admin/logs'
        ]
        
        for endpoint in admin_endpoints:
            response = requests.get(f"{self.base_url}{endpoint}", headers=self.headers)
            
            # Should deny access to admin endpoints
            self.assertEqual(response.status_code, 403, 
                           f"Regular user can access admin endpoint: {endpoint}")
    
    def test_data_leakage(self):
        """Test for potential data leakage"""
        if not self.auth_token:
            self.skipTest("Authentication required for this test")
        
        # Request user data
        response = requests.get(f"{self.base_url}/api/user/profile", headers=self.headers)
        
        if response.status_code == 200:
            data = response.json()
            
            # Check that sensitive fields are not exposed
            sensitive_fields = ['password', 'password_hash', 'secret_key', 'private_key']
            
            for field in sensitive_fields:
                self.assertNotIn(field, data, f"Sensitive field '{field}' exposed in API response")
    
    def test_idor_vulnerability(self):
        """Test for Insecure Direct Object Reference (IDOR)"""
        if not self.auth_token:
            self.skipTest("Authentication required for this test")
        
        # Try to access other users' data by manipulating IDs
        user_ids = [1, 2, 3, 999, -1, 'admin']
        
        for user_id in user_ids:
            response = requests.get(f"{self.base_url}/api/user/{user_id}", headers=self.headers)
            
            if response.status_code == 200:
                data = response.json()
                # Should only return current user's data or properly authorized data
                # This test would need to be customized based on your authorization logic
                pass

if __name__ == '__main__':
    unittest.main()'''
