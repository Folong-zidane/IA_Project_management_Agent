"""
Performance monitoring for agents and system operations.
"""

import time
import threading
import statistics
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict, deque
import psutil
import json
import logging

logger = logging.getLogger(__name__)

@dataclass
class PerformanceMetric:
    name: str
    value: float
    timestamp: datetime
    unit: str = ""
    tags: Dict[str, str] = field(default_factory=dict)

@dataclass
class OperationStats:
    operation_name: str
    total_calls: int = 0
    total_time: float = 0.0
    min_time: float = float('inf')
    max_time: float = 0.0
    avg_time: float = 0.0
    success_count: int = 0
    error_count: int = 0
    last_execution: Optional[datetime] = None
    recent_times: deque = field(default_factory=lambda: deque(maxlen=100))

class PerformanceMonitor:
    def __init__(self, max_history: int = 10000):
        self.max_history = max_history
        self.metrics: List[PerformanceMetric] = []
        self.operation_stats: Dict[str, OperationStats] = {}
        self.active_operations: Dict[str, float] = {}
        self.lock = threading.Lock()
        self.start_time = datetime.now()

    def start_operation(self, operation_name: str, context: Dict[str, Any] = None) -> str:
        operation_id = f"{operation_name}_{int(time.time() * 1000000)}"
        with self.lock:
            self.active_operations[operation_id] = time.time()
            if operation_name not in self.operation_stats:
                self.operation_stats[operation_name] = OperationStats(operation_name)
        return operation_id

    def end_operation(self, operation_id: str, success: bool = True, error_message: str = None) -> float:
        end_time = time.time()
        with self.lock:
            if operation_id not in self.active_operations:
                logger.warning(f"Operation {operation_id} not found in active operations")
                return 0.0
            start_time = self.active_operations.pop(operation_id)
            duration = end_time - start_time
            operation_name = "_".join(operation_id.split("_")[:-1])
            if operation_name in self.operation_stats:
                stats = self.operation_stats[operation_name]
                stats.total_calls += 1
                stats.total_time += duration
                stats.min_time = min(stats.min_time, duration)
                stats.max_time = max(stats.max_time, duration)
                stats.avg_time = stats.total_time / stats.total_calls
                stats.last_execution = datetime.now()
                stats.recent_times.append(duration)
                if success:
                    stats.success_count += 1
                else:
                    stats.error_count += 1
            self.record_metric(
                f"{operation_name}_duration",
                duration,
                unit="seconds",
                tags={
                    "success": str(success),
                    "error": error_message or ""
                }
            )
        return duration

    def record_metric(self, name: str, value: float, unit: str = "", tags: Dict[str, str] = None):
        metric = PerformanceMetric(
            name=name,
            value=value,
            timestamp=datetime.now(),
            unit=unit,
            tags=tags or {}
        )
        with self.lock:
            self.metrics.append(metric)
            if len(self.metrics) > self.max_history:
                self.metrics = self.metrics[-self.max_history:]

    def get_operation_stats(self, operation_name: str = None) -> Dict[str, OperationStats]:
        with self.lock:
            if operation_name:
                return {operation_name: self.operation_stats.get(operation_name)}
            return dict(self.operation_stats)

    def get_metrics(self, name_pattern: str = None, since: datetime = None) -> List[PerformanceMetric]:
        with self.lock:
            filtered_metrics = self.metrics
            if since:
                filtered_metrics = [m for m in filtered_metrics if m.timestamp >= since]
            if name_pattern:
                filtered_metrics = [m for m in filtered_metrics if name_pattern in m.name]
            return filtered_metrics.copy()

    def get_system_metrics(self) -> Dict[str, Any]:
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            return {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3),
                "active_operations": len(self.active_operations),
                "total_metrics": len(self.metrics),
                "uptime_seconds": (datetime.now() - self.start_time).total_seconds()
            }
        except Exception as e:
            logger.error(f"Error getting system metrics: {e}")
            return {}

    def get_performance_summary(self) -> Dict[str, Any]:
        with self.lock:
            summary = {
                "total_operations": len(self.operation_stats),
                "active_operations": len(self.active_operations),
                "total_metrics": len(self.metrics),
                "uptime": str(datetime.now() - self.start_time),
                "operations": {}
            }
            for name, stats in self.operation_stats.items():
                recent_times = list(stats.recent_times)
                summary["operations"][name] = {
                    "total_calls": stats.total_calls,
                    "success_rate": stats.success_count / stats.total_calls if stats.total_calls > 0 else 0,
                    "avg_duration": stats.avg_time,
                    "min_duration": stats.min_time if stats.min_time != float('inf') else 0,
                    "max_duration": stats.max_time,
                    "recent_avg": statistics.mean(recent_times) if recent_times else 0,
                    "recent_median": statistics.median(recent_times) if recent_times else 0,
                    "last_execution": stats.last_execution.isoformat() if stats.last_execution else None
                }
            return summary

    def export_metrics(self, filepath: str, format: str = "json"):
        try:
            if format.lower() == "json":
                data = {
                    "summary": self.get_performance_summary(),
                    "system_metrics": self.get_system_metrics(),
                    "metrics": [
                        {
                            "name": m.name,
                            "value": m.value,
                            "timestamp": m.timestamp.isoformat(),
                            "unit": m.unit,
                            "tags": m.tags
                        }
                        for m in self.metrics
                    ]
                }
                with open(filepath, 'w') as f:
                    json.dump(data, f, indent=2)
            logger.info(f"Metrics exported to {filepath}")
        except Exception as e:
            logger.error(f"Error exporting metrics: {e}")

    def clear_metrics(self, older_than: timedelta = None):
        with self.lock:
            if older_than:
                cutoff = datetime.now() - older_than
                self.metrics = [m for m in self.metrics if m.timestamp >= cutoff]
            else:
                self.metrics.clear()
            logger.info(f"Cleared metrics, {len(self.metrics)} remaining")

class TimedOperation:
    def __init__(self, monitor: PerformanceMonitor, operation_name: str, context: Dict[str, Any] = None):
        self.monitor = monitor
        self.operation_name = operation_name
        self.context = context
        self.operation_id = None
        self.success = True
        self.error_message = None

    def __enter__(self):
        self.operation_id = self.monitor.start_operation(self.operation_name, self.context)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            self.success = False
            self.error_message = str(exc_val)
        self.monitor.end_operation(self.operation_id, self.success, self.error_message)
        return False

def timed_operation(monitor: PerformanceMonitor, operation_name: str = None):
    def decorator(func: Callable):
        def wrapper(*args, **kwargs):
            op_name = operation_name or f"{func.__module__}.{func.__name__}"
            with TimedOperation(monitor, op_name):
                return func(*args, **kwargs)
        return wrapper
    return decorator