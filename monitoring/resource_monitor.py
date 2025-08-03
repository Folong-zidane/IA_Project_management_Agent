"""
Resource monitoring for system resources and agent resource usage.
"""

import psutil
import threading
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import deque
import logging

logger = logging.getLogger(__name__)

@dataclass
class ResourceSnapshot:
    """Snapshot of system resources at a point in time."""
    timestamp: datetime
    cpu_percent: float
    memory_percent: float
    memory_used_gb: float
    memory_available_gb: float
    disk_percent: float
    disk_used_gb: float
    disk_free_gb: float
    network_bytes_sent: int = 0
    network_bytes_recv: int = 0
    process_count: int = 0
    thread_count: int = 0

@dataclass
class ProcessInfo:
    """Information about a specific process."""
    pid: int
    name: str
    cpu_percent: float
    memory_percent: float
    memory_mb: float
    status: str
    create_time: datetime
    threads: int = 0

class ResourceMonitor:
    """Monitors system resources and process usage."""
    
    def __init__(self, history_size: int = 1000, sample_interval: float = 5.0):
        self.history_size = history_size
        self.sample_interval = sample_interval
        self.snapshots: deque = deque(maxlen=history_size)
        self.process_history: Dict[int, List[ProcessInfo]] = {}
        self.monitoring = False
        self.monitor_thread = None
        self.lock = threading.Lock()
        self.start_time = datetime.now()
        
        # Thresholds for alerts
        self.cpu_threshold = 80.0
        self.memory_threshold = 85.0
        self.disk_threshold = 90.0
        
        # Alert callbacks
        self.alert_callbacks: List[callable] = []
        
    def add_alert_callback(self, callback: callable):
        """Add a callback function for resource alerts."""
        self.alert_callbacks.append(callback)
        
    def start_monitoring(self):
        """Start continuous resource monitoring."""
        if self.monitoring:
            return
            
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("Resource monitoring started")
        
    def stop_monitoring(self):
        """Stop continuous resource monitoring."""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5.0)
        logger.info("Resource monitoring stopped")
        
    def _monitor_loop(self):
        """Main monitoring loop."""
        while self.monitoring:
            try:
                snapshot = self._take_snapshot()
                
                with self.lock:
                    self.snapshots.append(snapshot)
                    
                # Check for alerts
                self._check_alerts(snapshot)
                
                time.sleep(self.sample_interval)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(self.sample_interval)
                
    def _take_snapshot(self) -> ResourceSnapshot:
        """Take a snapshot of current system resources."""
        try:
            # CPU and Memory
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            # Disk usage
            disk = psutil.disk_usage('/')
            
            # Network stats
            network = psutil.net_io_counters()
            
            # Process count
            process_count = len(psutil.pids())
            
            # Thread count (approximate)
            thread_count = sum(p.num_threads() for p in psutil.process_iter(['num_threads']) 
                             if p.info['num_threads'] is not None)
            
            return ResourceSnapshot(
                timestamp=datetime.now(),
                cpu_percent=cpu_percent,
                memory_percent=memory.percent,
                memory_used_gb=memory.used / (1024**3),
                memory_available_gb=memory.available / (1024**3),
                disk_percent=disk.percent,
                disk_used_gb=disk.used / (1024**3),
                disk_free_gb=disk.free / (1024**3),
                network_bytes_sent=network.bytes_sent,
                network_bytes_recv=network.bytes_recv,
                process_count=process_count,
                thread_count=thread_count
            )
            
        except Exception as e:
            logger.error(f"Error taking resource snapshot: {e}")
            return ResourceSnapshot(
                timestamp=datetime.now(),
                cpu_percent=0.0,
                memory_percent=0.0,
                memory_used_gb=0.0,
                memory_available_gb=0.0,
                disk_percent=0.0,
                disk_used_gb=0.0,
                disk_free_gb=0.0
            )
            
    def _check_alerts(self, snapshot: ResourceSnapshot):
        """Check for resource threshold alerts."""
        alerts = []
        
        if snapshot.cpu_percent > self.cpu_threshold:
            alerts.append(f"High CPU usage: {snapshot.cpu_percent:.1f}%")
            
        if snapshot.memory_percent > self.memory_threshold:
            alerts.append(f"High memory usage: {snapshot.memory_percent:.1f}%")
            
        if snapshot.disk_percent > self.disk_threshold:
            alerts.append(f"High disk usage: {snapshot.disk_percent:.1f}%")
            
        # Trigger alert callbacks
        for alert in alerts:
            for callback in self.alert_callbacks:
                try:
                    callback("resource_alert", alert, snapshot)
                except Exception as e:
                    logger.error(f"Error in alert callback: {e}")
                    
    def get_current_snapshot(self) -> ResourceSnapshot:
        """Get current resource snapshot."""
        return self._take_snapshot()
        
    def get_snapshots(self, since: datetime = None, limit: int = None) -> List[ResourceSnapshot]:
        """Get historical resource snapshots."""
        with self.lock:
            snapshots = list(self.snapshots)
            
        if since:
            snapshots = [s for s in snapshots if s.timestamp >= since]
            
        if limit:
            snapshots = snapshots[-limit:]
            
        return snapshots
        
    def get_resource_stats(self, duration: timedelta = None) -> Dict[str, Any]:
        """Get resource statistics over a time period."""
        if duration is None:
            duration = timedelta(hours=1)
            
        since = datetime.now() - duration
        snapshots = self.get_snapshots(since=since)
        
        if not snapshots:
            return {}
            
        cpu_values = [s.cpu_percent for s in snapshots]
        memory_values = [s.memory_percent for s in snapshots]
        disk_values = [s.disk_percent for s in snapshots]
        
        return {
            "duration_minutes": duration.total_seconds() / 60,
            "sample_count": len(snapshots),
            "cpu": {
                "current": cpu_values[-1] if cpu_values else 0,
                "average": sum(cpu_values) / len(cpu_values) if cpu_values else 0,
                "min": min(cpu_values) if cpu_values else 0,
                "max": max(cpu_values) if cpu_values else 0
            },
            "memory": {
                "current": memory_values[-1] if memory_values else 0,
                "average": sum(memory_values) / len(memory_values) if memory_values else 0,
                "min": min(memory_values) if memory_values else 0,
                "max": max(memory_values) if memory_values else 0
            },
            "disk": {
                "current": disk_values[-1] if disk_values else 0,
                "average": sum(disk_values) / len(disk_values) if disk_values else 0,
                "min": min(disk_values) if disk_values else 0,
                "max": max(disk_values) if disk_values else 0
            }
        }
        
    def get_process_info(self, pid: int = None) -> List[ProcessInfo]:
        """Get information about running processes."""
        processes = []
        
        try:
            if pid:
                # Get specific process
                process = psutil.Process(pid)
                processes.append(self._process_to_info(process))
            else:
                # Get all processes
                for process in psutil.process_iter(['pid', 'name', 'cpu_percent', 
                                                 'memory_percent', 'memory_info', 
                                                 'status', 'create_time', 'num_threads']):
                    try:
                        processes.append(self._process_to_info(process))
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
                        
        except Exception as e:
            logger.error(f"Error getting process info: {e}")
            
        return processes
        
    def _process_to_info(self, process) -> ProcessInfo:
        """Convert psutil process to ProcessInfo."""
        info = process.info if hasattr(process, 'info') else process.as_dict()
        
        return ProcessInfo(
            pid=info['pid'],
            name=info['name'] or 'Unknown',
            cpu_percent=info.get('cpu_percent', 0.0) or 0.0,
            memory_percent=info.get('memory_percent', 0.0) or 0.0,
            memory_mb=info.get('memory_info', {}).get('rss', 0) / (1024*1024) if info.get('memory_info') else 0,
            status=info.get('status', 'unknown'),
            create_time=datetime.fromtimestamp(info.get('create_time', 0)) if info.get('create_time') else datetime.now(),
            threads=info.get('num_threads', 0) or 0
        )
        
    def get_top_processes(self, by: str = "cpu", limit: int = 10) -> List[ProcessInfo]:
        """Get top processes by CPU or memory usage."""
        processes = self.get_process_info()
        
        if by.lower() == "cpu":
            processes.sort(key=lambda p: p.cpu_percent, reverse=True)
        elif by.lower() == "memory":
            processes.sort(key=lambda p: p.memory_percent, reverse=True)
        else:
            raise ValueError("Sort by must be 'cpu' or 'memory'")
            
        return processes[:limit]
        
    def set_thresholds(self, cpu: float = None, memory: float = None, disk: float = None):
        """Set alert thresholds."""
        if cpu is not None:
            self.cpu_threshold = cpu
        if memory is not None:
            self.memory_threshold = memory
        if disk is not None:
            self.disk_threshold = disk
            
        logger.info(f"Thresholds updated: CPU={self.cpu_threshold}%, "
                   f"Memory={self.memory_threshold}%, Disk={self.disk_threshold}%")
        
    def get_system_info(self) -> Dict[str, Any]:
        """Get general system information."""
        try:
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            uptime = datetime.now() - boot_time
            
            return {
                "platform": psutil.WINDOWS if psutil.WINDOWS else "Unix-like",
                "cpu_count": psutil.cpu_count(),
                "cpu_count_logical": psutil.cpu_count(logical=True),
                "memory_total_gb": psutil.virtual_memory().total / (1024**3),
                "disk_total_gb": psutil.disk_usage('/').total / (1024**3),
                "boot_time": boot_time.isoformat(),
                "uptime_hours": uptime.total_seconds() / 3600,
                "monitoring_uptime_hours": (datetime.now() - self.start_time).total_seconds() / 3600
            }
        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            return {}
