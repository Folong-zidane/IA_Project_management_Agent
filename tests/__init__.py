"""
Test Suite for Multi-Agent System
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Test configuration
TEST_CONFIG = {
    "test_data_dir": project_root / "tests" / "data",
    "temp_dir": project_root / "tests" / "temp",
    "fixtures_dir": project_root / "tests" / "fixtures",
    "mock_responses_dir": project_root / "tests" / "mock_responses"
}

# Create test directories
for dir_path in TEST_CONFIG.values():
    dir_path.mkdir(parents=True, exist_ok=True)

# Test utilities
def get_test_data_path(filename: str) -> Path:
    """Get path to test data file"""
    return TEST_CONFIG["test_data_dir"] / filename

def get_temp_path(filename: str) -> Path:
    """Get path to temporary test file"""
    return TEST_CONFIG["temp_dir"] / filename

def get_fixture_path(filename: str) -> Path:
    """Get path to test fixture file"""
    return TEST_CONFIG["fixtures_dir"] / filename

def cleanup_temp_files():
    """Clean up temporary test files"""
    import shutil
    temp_dir = TEST_CONFIG["temp_dir"]
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
        temp_dir.mkdir(parents=True, exist_ok=True)
