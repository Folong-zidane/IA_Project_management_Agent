"""
Core data models for the Multi-Agent System.
Defines the fundamental data structures used throughout the system.
"""

from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from enum import Enum
import uuid


class ProjectStatus(Enum):
    """Project status enumeration."""
    CREATED = "created"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"
    ERROR = "error"


class AgentStatus(Enum):
    """Agent status enumeration."""
    IDLE = "idle"
    ACTIVE = "active"
    BUSY = "busy"
    ERROR = "error"
    OFFLINE = "offline"


class TaskStatus(Enum):
    """Task status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(Enum):
    """Task priority enumeration."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Project:
    """Project data model - UNIFIED."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    project_type: str = "general"
    status: ProjectStatus = ProjectStatus.CREATED
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Attributs qui étaient dans ProjectMetadata
    tech_stack: List[str] = field(default_factory=list)
    requirements: Dict[str, Any] = field(default_factory=dict)
    user_inputs: Dict[str, Any] = field(default_factory=dict)
    current_phase: str = "initialization"
    completion_percentage: float = 0.0
    agents_involved: List[str] = field(default_factory=list)
    file_structure: Dict[str, Any] = field(default_factory=dict)
    dependencies: List[str] = field(default_factory=list)
    
    # Attributs de l'ancienne classe Project qui peuvent être utiles
    metadata: Dict[str, Any] = field(default_factory=dict)
    settings: Dict[str, Any] = field(default_factory=dict)
    
    
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Project':
        """Create from dictionary."""
        return cls(
            id=data.get('id', str(uuid.uuid4())),
            name=data.get('name', ''),
            description=data.get('description', ''),
            project_type=data.get('project_type', 'general'),
            status=ProjectStatus(data.get('status', 'created')),
            created_at=datetime.fromisoformat(data.get('created_at', datetime.now().isoformat())),
            updated_at=datetime.fromisoformat(data.get('updated_at', datetime.now().isoformat())),
            metadata=data.get('metadata', {}),
            settings=data.get('settings', {})
        )
class AgentType(Enum):
    """Types of available agents."""
    DEVELOPER = "developer"
    ARCHITECT = "architect"
    ANALYZER = "analyzer"
    COORDINATOR = "coordinator"
    TESTER = "tester"
    REVIEWER = "reviewer"

@dataclass
class Agent:
    """Agent data model."""
    agent_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_type: str = ""
    name: str = ""
    description: str = ""
    specialization: Optional[str] = None
    status: AgentStatus = AgentStatus.IDLE
    capabilities: List[str] = field(default_factory=list)
    configuration: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    last_active: datetime = field(default_factory=datetime.now)
    tasks_completed: int = 0
    success_rate: float = 0.0
    project_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'agent_id': self.agent_id,
            'agent_type': self.agent_type,
            'name': self.name,
            'description': self.description,
            'specialization': self.specialization,
            'status': self.status.value,
            'capabilities': self.capabilities,
            'configuration': self.configuration,
            'created_at': self.created_at.isoformat(),
            'last_active': self.last_active.isoformat(),
            'tasks_completed': self.tasks_completed,
            'success_rate': self.success_rate,
            'project_id': self.project_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Agent':
        """Create from dictionary."""
        return cls(
            agent_id=data.get('agent_id', str(uuid.uuid4())),
            agent_type=data.get('agent_type', ''),
            name=data.get('name', ''),
            description=data.get('description', ''),
            specialization=data.get('specialization'),
            status=AgentStatus(data.get('status', 'idle')),
            capabilities=data.get('capabilities', []),
            configuration=data.get('configuration', {}),
            created_at=datetime.fromisoformat(data.get('created_at', datetime.now().isoformat())),
            last_active=datetime.fromisoformat(data.get('last_active', datetime.now().isoformat())),
            tasks_completed=data.get('tasks_completed', 0),
            success_rate=data.get('success_rate', 0.0),
            project_id=data.get('project_id')
        )


@dataclass
class Task:
    """Task data model."""
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    description: str = ""
    task_type: str = ""
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    project_id: str = ""
    agent_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    estimated_duration: Optional[int] = None  # in seconds
    actual_duration: Optional[int] = None
    dependencies: List[str] = field(default_factory=list)
    requirements: Dict[str, Any] = field(default_factory=dict)
    results: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'task_id': self.task_id,
            'title': self.title,
            'description': self.description,
            'task_type': self.task_type,
            'status': self.status.value,
            'priority': self.priority.value,
            'project_id': self.project_id,
            'agent_id': self.agent_id,
            'created_at': self.created_at.isoformat(),
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'estimated_duration': self.estimated_duration,
            'actual_duration': self.actual_duration,
            'dependencies': self.dependencies,
            'requirements': self.requirements,
            'results': self.results,
            'error_message': self.error_message
        }


@dataclass
class Context:
    """Context data model."""
    context_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str = ""
    context_type: str = "project"
    data: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    version: int = 1
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'context_id': self.context_id,
            'project_id': self.project_id,
            'context_type': self.context_type,
            'data': self.data,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'version': self.version
        }


@dataclass
class Memory:
    """Memory data model."""
    memory_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str = ""
    memory_type: str = "episodic"
    content: Dict[str, Any] = field(default_factory=dict)
    importance: float = 0.5
    created_at: datetime = field(default_factory=datetime.now)
    accessed_at: datetime = field(default_factory=datetime.now)
    access_count: int = 0
    tags: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'memory_id': self.memory_id,
            'agent_id': self.agent_id,
            'memory_type': self.memory_type,
            'content': self.content,
            'importance': self.importance,
            'created_at': self.created_at.isoformat(),
            'accessed_at': self.accessed_at.isoformat(),
            'access_count': self.access_count,
            'tags': self.tags
        }


@dataclass
class Snapshot:
    """Snapshot data model."""
    snapshot_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    project_id: str = ""
    name: str = ""
    description: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    created_by: str = ""
    size_bytes: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'snapshot_id': self.snapshot_id,
            'project_id': self.project_id,
            'name': self.name,
            'description': self.description,
            'data': self.data,
            'created_at': self.created_at.isoformat(),
            'created_by': self.created_by,
            'size_bytes': self.size_bytes
        }


@dataclass
class PerformanceMetric:
    """Performance metric data model."""
    metric_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    metric_name: str = ""
    value: Union[int, float, str] = 0
    unit: str = ""
    timestamp: datetime = field(default_factory=datetime.now)
    source: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'metric_id': self.metric_id,
            'metric_name': self.metric_name,
            'value': self.value,
            'unit': self.unit,
            'timestamp': self.timestamp.isoformat(),
            'source': self.source,
            'metadata': self.metadata
        }
    
@dataclass
class AgentConfiguration:
    """Configuration for an agent instance."""
    name: str
    agent_type: 'AgentType'  # Forward reference
    specialization: str
    system_message: str
    llm_config: Dict[str, Any]
    max_consecutive_auto_reply: int
    human_input_mode: str
    code_execution_config: Dict[str, Any]
    capabilities: List[str]
    dependencies: List[str]

@dataclass
class ProjectMetadata:
    """Metadata for a project."""
    id: str
    name: str
    description: str
    project_type: str
    tech_stack: List[str]
    current_phase: str
    completion_percentage: float
    agents_involved: List[str]
    file_structure: Dict[str, Any]
    requirements: Dict[str, Any]

class ComponentType(Enum):
    """Type of a code component."""
    FRONTEND = "frontend"
    BACKEND = "backend"
    DATABASE = "database"
    TESTS = "tests"
    CONFIG = "config"
    DOCUMENTATION = "documentation"
    UNKNOWN = "unknown"

@dataclass
class CodeSnapshot:
    """Snapshot of a code file at a point in time."""
    file_path: str
    content: str
    hash: str
    timestamp: datetime
    version: int
    dependencies: List[str]
    component_type: ComponentType

