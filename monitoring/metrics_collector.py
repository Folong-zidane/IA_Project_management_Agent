"""
Metrics collection and aggregation system.
"""

import time
import threading
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict, deque
from enum import Enum
import statistics
import json
import logging

logger = logging.getLogger(__name__)

class MetricType(Enum):
    """Types of metrics."""
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    TIMER = "timer"

@dataclass
class MetricValue:
    """Individual metric value."""
    timestamp: datetime
    value: Union[float, int]
    tags: Dict[str, str] = field(default_factory=dict)

@dataclass
class Metric:
    """Metric definition and storage."""
    name: str
    type: MetricType
    description: str = ""
    unit: str = ""
    values: deque = field(default_factory=lambda: deque(maxlen=10000))
    tags: Dict[str, str] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

@dataclass
class AggregatedMetric:
    """Aggregated metric data."""
    name: str
    count: int
    sum: float
    min: float
    max: float
    avg: float
    median: float
    p95: float
    p99: float
    timestamp: datetime
    duration: timedelta

class MetricsCollector:
    """Collects, stores, and aggregates metrics."""
    
    def __init__(self, max_values_per_metric: int = 10000):
        self.max_values_per_metric = max_values_per_metric
        self.metrics: Dict[str, Metric] = {}
        self.lock = threading.Lock()
        self.start_time = datetime.now()
        
        # Aggregation settings
        self.aggregation_intervals = {
            "1m": timedelta(minutes=1),
            "5m": timedelta(minutes=5),
            "15m": timedelta(minutes=15),
            "1h": timedelta(hours=1),
            "1d": timedelta(days=1)
        }
        
        # Cached aggregations
        self.aggregation_cache: Dict[str, Dict[str, AggregatedMetric]] = defaultdict(dict)
        self.cache_ttl = timedelta(minutes=1)
        
    def register_metric(self, name: str, metric_type: MetricType, 
                       description: str = "", unit: str = "", 
                       tags: Dict[str, str] = None) -> Metric:
        """Register a new metric."""
        with self.lock:
            if name in self.metrics:
                return self.metrics[name]
                
            metric = Metric(
                name=name,
                type=metric_type,
                description=description,
                unit=unit,
                tags=tags or {}
            )
            
            self.metrics[name] = metric
            logger.info(f"Registered metric: {name} ({metric_type.value})")
            return metric
            
    def record_counter(self, name: str, value: Union[int, float] = 1, 
                      tags: Dict[str, str] = None):
        """Record a counter metric (cumulative value)."""
        self._record_value(name, MetricType.COUNTER, value, tags)
        
    def record_gauge(self, name: str, value: Union[int, float], 
                    tags: Dict[str, str] = None):
        """Record a gauge metric (point-in-time value)."""
        self._record_value(name, MetricType.GAUGE, value, tags)
        
    def record_histogram(self, name: str, value: Union[int, float], 
                        tags: Dict[str, str] = None):
        """Record a histogram metric (distribution of values)."""
        self._record_value(name, MetricType.HISTOGRAM, value, tags)
        
    def record_timer(self, name: str, duration_seconds: float, 
                    tags: Dict[str, str] = None):
        """Record a timer metric (duration measurement)."""
        self._record_value(name, MetricType.TIMER, duration_seconds, tags)
        
    def _record_value(self, name: str, metric_type: MetricType, 
                     value: Union[int, float], tags: Dict[str, str] = None):
        """Internal method to record a metric value."""
        with self.lock:
            # Auto-register metric if not exists
            if name not in self.metrics:
                self.register_metric(name, metric_type)
                
            metric = self.metrics[name]
            
            # Verify metric type matches
            if metric.type != metric_type:
                logger.warning(f"Metric type mismatch for {name}: "
                             f"expected {metric.type.value}, got {metric_type.value}")
                return
                
            # Add value
            metric_value = MetricValue(
                timestamp=datetime.now(),
                value=value,
                tags=tags or {}
            )
            
            metric.values.append(metric_value)
            
            # Clear aggregation cache for this metric
            if name in self.aggregation_cache:
                del self.aggregation_cache[name]
                
    def get_metric(self, name: str) -> Optional[Metric]:
        """Get a metric by name."""
        with self.lock:
            return self.metrics.get(name)
            
    def get_all_metrics(self) -> Dict[str, Metric]:
        """Get all registered metrics."""
        with self.lock:
            return dict(self.metrics)
            
    def get_metric_values(self, name: str, since: datetime = None, 
                         limit: int = None, tags: Dict[str, str] = None) -> List[MetricValue]:
        """Get metric values with optional filtering."""
        with self.lock:
            if name not in self.metrics:
                return []
                
            values = list(self.metrics[name].values)
            
            # Filter by timestamp
            if since:
                values = [v for v in values if v.timestamp >= since]
                
            # Filter by tags
            if tags:
                values = [v for v in values if all(
                    v.tags.get(k) == v for k, v in tags.items()
                )]
                
            # Apply limit
            if limit:
                values = values[-limit:]
                
            return values
            
    def aggregate_metric(self, name: str, interval: str = "1h", 
                        since: datetime = None) -> Optional[AggregatedMetric]:
        """Aggregate metric values over a time interval."""
        if interval not in self.aggregation_intervals:
            raise ValueError(f"Invalid interval: {interval}")
            
        # Check cache first
        cache_key = f"{name}_{interval}_{since}"
        if cache_key in self.aggregation_cache.get(name, {}):
            cached = self.aggregation_cache[name][cache_key]
            if datetime.now() - cached.timestamp < self.cache_ttl:
                return cached
                
        # Calculate aggregation
        duration = self.aggregation_intervals[interval]
        if since is None:
            since = datetime.now() - duration
            
        values = self.get_metric_values(name, since=since)
        
        if not values:
            return None
            
        numeric_values = [v.value for v in values]
        
        aggregated = AggregatedMetric(
            name=name,
            count=len(numeric_values),
            sum=sum(numeric_values),
            min=min(numeric_values),
            max=max(numeric_values),
            avg=statistics.mean(numeric_values),
            median=statistics.median(numeric_values),
            p95=self._percentile(numeric_values, 95),
            p99=self._percentile(numeric_values, 99),
            timestamp=datetime.now(),
            duration=duration
        )
        
        # Cache result
        if name not in self.aggregation_cache:
            self.aggregation_cache[name] = {}
        self.aggregation_cache[name][cache_key] = aggregated
        
        return aggregated
        
    def _percentile(self, values: List[float], percentile: float) -> float:
        """Calculate percentile of values."""
        if not values:
            return 0.0
            
        sorted_values = sorted(values)
        index = (percentile / 100.0) * (len(sorted_values) - 1)
        
        if index.is_integer():
            return sorted_values[int(index)]
        else:
            lower = sorted_values[int(index)]
            upper = sorted_values[int(index) + 1]
            return lower + (upper - lower) * (index - int(index))
            
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of all metrics."""
        with self.lock:
            summary = {
                "total_metrics": len(self.metrics),
                "uptime_seconds": (datetime.now() - self.start_time).total_seconds(),
                "metrics": {}
            }
            
            for name, metric in self.metrics.items():
                values = list(metric.values)
                
                if values:
                    recent_values = [v.value for v in values[-100:]]  # Last 100 values
                    
                    summary["metrics"][name] = {
                        "type": metric.type.value,
                        "description": metric.description,
                        "unit": metric.unit,
                        "total_values": len(values),
                        "recent_count": len(recent_values),
                        "recent_avg": statistics.mean(recent_values) if recent_values else 0,
                        "recent_min": min(recent_values) if recent_values else 0,
                        "recent_max": max(recent_values) if recent_values else 0,
                        "last_value": values[-1].value if values else None,
                        "last_timestamp": values[-1].timestamp.isoformat() if values else None
                    }
                else:
                    summary["metrics"][name] = {
                        "type": metric.type.value,
                        "description": metric.description,
                        "unit": metric.unit,
                        "total_values": 0,
                        "last_value": None,
                        "last_timestamp": None
                    }
                    
            return summary
            
    def export_metrics(self, filepath: str, format: str = "json", 
                      since: datetime = None, metrics: List[str] = None):
        """Export metrics to file."""
        try:
            export_data = {
                "export_timestamp": datetime.now().isoformat(),
                "since": since.isoformat() if since else None,
                "metrics": {}
            }
            
            metrics_to_export = metrics or list(self.metrics.keys())
            
            for metric_name in metrics_to_export:
                if metric_name not in self.metrics:
                    continue
                    
                metric = self.metrics[metric_name]
                values = self.get_metric_values(metric_name, since=since)
                
                export_data["metrics"][metric_name] = {
                    "type": metric.type.value,
                    "description": metric.description,
                    "unit": metric.unit,
                    "tags": metric.tags,
                    "values": [
                        {
                            "timestamp": v.timestamp.isoformat(),
                            "value": v.value,
                            "tags": v.tags
                        }
                        for v in values
                    ]
                }
                
            if format.lower() == "json":
                with open(filepath, 'w') as f:
                    json.dump(export_data, f, indent=2)
                    
            logger.info(f"Exported {len(metrics_to_export)} metrics to {filepath}")
            
        except Exception as e:
            logger.error(f"Error exporting metrics: {e}")
            
    def clear_metrics(self, metric_names: List[str] = None, 
                     older_than: timedelta = None):
        """Clear metric values."""
        with self.lock:
            if metric_names is None:
                metric_names = list(self.metrics.keys())
                
            for name in metric_names:
                if name not in self.metrics:
                    continue
                    
                if older_than:
                    cutoff = datetime.now() - older_than
                    metric = self.metrics[name]
                    # Filter out old values
                    new_values = deque(
                        [v for v in metric.values if v.timestamp >= cutoff],
                        maxlen=self.max_values_per_metric
                    )
                    metric.values = new_values
                else:
                    self.metrics[name].values.clear()
                    
            # Clear aggregation cache
            self.aggregation_cache.clear()
            
            logger.info(f"Cleared metrics for {len(metric_names)} metrics")

# Context manager for timing operations
class TimedMetric:
    """Context manager for timing operations and recording as metrics."""
    
    def __init__(self, collector: MetricsCollector, metric_name: str, 
                 tags: Dict[str, str] = None):
        self.collector = collector
        self.metric_name = metric_name
        self.tags = tags
        self.start_time = None
        
    def __enter__(self):
        self.start_time = time.time()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time is not None:
            duration = time.time() - self.start_time
            
            # Add success/failure tag
            tags = dict(self.tags) if self.tags else {}
            tags['success'] = str(exc_type is None)
            
            self.collector.record_timer(self.metric_name, duration, tags)
            
        return False  # Don't suppress exceptions

# Decorator for automatic metric recording
def record_metric(collector: MetricsCollector, metric_name: str = None, 
                 metric_type: MetricType = MetricType.TIMER, 
                 tags: Dict[str, str] = None):
    """Decorator to automatically record metrics for function calls."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            name = metric_name or f"{func.__module__}.{func.__name__}"
            
            if metric_type == MetricType.TIMER:
                with TimedMetric(collector, name, tags):
                    return func(*args, **kwargs)
            else:
                # For non-timer metrics, just record the call
                try:
                    result = func(*args, **kwargs)
                    collector.record_counter(f"{name}_calls", 1, tags)
                    collector.record_counter(f"{name}_success", 1, tags)
                    return result
                except Exception as e:
                    collector.record_counter(f"{name}_calls", 1, tags)
                    collector.record_counter(f"{name}_errors", 1, tags)
                    raise
                    
        return wrapper
    return decorator
