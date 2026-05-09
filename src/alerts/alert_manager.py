"""
Alert Manager Module
Manages network alerts and notifications
"""

import configparser
import os
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from src.utils.logger import setup_logger
from src.database.db_manager import DatabaseManager

logger = setup_logger("NMMS.Alerts")


class AlertManager:
    """Manages alerts and notifications for network issues"""
    
    def __init__(self, db_manager: DatabaseManager = None, config_file: str = None):
        """
        Initialize alert manager
        
        Args:
            db_manager: DatabaseManager instance (optional)
            config_file: Path to configuration file (optional)
        """
        self.db = db_manager or DatabaseManager()
        self.config = configparser.ConfigParser()
        
        if config_file and os.path.exists(config_file):
            self.config.read(config_file)
        else:
            # Default values
            self.config['alerts'] = {
                'email_enabled': 'false',
                'console_alerts': 'true',
                'log_alerts': 'true',
                'alert_cooldown_minutes': '15'
            }
        
        self.alert_cooldown = int(self.config.get('alerts', 'alert_cooldown_minutes', fallback=15))
        self.console_alerts = self.config.getboolean('alerts', 'console_alerts', fallback=True)
        self.log_alerts = self.config.getboolean('alerts', 'log_alerts', fallback=True)
        
        # Track recent alerts to prevent spam
        self.recent_alerts = {}
    
    def _check_cooldown(self, device_id: int, alert_type: str) -> bool:
        """
        Check if alert is in cooldown period
        
        Args:
            device_id: Device ID
            alert_type: Type of alert
        
        Returns:
            True if alert should be suppressed, False otherwise
        """
        key = f"{device_id}_{alert_type}"
        if key in self.recent_alerts:
            last_alert_time = self.recent_alerts[key]
            if datetime.now() - last_alert_time < timedelta(minutes=self.alert_cooldown):
                return True  # Still in cooldown
        return False
    
    def _update_cooldown(self, device_id: int, alert_type: str):
        """Update cooldown timestamp"""
        key = f"{device_id}_{alert_type}"
        self.recent_alerts[key] = datetime.now()
    
    def create_alert(self, device_id: int = None, alert_type: str = 'other',
                    severity: str = 'medium', title: str = '', message: str = '',
                    threshold_value: float = None, actual_value: float = None,
                    check_cooldown: bool = True) -> int:
        """
        Create a new alert
        
        Args:
            device_id: Device ID (optional)
            alert_type: Type of alert
            severity: Alert severity
            title: Alert title
            message: Alert message
            threshold_value: Threshold value that was exceeded
            actual_value: Actual value that triggered alert
            check_cooldown: Whether to check cooldown period
        
        Returns:
            Alert ID
        """
        # Check cooldown
        if check_cooldown and device_id and self._check_cooldown(device_id, alert_type):
            logger.debug(f"Alert suppressed (cooldown): {title}")
            return None
        
        # Create alert in database
        alert_id = self.db.add_alert(
            device_id=device_id,
            alert_type=alert_type,
            severity=severity,
            title=title,
            message=message,
            threshold_value=threshold_value,
            actual_value=actual_value
        )
        
        # Update cooldown
        if device_id:
            self._update_cooldown(device_id, alert_type)
        
        # Log alert
        if self.log_alerts:
            logger.warning(f"ALERT [{severity.upper()}]: {title} - {message}")
        
        # Console output
        if self.console_alerts:
            print(f"\n{'='*60}")
            print(f"ALERT [{severity.upper()}]: {title}")
            print(f"Device ID: {device_id}")
            print(f"Message: {message}")
            if threshold_value and actual_value:
                print(f"Threshold: {threshold_value}, Actual: {actual_value}")
            print(f"{'='*60}\n")
        
        return alert_id
    
    def check_thresholds(self, device_id: int, monitoring_data: Dict):
        """
        Check monitoring data against thresholds and create alerts if needed
        
        Args:
            device_id: Device ID
            monitoring_data: Dictionary with monitoring metrics
        """
        # Get thresholds for device
        thresholds = self.db.execute_query(
            """
            SELECT threshold_type, threshold_value, comparison_operator 
            FROM monitoring_thresholds 
            WHERE (device_id = %s OR device_id IS NULL) AND is_active = TRUE
            """,
            (device_id,)
        )
        
        # Check each threshold
        for threshold in thresholds:
            threshold_type = threshold['threshold_type']
            threshold_value = threshold['threshold_value']
            operator = threshold['comparison_operator']
            
            actual_value = None
            alert_type = 'threshold_exceeded'
            severity = 'medium'
            
            if threshold_type == 'latency' and 'latency_ms' in monitoring_data:
                actual_value = monitoring_data['latency_ms']
                if actual_value and self._compare_values(actual_value, threshold_value, operator):
                    self.create_alert(
                        device_id=device_id,
                        alert_type='high_latency',
                        severity='high' if actual_value > threshold_value * 2 else 'medium',
                        title=f'High Latency Alert: {monitoring_data.get("ip", "Unknown")}',
                        message=f'Latency ({actual_value}ms) exceeds threshold ({threshold_value}ms)',
                        threshold_value=threshold_value,
                        actual_value=actual_value
                    )
            
            elif threshold_type == 'packet_loss' and 'packet_loss_percent' in monitoring_data:
                actual_value = monitoring_data['packet_loss_percent']
                if actual_value and self._compare_values(actual_value, threshold_value, operator):
                    self.create_alert(
                        device_id=device_id,
                        alert_type='high_packet_loss',
                        severity='high' if actual_value > 10 else 'medium',
                        title=f'High Packet Loss Alert: {monitoring_data.get("ip", "Unknown")}',
                        message=f'Packet loss ({actual_value}%) exceeds threshold ({threshold_value}%)',
                        threshold_value=threshold_value,
                        actual_value=actual_value
                    )
            
            elif threshold_type == 'bandwidth' and 'bandwidth_in_mbps' in monitoring_data:
                actual_value = monitoring_data.get('bandwidth_in_mbps') or monitoring_data.get('bandwidth_out_mbps')
                if actual_value and self._compare_values(actual_value, threshold_value, operator):
                    self.create_alert(
                        device_id=device_id,
                        alert_type='high_bandwidth',
                        severity='medium',
                        title=f'High Bandwidth Utilization: {monitoring_data.get("ip", "Unknown")}',
                        message=f'Bandwidth ({actual_value}%) exceeds threshold ({threshold_value}%)',
                        threshold_value=threshold_value,
                        actual_value=actual_value
                    )
    
    def _compare_values(self, actual: float, threshold: float, operator: str) -> bool:
        """Compare actual value with threshold using operator"""
        if operator == '>':
            return actual > threshold
        elif operator == '<':
            return actual < threshold
        elif operator == '>=':
            return actual >= threshold
        elif operator == '<=':
            return actual <= threshold
        elif operator == '=':
            return actual == threshold
        return False
    
    def check_device_down(self, device_id: int, ip: str, is_reachable: bool):
        """
        Check if device is down and create alert
        
        Args:
            device_id: Device ID
            ip: Device IP address
            is_reachable: Whether device is reachable
        """
        if not is_reachable:
            self.create_alert(
                device_id=device_id,
                alert_type='device_down',
                severity='critical',
                title=f'Device Down: {ip}',
                message=f'Device {ip} is not reachable',
                check_cooldown=True
            )
    
    def get_active_alerts(self) -> List[Dict]:
        """Get all active alerts"""
        return self.db.get_active_alerts()
    
    def acknowledge_alert(self, alert_id: int, acknowledged_by: str):
        """Acknowledge an alert"""
        query = """
            UPDATE alerts 
            SET status = 'acknowledged', 
                acknowledged_by = %s, 
                acknowledged_at = CURRENT_TIMESTAMP 
            WHERE alert_id = %s
        """
        self.db.execute_update(query, (acknowledged_by, alert_id))
        logger.info(f"Alert {alert_id} acknowledged by {acknowledged_by}")
    
    def resolve_alert(self, alert_id: int):
        """Resolve an alert"""
        query = """
            UPDATE alerts 
            SET status = 'resolved', 
                resolved_at = CURRENT_TIMESTAMP 
            WHERE alert_id = %s
        """
        self.db.execute_update(query, (alert_id,))
        logger.info(f"Alert {alert_id} resolved")

