"""
Context injection system for dynamic prompt enhancement.
"""

from typing import Dict, List, Any, Optional, Union, Callable
from dataclasses import dataclass
from enum import Enum
import json
from datetime import datetime, timedelta
from core.contextual_memory_manager import ContextualMemoryManager 
from context.project_context import ProjectContextManager
from context.file_context import FileContextManager
from context.dependency_tracker import DependencyTracker


class ContextType(Enum):
    """Types of context that can be injected."""
    PROJECT = "project"
    FILE = "file"
    AGENT = "agent"
    TASK = "task"
    DEPENDENCY = "dependency"
    HISTORICAL = "historical"
    PERFORMANCE = "performance"
    COLLABORATION = "collaboration"


class ContextPriority(Enum):
    """Priority levels for context injection."""
    CRITICAL = 10
    HIGH = 8
    MEDIUM = 5
    LOW = 3
    OPTIONAL = 1


@dataclass
class ContextItem:
    """Individual context item for injection."""
    key: str
    value: Any
    context_type: ContextType
    priority: ContextPriority
    source: str
    timestamp: datetime
    relevance_score: float = 1.0
    token_cost: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'key': self.key,
            'value': self.value,
            'context_type': self.context_type.value,
            'priority': self.priority.value,
            'source': self.source,
            'timestamp': self.timestamp.isoformat(),
            'relevance_score': self.relevance_score,
            'token_cost': self.token_cost
        }


