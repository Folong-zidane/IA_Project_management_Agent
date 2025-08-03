"""
Health checking system for monitoring agent and system health.
"""

import asyncio
import time
import threading
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import logging
import json

logger = logging.getLogger(__name__)

class HealthStatus(Enum):
    """Health status levels."""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"

@dataclass
class HealthCheck:
    """Individual health check configuration."""
    name: str
    check_function: Callable
    interval_seconds: float = 60.0
    timeout_seconds: float = 30.0
    critical_threshold: int = 3  # Consecutive failures before critical
    warning_threshold: int = 1   # Consecutive failures before warning
    enabled: bool = True
    tags: Dict[str, str] = field(default_factory=dict)

@dataclass
class HealthResult:
    """Result of a health check."""
    check_name: str
    status: HealthStatus
    message: str
    timestamp: datetime
    duration_seconds: float
    details: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None

@dataclass
class ComponentHealth:
    """Health status of a system component."""
    component_name: str
    status: HealthStatus
    last_check: datetime
    consecutive_failures: int = 0
    consecutive_successes: int = 0
    total_checks: int = 0
    total_failures: int = 0
    last_success: Optional[datetime] = None
    last_failure: Optional[datetime] = None
    recent_results: List[HealthResult] = field(default_factory=list)

class HealthChecker:
    """System health monitoring and checking."""
    
    def __init__(self, max_history: int = 1000):
        self.max_history = max_history
        self.checks: Dict[str, HealthCheck] = {}
        self.component_health: Dict[str, ComponentHealth] = {}
        self.results_history: List[HealthResult] = []
        self.running = False
        self.check_threads: Dict[str, threading.Thread] = {}
        self.lock = threading.Lock()
        
        # Alert callbacks
        self.alert_callbacks: List[Callable] = []
        
        # Register default health checks
        self._register_default_checks()
        
    def _register_default_checks(self):
        """Register default system health checks."""
        
        # System resource checks
        self.register_check(
            "system_cpu",
            self._check_cpu_usage,
            interval_seconds=30.0,
            tags={"category": "system", "resource": "cpu"}
        )
        
        self.register_check(
            "system_memory", 
            self._check_memory_usage,
            interval_seconds=30.0,
            tags={"category": "system", "resource": "memory"}
        )
        
        self.register_check(
            "system_disk",
            self._check_disk_usage,
            interval_seconds=60.0,
            tags={"category": "system", "resource": "disk"}
        )
        
        # Database connectivity
        self.register_check(
            "database_connection",
            self._check_database_connection,
            interval_seconds=60.0,
            tags={"category": "database"}
        )
        
    def register_check(self, name: str, check_function: Callable, 
                      interval_seconds: float = 60.0, timeout_seconds: float = 30.0,
                      critical_threshold: int = 3, warning_threshold: int = 1,
                      enabled: bool = True, tags: Optional[Dict[str, str]] = None):
        """Register a new health check."""
        
        check = HealthCheck(
            name=name,
            check_function=check_function,
            interval_seconds=interval_seconds,
            timeout_seconds=timeout_seconds,
            critical_threshold=critical_threshold,
            warning_threshold=warning_threshold,
            enabled=enabled,
            tags=tags or {}
        )
        
        with self.lock:
            self.checks[name] = check
            if name not in self.component_health:
                self.component_health[name] = ComponentHealth(
                    component_name=name,
                    status=HealthStatus.UNKNOWN,
                    last_check=datetime.now()
                )
                
        logger.info(f"Registered health check: {name}")
        
    def unregister_check(self, name: str):
        """Unregister a health check."""
        with self.lock:
            if name in self.checks:
                del self.checks[name]
            if name in self.component_health:
                del self.component_health[name]
                
        # Stop thread if running
        if name in self.check_threads:
            # Thread will stop on next iteration when check is not found
            pass
            
        logger.info(f"Unregistered health check: {name}")
        
    def start_monitoring(self):
        """Start health monitoring for all registered checks."""
        if self.running:
            return
            
        self.running = True
        
        # Start a thread for each enabled check
        for name, check in self.checks.items():
            if check.enabled:
                thread = threading.Thread(
                    target=self._check_loop,
                    args=(name,),
                    daemon=True,
                    name=f"HealthCheck-{name}"
                )
                self.check_threads[name] = thread
                thread.start()
                
        logger.info(f"Started health monitoring for {len(self.check_threads)} checks")
        
    def stop_monitoring(self):
        """Stop health monitoring."""
        self.running = False
        
        # Wait for threads to finish
        for thread in self.check_threads.values():
            thread.join(timeout=5.0)
            
        self.check_threads.clear()
        logger.info("Stopped health monitoring")
        
    def _check_loop(self, check_name: str):
        """Main loop for individual health check."""
        while self.running:
            try:
                if check_name not in self.checks:
                    break
                    
                check = self.checks[check_name]
                if not check.enabled:
                    time.sleep(check.interval_seconds)
                    continue
                    
                # Perform the health check
                result = self._perform_check(check)
                
                # Update component health
                self._update_component_health(result)
                
                # Store result
                with self.lock:
                    self.results_history.append(result)
                    if len(self.results_history) > self.max_history:
                        self.results_history = self.results_history[-self.max_history:]
                        
                # Check for alerts
                self._check_alerts(result)
                
                time.sleep(check.interval_seconds)
                
            except Exception as e:
                logger.error(f"Error in health check loop for {check_name}: {e}")
                time.sleep(30.0)  # Wait before retrying
                
    def _perform_check(self, check: HealthCheck) -> HealthResult:
        """Perform a single health check."""
        start_time = time.time()
        
        try:
            # Run the check function with timeout
            result = self._run_with_timeout(
                check.check_function,
                check.timeout_seconds
            )
            
            duration = time.time() - start_time
            
            if isinstance(result, dict):
                status = HealthStatus(result.get('status', 'unknown'))
                message = result.get('message', 'Check completed')
                details = result.get('details', {})
                error = result.get('error')
            else:
                # Assume boolean result
                status = HealthStatus.HEALTHY if result else HealthStatus.CRITICAL
                message = "Check passed" if result else "Check failed"
                details = {}
                error = None
                
            return HealthResult(
                check_name=check.name,
                status=status,
                message=message,
                timestamp=datetime.now(),
                duration_seconds=duration,
                details=details,
                error=error
            )
            
        except TimeoutError:
            return HealthResult(
                check_name=check.name,
                status=HealthStatus.CRITICAL,
                message=f"Check timed out after {check.timeout_seconds} seconds",
                timestamp=datetime.now(),
                duration_seconds=check.timeout_seconds,
                error="Timeout"
            )
            
        except Exception as e:
            return HealthResult(
                check_name=check.name,
                status=HealthStatus.CRITICAL,
                message=f"Check failed with error: {str(e)}",
                timestamp=datetime.now(),
                duration_seconds=time.time() - start_time,
                error=str(e)
            )
            
    def _run_with_timeout(self, func: Callable, timeout_seconds: float):
        """Run a function with timeout."""
        import signal
        
        def timeout_handler(signum, frame):
            raise TimeoutError("Function call timed out")
            
        # Set up timeout (Unix only)
        try:
            old_handler = signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(int(timeout_seconds))
            
            try:
                result = func()
                return result
            finally:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, old_handler)
                
        except AttributeError:
            # Windows doesn't have SIGALRM, just run without timeout
            return func()
            
    def _update_component_health(self, result: HealthResult):
        """Update component health based on check result."""
        with self.lock:
            if result.check_name not in self.component_health:
                self.component_health[result.check_name] = ComponentHealth(
                    component_name=result.check_name,
                    status=HealthStatus.UNKNOWN,
                    last_check=datetime.now()
                )
                
            health = self.component_health[result.check_name]
            health.last_check = result.timestamp
            health.total_checks += 1
            
            # Add to recent results
            health.recent_results.append(result)
            if len(health.recent_results) > 50:  # Keep last 50 results
                health.recent_results = health.recent_results[-50:]
                
            if result.status == HealthStatus.HEALTHY:
                health.consecutive_failures = 0
                health.consecutive_successes += 1
                health.last_success = result.timestamp
                health.status = HealthStatus.HEALTHY
                
            else:
                health.consecutive_successes = 0
                health.consecutive_failures += 1
                health.total_failures += 1
                health.last_failure = result.timestamp
                
                # Determine status based on thresholds
                check = self.checks[result.check_name]
                if health.consecutive_failures >= check.critical_threshold:
                    health.status = HealthStatus.CRITICAL
                elif health.consecutive_failures >= check.warning_threshold:
                    health.status = HealthStatus.WARNING
                else:
                    health.status = result.status
                    
    def _check_alerts(self, result: HealthResult):
        """Check if alerts should be triggered."""
        if result.status in [HealthStatus.WARNING, HealthStatus.CRITICAL]:
            for callback in self.alert_callbacks:
                try:
                    callback("health_alert", result.status.value, result)
                except Exception as e:
                    logger.error(f"Error in health alert callback: {e}")
                    
    def add_alert_callback(self, callback: Callable):
        """Add callback for health alerts."""
        self.alert_callbacks.append(callback)
        
    def get_overall_health(self) -> HealthStatus:
        """Get overall system health status."""
        with self.lock:
            if not self.component_health:
                return HealthStatus.UNKNOWN
                
            statuses = [h.status for h in self.component_health.values()]
            
            if HealthStatus.CRITICAL in statuses:
                return HealthStatus.CRITICAL
            elif HealthStatus.WARNING in statuses:
                return HealthStatus.WARNING
            elif HealthStatus.HEALTHY in statuses:
                return HealthStatus.HEALTHY
            else:
                return HealthStatus.UNKNOWN
                
    def get_component_health(self, component_name: Optional[str] = None) -> Dict[str, ComponentHealth]:
        """Get health status for components."""
        with self.lock:
            if component_name:
                return {component_name: self.component_health.get(component_name)}
            return dict(self.component_health)
            
    def get_health_summary(self) -> Dict[str, Any]:
        """Get comprehensive health summary."""
        with self.lock:
            overall_status = self.get_overall_health()
            
            summary = {
                "overall_status": overall_status.value,
                "total_checks": len(self.checks),
                "enabled_checks": sum(1 for c in self.checks.values() if c.enabled),
                "components": {},
                "recent_failures": []
            }
            
            # Component summaries
            for name, health in self.component_health.items():
                summary["components"][name] = {
                    "status": health.status.value,
                    "last_check": health.last_check.isoformat(),
                    "consecutive_failures": health.consecutive_failures,
                    "total_checks": health.total_checks,
                    "failure_rate": health.total_failures / health.total_checks if health.total_checks > 0 else 0,
                    "last_success": health.last_success.isoformat() if health.last_success else None,
                    "last_failure": health.last_failure.isoformat() if health.last_failure else None
                }
                
            # Recent failures
            recent_failures = [
                r for r in self.results_history[-100:]  # Last 100 results
                if r.status != HealthStatus.HEALTHY
            ]
            
            summary["recent_failures"] = [
                {
                    "check_name": r.check_name,
                    "status": r.status.value,
                    "message": r.message,
                    "timestamp": r.timestamp.isoformat(),
                    "error": r.error
                }
                for r in recent_failures[-10:]  # Last 10 failures
            ]
            
            return summary
            
    # Default health check implementations
    def _check_cpu_usage(self) -> Dict[str, Any]:
        """Check CPU usage."""
        try:
            import psutil
            cpu_percent = psutil.cpu_percent(interval=1)
            
            if cpu_percent > 90:
                return {
                    "status": "critical",
                    "message": f"CPU usage critical: {cpu_percent:.1f}%",
                    "details": {"cpu_percent": cpu_percent}
                }
            elif cpu_percent > 80:
                return {
                    "status": "warning", 
                    "message": f"CPU usage high: {cpu_percent:.1f}%",
                    "details": {"cpu_percent": cpu_percent}
                }
            else:
                return {
                    "status": "healthy",
                    "message": f"CPU usage normal: {cpu_percent:.1f}%",
                    "details": {"cpu_percent": cpu_percent}
                }
        except Exception as e:
            return {
                "status": "critical",
                "message": f"Failed to check CPU usage: {e}",
                "error": str(e)
            }
            
    def _check_memory_usage(self) -> Dict[str, Any]:
        """Check memory usage."""
        try:
            import psutil
            memory = psutil.virtual_memory()
            
            if memory.percent > 95:
                return {
                    "status": "critical",
                    "message": f"Memory usage critical: {memory.percent:.1f}%",
                    "details": {"memory_percent": memory.percent, "available_gb": memory.available / (1024**3)}
                }
            elif memory.percent > 85:
                return {
                    "status": "warning",
                    "message": f"Memory usage high: {memory.percent:.1f}%", 
                    "details": {"memory_percent": memory.percent, "available_gb": memory.available / (1024**3)}
                }
            else:
                return {
                    "status": "healthy",
                    "message": f"Memory usage normal: {memory.percent:.1f}%",
                    "details": {"memory_percent": memory.percent, "available_gb": memory.available / (1024**3)}
                }
        except Exception as e:
            return {
                "status": "critical",
                "message": f"Failed to check memory usage: {e}",
                "error": str(e)
            }
            
    def _check_disk_usage(self) -> Dict[str, Any]:
        """Check disk usage."""
        try:
            import psutil
            disk = psutil.disk_usage('/')
            
            if disk.percent > 95:
                return {
                    "status": "critical",
                    "message": f"Disk usage critical: {disk.percent:.1f}%",
                    "details": {"disk_percent": disk.percent, "free_gb": disk.free / (1024**3)}
                }
            elif disk.percent > 85:
                return {
                    "status": "warning",
                    "message": f"Disk usage high: {disk.percent:.1f}%",
                    "details": {"disk_percent": disk.percent, "free_gb": disk.free / (1024**3)}
                }
            else:
                return {
                    "status": "healthy", 
                    "message": f"Disk usage normal: {disk.percent:.1f}%",
                    "details": {"disk_percent": disk.percent, "free_gb": disk.free / (1024**3)}
                }
        except Exception as e:
            return {
                "status": "critical",
                "message": f"Failed to check disk usage: {e}",
                "error": str(e)
            }
            
    def _check_database_connection(self) -> Dict[str, Any]:
        """Check database connectivity."""
        try:
            # This would be implemented based on your database setup
            # For now, return a placeholder
            return {
                "status": "healthy",
                "message": "Database connection check not implemented",
                "details": {}
            }
        except Exception as e:
            return {
                "status": "critical",
                "message": f"Database connection failed: {e}",
                "error": str(e)
            }
