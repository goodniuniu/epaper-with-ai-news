#!/usr/bin/env python3
"""
System Health Monitor
Comprehensive monitoring for AI News E-paper Display System
"""

import psutil
import socket
import time
import logging
import json
import threading
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, asdict
from pathlib import Path
import requests
import subprocess

from config import Config
from network_detector import NetworkDetector
from multi_level_cache import MultiLevelCache

logger = logging.getLogger(__name__)

@dataclass
class HealthMetric:
    """Individual health metric"""
    name: str
    value: Any
    unit: str
    status: str  # 'healthy', 'warning', 'critical'
    threshold_warning: Any
    threshold_critical: Any
    last_check: datetime
    description: str

@dataclass
class SystemHealthStatus:
    """Overall system health status"""
    overall_status: str  # 'healthy', 'warning', 'critical', 'offline'
    timestamp: datetime
    uptime_seconds: float
    metrics: Dict[str, HealthMetric]
    services: Dict[str, Dict[str, Any]]
    alerts: List[Dict[str, Any]]
    recommendations: List[str]

class HealthMonitor:
    """System health monitoring service"""

    def __init__(self, config: Config):
        self.config = config
        self.start_time = time.time()
        self.metrics: Dict[str, HealthMetric] = {}
        self.alerts: List[Dict[str, Any]] = []
        self.recommendations: List[str] = []

        # External dependencies
        self.network_detector = NetworkDetector()
        self.cache: Optional[MultiLevelCache] = None

        # Monitoring configuration
        self.check_interval = 60  # seconds
        self.alert_history_size = 100
        self.metrics_history_size = 1000

        # History storage
        self.metrics_history: List[Dict[str, Any]] = []
        self.alert_history: List[Dict[str, Any]] = []

        # Alert callbacks
        self.alert_callbacks: List[Callable] = []

        # Monitoring thread
        self.monitoring_thread: Optional[threading.Thread] = None
        self.stop_monitoring = threading.Event()

        # Health status file
        self.health_file = Path("data/health_status.json")
        self.health_file.parent.mkdir(exist_ok=True)

        logger.info("System health monitor initialized")

    def start_monitoring(self):
        """Start continuous health monitoring"""
        if self.monitoring and self.monitoring_thread.is_alive():
            logger.warning("Health monitoring is already running")
            return

        self.stop_monitoring.clear()
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        logger.info("Health monitoring started")

    def stop_monitoring_service(self):
        """Stop health monitoring"""
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.stop_monitoring.set()
            self.monitoring_thread.join(timeout=5)
            logger.info("Health monitoring stopped")

    @property
    def monitoring(self) -> bool:
        """Check if monitoring is active"""
        return self.monitoring_thread and self.monitoring_thread.is_alive()

    def set_cache(self, cache: MultiLevelCache):
        """Set cache reference for monitoring"""
        self.cache = cache

    def add_alert_callback(self, callback: Callable):
        """Add callback for alert notifications"""
        self.alert_callbacks.append(callback)

    def _monitoring_loop(self):
        """Main monitoring loop"""
        logger.info("Health monitoring loop started")

        while not self.stop_monitoring.wait(self.check_interval):
            try:
                self.perform_health_check()
            except Exception as e:
                logger.error(f"Health check failed: {e}")

        logger.info("Health monitoring loop stopped")

    def perform_health_check(self) -> SystemHealthStatus:
        """Perform comprehensive health check"""
        start_time = time.time()

        # Clear previous alerts and recommendations
        self.alerts.clear()
        self.recommendations.clear()

        # Check system metrics
        self._check_system_metrics()

        # Check network connectivity
        self._check_network_connectivity()

        # Check disk space
        self._check_disk_space()

        # Check memory usage
        self._check_memory_usage()

        # Check CPU usage
        self._check_cpu_usage()

        # Check services
        self._check_services()

        # Check cache health
        if self.cache:
            self._check_cache_health()

        # Check application-specific metrics
        self._check_application_metrics()

        # Determine overall status
        overall_status = self._determine_overall_status()

        # Create health status
        health_status = SystemHealthStatus(
            overall_status=overall_status,
            timestamp=datetime.now(),
            uptime_seconds=time.time() - self.start_time,
            metrics=self.metrics.copy(),
            services=self._get_service_status(),
            alerts=self.alerts.copy(),
            recommendations=self.recommendations.copy()
        )

        # Save health status
        self._save_health_status(health_status)

        # Trigger alerts if needed
        if self.alerts:
            self._trigger_alerts(self.alerts)

        # Log check completion
        check_time = time.time() - start_time
        logger.info(f"Health check completed in {check_time:.1f}s - Status: {overall_status}")

        return health_status

    def _check_system_metrics(self):
        """Check basic system metrics"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            self.metrics['cpu_usage'] = HealthMetric(
                name='cpu_usage',
                value=cpu_percent,
                unit='percent',
                status='healthy' if cpu_percent < 70 else 'warning' if cpu_percent < 90 else 'critical',
                threshold_warning=70,
                threshold_critical=90,
                last_check=datetime.now(),
                description='CPU usage percentage'
            )

            # Memory usage
            memory = psutil.virtual_memory()
            self.metrics['memory_usage'] = HealthMetric(
                name='memory_usage',
                value=memory.percent,
                unit='percent',
                status='healthy' if memory.percent < 80 else 'warning' if memory.percent < 95 else 'critical',
                threshold_warning=80,
                threshold_critical=95,
                last_check=datetime.now(),
                description='Memory usage percentage'
            )

            # Load average
            load_avg = psutil.getloadavg()[0]  # 1-minute average
            cpu_count = psutil.cpu_count()
            load_percentage = (load_avg / cpu_count) * 100

            self.metrics['load_average'] = HealthMetric(
                name='load_average',
                value=load_avg,
                unit='load',
                status='healthy' if load_percentage < 70 else 'warning' if load_percentage < 90 else 'critical',
                threshold_warning=cpu_count * 0.7,
                threshold_critical=cpu_count * 0.9,
                last_check=datetime.now(),
                description='System load average (1 minute)'
            )

        except Exception as e:
            logger.error(f"Failed to check system metrics: {e}")
            self._add_alert('system_metrics', 'error', f"Failed to check system metrics: {e}")

    def _check_network_connectivity(self):
        """Check network connectivity"""
        try:
            network_status = self.network_detector.get_network_status(force_check=True)

            self.metrics['network_status'] = HealthMetric(
                name='network_status',
                value=network_status['overall_status'],
                unit='status',
                status='healthy' if network_status['internet_available'] else 'warning',
                threshold_warning='offline',
                threshold_critical='offline',
                last_check=datetime.now(),
                description='Network connectivity status'
            )

            # Connection quality
            quality = self.network_detector.get_connection_quality()
            quality_score = {'good': 100, 'fair': 70, 'poor': 40, 'offline': 0}.get(quality, 0)

            self.metrics['connection_quality'] = HealthMetric(
                name='connection_quality',
                value=quality,
                unit='quality',
                status='healthy' if quality in ['good', 'fair'] else 'warning',
                threshold_warning='poor',
                threshold_critical='offline',
                last_check=datetime.now(),
                description='Network connection quality'
            )

        except Exception as e:
            logger.error(f"Failed to check network connectivity: {e}")
            self._add_alert('network', 'error', f"Network check failed: {e}")

    def _check_disk_space(self):
        """Check disk space usage"""
        try:
            disk_usage = psutil.disk_usage('/')
            disk_percent = (disk_usage.used / disk_usage.total) * 100

            self.metrics['disk_usage'] = HealthMetric(
                name='disk_usage',
                value=disk_percent,
                unit='percent',
                status='healthy' if disk_percent < 80 else 'warning' if disk_percent < 95 else 'critical',
                threshold_warning=80,
                threshold_critical=95,
                last_check=datetime.now(),
                description='Disk usage percentage'
            )

            # Free space in GB
            free_gb = disk_usage.free / (1024**3)

            self.metrics['free_space'] = HealthMetric(
                name='free_space',
                value=free_gb,
                unit='GB',
                status='healthy' if free_gb > 1 else 'warning' if free_gb > 0.5 else 'critical',
                threshold_warning=1,
                threshold_critical=0.5,
                last_check=datetime.now(),
                description='Free disk space in GB'
            )

        except Exception as e:
            logger.error(f"Failed to check disk space: {e}")
            self._add_alert('disk', 'error', f"Disk space check failed: {e}")

    def _check_memory_usage(self):
        """Check detailed memory usage"""
        try:
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()

            # Available memory in MB
            available_mb = memory.available / (1024**2)

            self.metrics['available_memory'] = HealthMetric(
                name='available_memory',
                value=available_mb,
                unit='MB',
                status='healthy' if available_mb > 100 else 'warning' if available_mb > 50 else 'critical',
                threshold_warning=100,
                threshold_critical=50,
                last_check=datetime.now(),
                description='Available memory in MB'
            )

            # Swap usage
            self.metrics['swap_usage'] = HealthMetric(
                name='swap_usage',
                value=swap.percent,
                unit='percent',
                status='healthy' if swap.percent < 50 else 'warning' if swap.percent < 80 else 'critical',
                threshold_warning=50,
                threshold_critical=80,
                last_check=datetime.now(),
                description='Swap memory usage percentage'
            )

        except Exception as e:
            logger.error(f"Failed to check memory usage: {e}")
            self._add_alert('memory', 'error', f"Memory check failed: {e}")

    def _check_cpu_usage(self):
        """Check detailed CPU usage"""
        try:
            # CPU temperature (if available)
            try:
                temp_sensors = psutil.sensors_temperatures()
                if temp_sensors:
                    for name, entries in temp_sensors.items():
                        for entry in entries:
                            if entry.current:
                                self.metrics[f'cpu_temp_{name}'] = HealthMetric(
                                    name=f'cpu_temp_{name}',
                                    value=entry.current,
                                    unit='°C',
                                    status='healthy' if entry.current < 70 else 'warning' if entry.current < 85 else 'critical',
                                    threshold_warning=70,
                                    threshold_critical=85,
                                    last_check=datetime.now(),
                                    description=f'CPU temperature - {name}'
                                )
            except AttributeError:
                # Temperature sensors not available
                pass

            # Process count
            process_count = len(psutil.pids())
            self.metrics['process_count'] = HealthMetric(
                name='process_count',
                value=process_count,
                unit='count',
                status='healthy' if process_count < 200 else 'warning' if process_count < 300 else 'critical',
                threshold_warning=200,
                threshold_critical=300,
                last_check=datetime.now(),
                description='Number of running processes'
            )

        except Exception as e:
            logger.error(f"Failed to check CPU usage: {e}")
            self._add_alert('cpu', 'error', f"CPU check failed: {e}")

    def _check_services(self):
        """Check critical services"""
        services_to_check = [
            {'name': 'ssh', 'service': 'ssh', 'port': 22},
            {'name': 'http', 'service': None, 'port': 80},
            {'name': 'https', 'service': None, 'port': 443},
        ]

        for service_info in services_to_check:
            try:
                if service_info['port']:
                    # Check if port is open
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(1)
                    result = sock.connect_ex(('localhost', service_info['port']))
                    sock.close()

                    status = 'healthy' if result == 0 else 'warning'
                else:
                    status = 'unknown'

                # Store service status (simplified for this example)
                self.metrics[f'service_{service_info["name"]}'] = HealthMetric(
                    name=f'service_{service_info["name"]}',
                    value=status,
                    unit='status',
                    status=status,
                    threshold_warning='warning',
                    threshold_critical='critical',
                    last_check=datetime.now(),
                    description=f'{service_info["name"]} service status'
                )

            except Exception as e:
                logger.error(f"Failed to check service {service_info['name']}: {e}")

    def _check_cache_health(self):
        """Check cache system health"""
        if not self.cache:
            return

        try:
            cache_stats = self.cache.get_stats()
            cache_health = self.cache.health_check()

            # Cache hit rate
            hit_rate = cache_stats['stats']['hit_rate']
            self.metrics['cache_hit_rate'] = HealthMetric(
                name='cache_hit_rate',
                value=hit_rate,
                unit='rate',
                status='healthy' if hit_rate > 0.5 else 'warning' if hit_rate > 0.3 else 'critical',
                threshold_warning=0.3,
                threshold_critical=0.1,
                last_check=datetime.now(),
                description='Cache hit rate'
            )

            # Cache sizes
            for level in ['l1', 'l2', 'l3']:
                size_mb = cache_stats[level]['memory_mb'] if 'memory_mb' in cache_stats[level] else cache_stats[level]['disk_mb']
                self.metrics[f'cache_size_{level}'] = HealthMetric(
                    name=f'cache_size_{level}',
                    value=size_mb,
                    unit='MB',
                    status='healthy',  # Cache size is usually not critical
                    threshold_warning=500,
                    threshold_critical=1000,
                    last_check=datetime.now(),
                    description=f'Cache {level.upper()} size in MB'
                )

            # Add cache health recommendations
            if cache_health['recommendations']:
                self.recommendations.extend(cache_health['recommendations'])

        except Exception as e:
            logger.error(f"Failed to check cache health: {e}")
            self._add_alert('cache', 'error', f"Cache health check failed: {e}")

    def _check_application_metrics(self):
        """Check application-specific metrics"""
        try:
            # Uptime
            uptime_hours = (time.time() - self.start_time) / 3600
            self.metrics['uptime'] = HealthMetric(
                name='uptime',
                value=uptime_hours,
                unit='hours',
                status='healthy',  # Uptime is usually not a concern
                threshold_warning=24*7,  # 1 week
                threshold_critical=24*30,  # 1 month
                last_check=datetime.now(),
                description='Application uptime in hours'
            )

            # Check log file size
            log_file = Path(self.config.logging.logfile) if hasattr(self.config, 'logging') else None
            if log_file and log_file.exists():
                log_size_mb = log_file.stat().st_size / (1024**2)
                self.metrics['log_file_size'] = HealthMetric(
                    name='log_file_size',
                    value=log_size_mb,
                    unit='MB',
                    status='healthy' if log_size_mb < 10 else 'warning' if log_size_mb < 50 else 'critical',
                    threshold_warning=10,
                    threshold_critical=50,
                    last_check=datetime.now(),
                    description='Log file size in MB'
                )

                if log_size_mb > 10:
                    self.recommendations.append("Consider log rotation to manage log file size")

        except Exception as e:
            logger.error(f"Failed to check application metrics: {e}")

    def _determine_overall_status(self) -> str:
        """Determine overall system health status"""
        if not self.metrics:
            return 'unknown'

        statuses = [metric.status for metric in self.metrics.values()]

        if 'critical' in statuses:
            return 'critical'
        elif 'warning' in statuses:
            return 'warning'
        elif 'offline' in statuses:
            return 'offline'
        else:
            return 'healthy'

    def _get_service_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all services"""
        services = {}

        # Health monitor service
        services['health_monitor'] = {
            'status': 'running' if self.monitoring else 'stopped',
            'uptime': time.time() - self.start_time,
            'last_check': datetime.now().isoformat()
        }

        # Network detector
        try:
            network_status = self.network_detector.get_network_status()
            services['network_detector'] = {
                'status': 'running',
                'internet_available': network_status['internet_available'],
                'last_check': network_status['timestamp']
            }
        except:
            services['network_detector'] = {'status': 'error'}

        # Cache service
        if self.cache:
            try:
                cache_stats = self.cache.get_stats()
                services['cache'] = {
                    'status': 'running',
                    'hit_rate': cache_stats['stats']['hit_rate'],
                    'total_items': cache_stats['l1']['size'] + cache_stats['l2']['size'] + cache_stats['l3']['size']
                }
            except:
                services['cache'] = {'status': 'error'}

        return services

    def _add_alert(self, component: str, severity: str, message: str):
        """Add an alert"""
        alert = {
            'component': component,
            'severity': severity,
            'message': message,
            'timestamp': datetime.now().isoformat()
        }

        self.alerts.append(alert)

        # Add to history
        self.alert_history.append(alert.copy())
        if len(self.alert_history) > self.alert_history_size:
            self.alert_history.pop(0)

    def _trigger_alerts(self, alerts: List[Dict[str, Any]]):
        """Trigger alert notifications"""
        for alert in alerts:
            for callback in self.alert_callbacks:
                try:
                    callback(alert)
                except Exception as e:
                    logger.error(f"Alert callback failed: {e}")

    def _save_health_status(self, health_status: SystemHealthStatus):
        """Save health status to file"""
        try:
            # Convert to JSON-serializable format
            health_data = {
                'overall_status': health_status.overall_status,
                'timestamp': health_status.timestamp.isoformat(),
                'uptime_seconds': health_status.uptime_seconds,
                'metrics': {name: asdict(metric) for name, metric in health_status.metrics.items()},
                'services': health_status.services,
                'alerts': health_status.alerts,
                'recommendations': health_status.recommendations
            }

            with open(self.health_file, 'w', encoding='utf-8') as f:
                json.dump(health_data, f, ensure_ascii=False, indent=2, default=str)

        except Exception as e:
            logger.error(f"Failed to save health status: {e}")

    def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary for quick display"""
        if not self.metrics:
            return {'status': 'unknown', 'message': 'No health data available'}

        overall_status = self._determine_overall_status()

        # Count metrics by status
        status_counts = {}
        for metric in self.metrics.values():
            status_counts[metric.status] = status_counts.get(metric.status, 0) + 1

        summary = {
            'status': overall_status,
            'timestamp': datetime.now().isoformat(),
            'uptime_hours': (time.time() - self.start_time) / 3600,
            'metrics_count': len(self.metrics),
            'status_counts': status_counts,
            'active_alerts': len(self.alerts),
            'recommendations_count': len(self.recommendations)
        }

        # Add key metrics
        key_metrics = ['cpu_usage', 'memory_usage', 'disk_usage', 'network_status']
        summary['key_metrics'] = {}
        for metric_name in key_metrics:
            if metric_name in self.metrics:
                metric = self.metrics[metric_name]
                summary['key_metrics'][metric_name] = {
                    'value': metric.value,
                    'unit': metric.unit,
                    'status': metric.status
                }

        return summary

    def get_detailed_health_report(self) -> SystemHealthStatus:
        """Get detailed health report"""
        return self.perform_health_check()

    def get_health_history(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get health history for the specified time period"""
        # This is a placeholder - in a real implementation, you would
        # store historical data in a database or time-series storage
        return []

    def create_health_dashboard_image(self) -> Optional['Image.Image']:
        """Create a health dashboard image for display"""
        try:
            from PIL import Image, ImageDraw, ImageFont

            # Create a simple health dashboard
            image = Image.new('1', (240, 360), 'white')
            draw = ImageDraw.Draw(image)

            # Title
            title = "📊 系统健康"
            draw.text((10, 10), title, fill='black')

            # Overall status
            summary = self.get_health_summary()
            status_text = f"状态: {summary['status']}"
            draw.text((10, 40), status_text, fill='black')

            # Key metrics
            y = 70
            for name, metric in summary['key_metrics'].items():
                metric_text = f"{name}: {metric['value']}{metric['unit']}"
                draw.text((10, y), metric_text, fill='black')
                y += 20

            # Alerts
            if summary['active_alerts'] > 0:
                alert_text = f"⚠️  {summary['active_alerts']} 个告警"
                draw.text((10, y), alert_text, fill='black')

            return image

        except Exception as e:
            logger.error(f"Failed to create health dashboard image: {e}")
            return None