class ContextInjector:
    """System for injecting relevant context into prompts."""
    
    def __init__(self, memory_manager: ContextualMemoryManager,
                 project_context: ProjectContextManager,
                 file_context: FileContextManager,
                 dependency_tracker: DependencyTracker):
        self.memory_manager = memory_manager
        self.project_context = project_context
        self.file_context = file_context
        self.dependency_tracker = dependency_tracker
        
        self.context_extractors: Dict[ContextType, Callable] = {
            ContextType.PROJECT: self._extract_project_context,
            ContextType.FILE: self._extract_file_context,
            ContextType.AGENT: self._extract_agent_context,
            ContextType.TASK: self._extract_task_context,
            ContextType.DEPENDENCY: self._extract_dependency_context,
            ContextType.HISTORICAL: self._extract_historical_context,
            ContextType.PERFORMANCE: self._extract_performance_context,
            ContextType.COLLABORATION: self._extract_collaboration_context
        }
        
        self.context_cache: Dict[str, List[ContextItem]] = {}
        self.cache_ttl = timedelta(minutes=30)
    
    def inject_context(self, base_context: Dict[str, Any],
                      project_id: str, agent_name: str,
                      context_types: List[ContextType] = None,
                      max_tokens: Optional[int] = None,
                      relevance_threshold: float = 0.3) -> Dict[str, Any]:
        """Inject relevant context into base context."""
        
        if context_types is None:
            context_types = list(ContextType)
        
        # Generate cache key
        cache_key = f"{project_id}_{agent_name}_{hash(str(sorted(context_types)))}"
        
        # Check cache
        if cache_key in self.context_cache:
            cached_items = self.context_cache[cache_key]
            if cached_items and (datetime.now() - cached_items[0].timestamp) < self.cache_ttl:
                context_items = cached_items
            else:
                context_items = self._extract_all_context(
                    project_id, agent_name, context_types
                )
                self.context_cache[cache_key] = context_items
        else:
            context_items = self._extract_all_context(
                project_id, agent_name, context_types
            )
            self.context_cache[cache_key] = context_items
        
        # Filter by relevance
        relevant_items = [
            item for item in context_items 
            if item.relevance_score >= relevance_threshold
        ]
        
        # Sort by priority and relevance
        relevant_items.sort(key=lambda x: (x.priority.value, x.relevance_score), reverse=True)
        
        # Apply token limits
        if max_tokens:
            relevant_items = self._apply_token_limits(relevant_items, max_tokens)
        
        # Inject into context
        enhanced_context = base_context.copy()
        
        for item in relevant_items:
            if item.key not in enhanced_context:  # Don't override existing keys
                enhanced_context[item.key] = item.value
        
        # Add metadata
        enhanced_context['_context_metadata'] = {
            'injected_items': len(relevant_items),
            'total_available': len(context_items),
            'context_types': [ct.value for ct in context_types],
            'injection_timestamp': datetime.now().isoformat()
        }
        
        return enhanced_context
    
    def _extract_all_context(self, project_id: str, agent_name: str,
                           context_types: List[ContextType]) -> List[ContextItem]:
        """Extract all requested context types."""
        
        all_items = []
        
        for context_type in context_types:
            extractor = self.context_extractors.get(context_type)
            if extractor:
                try:
                    items = extractor(project_id, agent_name)
                    all_items.extend(items)
                except Exception as e:
                    print(f"Error extracting {context_type.value} context: {e}")
        
        return all_items
    
    def _extract_project_context(self, project_id: str, agent_name: str) -> List[ContextItem]:
        """Extract project-level context."""
        items = []
        
        try:
            project_data = self.project_context.get_project_context(project_id)
            if not project_data:
                return items
            
            metadata = project_data.get('project_metadata')
            if metadata:
                items.extend([
                    ContextItem(
                        key="project_name",
                        value=metadata.name,
                        context_type=ContextType.PROJECT,
                        priority=ContextPriority.CRITICAL,
                        source="project_metadata",
                        timestamp=datetime.now(),
                        relevance_score=1.0,
                        token_cost=5
                    ),
                    ContextItem(
                        key="project_type",
                        value=metadata.project_type,
                        context_type=ContextType.PROJECT,
                        priority=ContextPriority.HIGH,
                        source="project_metadata",
                        timestamp=datetime.now(),
                        relevance_score=0.9,
                        token_cost=3
                    ),
                    ContextItem(
                        key="current_phase",
                        value=metadata.current_phase,
                        context_type=ContextType.PROJECT,
                        priority=ContextPriority.HIGH,
                        source="project_metadata",
                        timestamp=datetime.now(),
                        relevance_score=0.8,
                        token_cost=3
                    ),
                    ContextItem(
                        key="completion_percentage",
                        value=f"{metadata.completion_percentage:.1f}",
                        context_type=ContextType.PROJECT,
                        priority=ContextPriority.MEDIUM,
                        source="project_metadata",
                        timestamp=datetime.now(),
                        relevance_score=0.7,
                        token_cost=5
                    ),
                    ContextItem(
                        key="tech_stack",
                        value=", ".join(metadata.tech_stack),
                        context_type=ContextType.PROJECT,
                        priority=ContextPriority.HIGH,
                        source="project_metadata",
                        timestamp=datetime.now(),
                        relevance_score=0.9,
                        token_cost=len(metadata.tech_stack) * 3
                    )
                ])
            
            # Add architectural decisions
            decisions = project_data.get('architectural_decisions', [])
            if decisions:
                recent_decisions = [d for d in decisions[-3:]]  # Last 3 decisions
                decisions_text = "\n".join([
                    f"- {d.title}: {d.decision} (Status: {d.status.value})"
                    for d in recent_decisions
                ])
                
                items.append(ContextItem(
                    key="recent_architectural_decisions",
                    value=decisions_text,
                    context_type=ContextType.PROJECT,
                    priority=ContextPriority.MEDIUM,
                    source="architectural_decisions",
                    timestamp=datetime.now(),
                    relevance_score=0.6,
                    token_cost=len(decisions_text) // 4
                ))
            
            # Add technical debt
            debt_items = project_data.get('technical_debt', [])
            if debt_items:
                high_priority_debt = [d for d in debt_items if d.severity.value >= 7]
                if high_priority_debt:
                    debt_text = "\n".join([
                        f"- {d.description} (Severity: {d.severity.value}/10)"
                        for d in high_priority_debt[:5]
                    ])
                    
                    items.append(ContextItem(
                        key="high_priority_technical_debt",
                        value=debt_text,
                        context_type=ContextType.PROJECT,
                        priority=ContextPriority.MEDIUM,
                        source="technical_debt",
                        timestamp=datetime.now(),
                        relevance_score=0.7,
                        token_cost=len(debt_text) // 4
                    ))
        
        except Exception as e:
            print(f"Error extracting project context: {e}")
        
        return items
    
    def _extract_file_context(self, project_id: str, agent_name: str) -> List[ContextItem]:
        """Extract file-level context."""
        items = []
        
        try:
            # Get agent's relevant files
            agent_context = self.memory_manager.get_context(agent_name, project_id)
            relevant_files = agent_context.relevant_files[:10]  # Limit to 10 most relevant
            
            for file_path in relevant_files:
                file_data = self.file_context.get_file_context(file_path)
                if file_data:
                    # Add file summary
                    items.append(ContextItem(
                        key=f"file_summary_{file_path.replace('/', '_')}",
                        value=f"{file_path}: {file_data.get('summary', 'No summary available')}",
                        context_type=ContextType.FILE,
                        priority=ContextPriority.MEDIUM,
                        source=f"file_context_{file_path}",
                        timestamp=datetime.now(),
                        relevance_score=0.6,
                        token_cost=50
                    ))
                    
                    # Add recent changes if any
                    versions = file_data.get('versions', [])
                    if len(versions) > 1:
                        latest_change = versions[-1]
                        items.append(ContextItem(
                            key=f"recent_change_{file_path.replace('/', '_')}",
                            value=f"{file_path}: {latest_change.get('summary', 'Modified recently')}",
                            context_type=ContextType.FILE,
                            priority=ContextPriority.LOW,
                            source=f"file_versions_{file_path}",
                            timestamp=datetime.now(),
                            relevance_score=0.4,
                            token_cost=30
                        ))
            
            # Create file list summary
            if relevant_files:
                file_list = "\n".join([f"- {f}" for f in relevant_files])
                items.append(ContextItem(
                    key="relevant_files_list",
                    value=file_list,
                    context_type=ContextType.FILE,
                    priority=ContextPriority.HIGH,
                    source="agent_relevant_files",
                    timestamp=datetime.now(),
                    relevance_score=0.8,
                    token_cost=len(file_list) // 4
                ))
        
        except Exception as e:
            print(f"Error extracting file context: {e}")
        
        return items
    
    def _extract_agent_context(self, project_id: str, agent_name: str) -> List[ContextItem]:
        """Extract agent-specific context."""
        items = []
        
        try:
            agent_context = self.memory_manager.get_context(agent_name, project_id)
            
            # Current focus
            if agent_context.current_focus:
                items.append(ContextItem(
                    key="agent_current_focus",
                    value=agent_context.current_focus,
                    context_type=ContextType.AGENT,
                    priority=ContextPriority.HIGH,
                    source="agent_context",
                    timestamp=datetime.now(),
                    relevance_score=0.9,
                    token_cost=20
                ))
            
            # Recent actions
            if agent_context.last_actions:
                recent_actions = agent_context.last_actions[-5:]  # Last 5 actions
                actions_text = "\n".join([
                    f"- {action.get('action', 'Unknown action')}: {action.get('details', {})}"
                    for action in recent_actions
                ])
                
                items.append(ContextItem(
                    key="agent_recent_actions",
                    value=actions_text,
                    context_type=ContextType.AGENT,
                    priority=ContextPriority.MEDIUM,
                    source="agent_actions",
                    timestamp=datetime.now(),
                    relevance_score=0.6,
                    token_cost=len(actions_text) // 4
                ))
            
            # Performance metrics
            if agent_context.performance_metrics:
                metrics_text = "\n".join([
                    f"- {key}: {value}" 
                    for key, value in agent_context.performance_metrics.items()
                ])
                
                items.append(ContextItem(
                    key="agent_performance_metrics",
                    value=metrics_text,
                    context_type=ContextType.AGENT,
                    priority=ContextPriority.LOW,
                    source="agent_performance",
                    timestamp=datetime.now(),
                    relevance_score=0.4,
                    token_cost=len(metrics_text) // 4
                ))
        
        except Exception as e:
            print(f"Error extracting agent context: {e}")
        
        return items
    
    def _extract_task_context(self, project_id: str, agent_name: str) -> List[ContextItem]:
        """Extract task-specific context."""
        items = []
        
        try:
            # This would typically come from a task management system
            # For now, we'll extract from agent's recent actions
            agent_context = self.memory_manager.get_context(agent_name, project_id)
            
            # Look for task-related actions
            task_actions = [
                action for action in agent_context.last_actions
                if 'task' in action.get('action', '').lower()
            ]
            
            if task_actions:
                current_task = task_actions[-1]  # Most recent task
                items.append(ContextItem(
                    key="current_task_context",
                    value=f"Current task: {current_task.get('details', {})}",
                    context_type=ContextType.TASK,
                    priority=ContextPriority.HIGH,
                    source="task_actions",
                    timestamp=datetime.now(),
                    relevance_score=0.8,
                    token_cost=30
                ))
        
        except Exception as e:
            print(f"Error extracting task context: {e}")
        
        return items
    
    def _extract_dependency_context(self, project_id: str, agent_name: str) -> List[ContextItem]:
        """Extract dependency-related context."""
        items = []
        
        try:
            # Get dependency information
            dependencies = self.dependency_tracker.get_project_dependencies(project_id)
            
            if dependencies:
                # High-impact dependencies
                high_impact = [
                    dep for dep in dependencies 
                    if dep.get('impact_score', 0) > 0.7
                ]
                
                if high_impact:
                    deps_text = "\n".join([
                        f"- {dep['source']} -> {dep['target']} (Impact: {dep.get('impact_score', 0):.2f})"
                        for dep in high_impact[:10]
                    ])
                    
                    items.append(ContextItem(
                        key="high_impact_dependencies",
                        value=deps_text,
                        context_type=ContextType.DEPENDENCY,
                        priority=ContextPriority.MEDIUM,
                        source="dependency_tracker",
                        timestamp=datetime.now(),
                        relevance_score=0.6,
                        token_cost=len(deps_text) // 4
                    ))
                
                # Circular dependencies
                cycles = self.dependency_tracker.detect_cycles(project_id)
                if cycles:
                    cycles_text = "\n".join([
                        f"- Cycle: {' -> '.join(cycle)}"
                        for cycle in cycles[:5]
                    ])
                    
                    items.append(ContextItem(
                        key="circular_dependencies",
                        value=cycles_text,
                        context_type=ContextType.DEPENDENCY,
                        priority=ContextPriority.HIGH,
                        source="dependency_cycles",
                        timestamp=datetime.now(),
                        relevance_score=0.8,
                        token_cost=len(cycles_text) // 4
                    ))
        
        except Exception as e:
            print(f"Error extracting dependency context: {e}")
        
        return items
    
    def _extract_historical_context(self, project_id: str, agent_name: str) -> List[ContextItem]:
        """Extract historical context."""
        items = []
        
        try:
            # Get historical data from memory manager
            agent_context = self.memory_manager.get_context(agent_name, project_id)
            
            # Similar past situations
            similar_contexts = self.memory_manager.find_similar_contexts(
                agent_name, project_id, limit=3
            )
            
            if similar_contexts:
                similar_text = "\n".join([
                    f"- Similar situation: {ctx.get('description', 'No description')}"
                    for ctx in similar_contexts
                ])
                
                items.append(ContextItem(
                    key="similar_past_situations",
                    value=similar_text,
                    context_type=ContextType.HISTORICAL,
                    priority=ContextPriority.LOW,
                    source="historical_contexts",
                    timestamp=datetime.now(),
                    relevance_score=0.5,
                    token_cost=len(similar_text) // 4
                ))
        
        except Exception as e:
            print(f"Error extracting historical context: {e}")
        
        return items
    
    def _extract_performance_context(self, project_id: str, agent_name: str) -> List[ContextItem]:
        """Extract performance-related context."""
        items = []
        
        try:
            agent_context = self.memory_manager.get_context(agent_name, project_id)
            
            if agent_context.performance_metrics:
                # Performance trends
                metrics = agent_context.performance_metrics
                
                performance_summary = []
                if 'avg_execution_time' in metrics:
                    performance_summary.append(f"Avg execution time: {metrics['avg_execution_time']:.2f}s")
                if 'success_rate' in metrics:
                    performance_summary.append(f"Success rate: {metrics['success_rate']:.1%}")
                if 'total_tasks' in metrics:
                    performance_summary.append(f"Tasks completed: {int(metrics['total_tasks'])}")
                
                if performance_summary:
                    items.append(ContextItem(
                        key="agent_performance_summary",
                        value="\n".join(performance_summary),
                        context_type=ContextType.PERFORMANCE,
                        priority=ContextPriority.LOW,
                        source="performance_metrics",
                        timestamp=datetime.now(),
                        relevance_score=0.3,
                        token_cost=30
                    ))
        
        except Exception as e:
            print(f"Error extracting performance context: {e}")
        
        return items
    
    def _extract_collaboration_context(self, project_id: str, agent_name: str) -> List[ContextItem]:
        """Extract collaboration-related context."""
        items = []
        
        try:
            # Get project metadata to find other agents
            project_data = self.project_context.get_project_context(project_id)
            if project_data and 'project_metadata' in project_data:
                metadata = project_data['project_metadata']
                other_agents = [a for a in metadata.agents_involved if a != agent_name]
                
                if other_agents:
                    items.append(ContextItem(
                        key="collaborating_agents",
                        value=", ".join(other_agents),
                        context_type=ContextType.COLLABORATION,
                        priority=ContextPriority.MEDIUM,
                        source="project_agents",
                        timestamp=datetime.now(),
                        relevance_score=0.6,
                        token_cost=len(other_agents) * 5
                    ))
                    
                    # Recent interactions (if available)
                    # This would typically come from a collaboration tracking system
                    items.append(ContextItem(
                        key="collaboration_status",
                        value=f"Working with {len(other_agents)} other agents on this project",
                        context_type=ContextType.COLLABORATION,
                        priority=ContextPriority.LOW,
                        source="collaboration_tracker",
                        timestamp=datetime.now(),
                        relevance_score=0.4,
                        token_cost=15
                    ))
        
        except Exception as e:
            print(f"Error extracting collaboration context: {e}")
        
        return items
    
    def _apply_token_limits(self, items: List[ContextItem], max_tokens: int) -> List[ContextItem]:
        """Apply token limits to context items."""
        
        selected_items = []
        current_tokens = 0
        
        for item in items:
            if current_tokens + item.token_cost <= max_tokens:
                selected_items.append(item)
                current_tokens += item.token_cost
            else:
                # Try to fit partial content for low-priority items
                if item.priority.value <= 3:  # Low priority items
                    available_tokens = max_tokens - current_tokens
                    if available_tokens > 20:  # Minimum useful content
                        # Truncate the value
                        truncated_value = self._truncate_value(item.value, available_tokens)
                        truncated_item = ContextItem(
                            key=item.key,
                            value=truncated_value,
                            context_type=item.context_type,
                            priority=item.priority,
                            source=item.source,
                            timestamp=item.timestamp,
                            relevance_score=item.relevance_score * 0.8,  # Reduce relevance for truncated
                            token_cost=available_tokens
                        )
                        selected_items.append(truncated_item)
                        break
        
        return selected_items
    
    def _truncate_value(self, value: str, max_tokens: int) -> str:
        """Truncate a value to fit within token limits."""
        max_chars = max_tokens * 4  # Rough estimation
        
        if len(value) <= max_chars:
            return value
        
        # Try to truncate at word boundaries
        words = value.split()
        truncated = ""
        
        for word in words:
            if len(truncated + " " + word) <= max_chars - 3:  # Leave space for "..."
                truncated += " " + word if truncated else word
            else:
                break
        
        return truncated + "..." if truncated else value[:max_chars-3] + "..."
    
    def get_context_statistics(self, project_id: str, agent_name: str) -> Dict[str, Any]:
        """Get statistics about available context."""
        
        all_items = self._extract_all_context(project_id, agent_name, list(ContextType))
        
        stats = {
            'total_items': len(all_items),
            'by_type': {},
            'by_priority': {},
            'total_tokens': sum(item.token_cost for item in all_items),
            'avg_relevance': sum(item.relevance_score for item in all_items) / len(all_items) if all_items else 0
        }
        
        # Count by type
        for context_type in ContextType:
            count = len([item for item in all_items if item.context_type == context_type])
            stats['by_type'][context_type.value] = count
        
        # Count by priority
        for priority in ContextPriority:
            count = len([item for item in all_items if item.priority == priority])
            stats['by_priority'][priority.value] = count
        
        return stats
    
    def clear_cache(self):
        """Clear the context cache."""
        self.context_cache.clear()
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        return {
            'cached_contexts': len(self.context_cache),
            'cache_keys': list(self.context_cache.keys()),
            'total_cached_items': sum(len(items) for items in self.context_cache.values())
        }
