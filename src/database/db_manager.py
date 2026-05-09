"""
Database Manager for NMMS
Handles all database operations
"""

import mysql.connector
from mysql.connector import Error, pooling
from typing import Dict, List, Optional, Tuple
import os
from dotenv import load_dotenv
from src.utils.logger import setup_logger

load_dotenv()

logger = setup_logger("NMMS.DB")


class DatabaseManager:
    """Manages database connections and operations"""
    
    def __init__(self):
        """Initialize database connection pool"""
        self.config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', 3306)),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', ''),
            'database': os.getenv('DB_NAME', 'nmms_db'),
            'pool_name': 'nmms_pool',
            'pool_size': 5,
            'pool_reset_session': True,
            'autocommit': True
        }
        self.pool = None
        self._create_pool()
    
    def _create_pool(self):
        """Create connection pool"""
        try:
            self.pool = pooling.MySQLConnectionPool(**self.config)
            logger.info("Database connection pool created successfully")
        except Error as e:
            logger.error(f"Error creating connection pool: {e}")
            raise
    
    def get_connection(self):
        """Get a connection from the pool"""
        try:
            return self.pool.get_connection()
        except Error as e:
            logger.error(f"Error getting connection from pool: {e}")
            raise
    
    def execute_query(self, query: str, params: Tuple = None) -> List[Dict]:
        """
        Execute a SELECT query and return results
        
        Args:
            query: SQL query string
            params: Query parameters
        
        Returns:
            List of dictionaries containing query results
        """
        connection = None
        try:
            connection = self.get_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute(query, params)
            results = cursor.fetchall()
            cursor.close()
            return results
        except Error as e:
            logger.error(f"Error executing query: {e}")
            raise
        finally:
            if connection and connection.is_connected():
                connection.close()
    
    def execute_update(self, query: str, params: Tuple = None) -> int:
        """
        Execute an INSERT/UPDATE/DELETE query
        
        Args:
            query: SQL query string
            params: Query parameters
        
        Returns:
            Number of affected rows
        """
        connection = None
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            cursor.execute(query, params)
            connection.commit()
            affected_rows = cursor.rowcount
            cursor.close()
            return affected_rows
        except Error as e:
            logger.error(f"Error executing update: {e}")
            if connection:
                connection.rollback()
            raise
        finally:
            if connection and connection.is_connected():
                connection.close()
    
    def add_device(self, ip_address: str, hostname: str = None, 
                   device_type: str = 'other', vendor: str = None,
                   model: str = None, location: str = None) -> int:
        """
        Add a new device to the database
        
        Returns:
            Device ID of the newly created device
        """
        query = """
            INSERT INTO devices (ip_address, hostname, device_type, vendor, model, location)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                hostname = COALESCE(VALUES(hostname), hostname),
                last_seen = CURRENT_TIMESTAMP
        """
        params = (ip_address, hostname, device_type, vendor, model, location)
        self.execute_update(query, params)
        
        # Get the device_id
        result = self.execute_query(
            "SELECT device_id FROM devices WHERE ip_address = %s",
            (ip_address,)
        )
        return result[0]['device_id'] if result else None
    
    def add_monitoring_data(self, device_id: int, latency_ms: float = None,
                           packet_loss_percent: float = None,
                           bandwidth_in_mbps: float = None,
                           bandwidth_out_mbps: float = None,
                           is_reachable: bool = True) -> int:
        """Add monitoring data for a device"""
        query = """
            INSERT INTO monitoring_data 
            (device_id, latency_ms, packet_loss_percent, bandwidth_in_mbps, 
             bandwidth_out_mbps, is_reachable)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        params = (device_id, latency_ms, packet_loss_percent, 
                 bandwidth_in_mbps, bandwidth_out_mbps, is_reachable)
        return self.execute_update(query, params)
    
    def add_alert(self, device_id: int = None, alert_type: str = 'other',
                  severity: str = 'medium', title: str = '', message: str = '',
                  threshold_value: float = None, actual_value: float = None) -> int:
        """Add a new alert"""
        query = """
            INSERT INTO alerts 
            (device_id, alert_type, severity, title, message, threshold_value, actual_value)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        params = (device_id, alert_type, severity, title, message, 
                 threshold_value, actual_value)
        return self.execute_update(query, params)
    
    def get_device_by_ip(self, ip_address: str) -> Optional[Dict]:
        """Get device information by IP address"""
        results = self.execute_query(
            "SELECT * FROM devices WHERE ip_address = %s",
            (ip_address,)
        )
        return results[0] if results else None
    
    def get_all_devices(self, status: str = 'active') -> List[Dict]:
        """Get all devices with specified status"""
        query = "SELECT * FROM devices WHERE status = %s ORDER BY ip_address"
        return self.execute_query(query, (status,))
    
    def get_recent_monitoring_data(self, device_id: int, limit: int = 100) -> List[Dict]:
        """Get recent monitoring data for a device"""
        query = """
            SELECT * FROM monitoring_data 
            WHERE device_id = %s 
            ORDER BY timestamp DESC 
            LIMIT %s
        """
        return self.execute_query(query, (device_id, limit))
    
    def get_active_alerts(self) -> List[Dict]:
        """Get all active alerts"""
        query = """
            SELECT * FROM alerts 
            WHERE status IN ('open', 'acknowledged')
            ORDER BY 
                CASE severity
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                    ELSE 5
                END,
                created_at DESC
        """
        return self.execute_query(query)
    
    def save_configuration(self, device_id: int, config_text: str,
                          backup_method: str = 'ssh', created_by: str = 'system') -> int:
        """Save device configuration"""
        import hashlib
        config_hash = hashlib.sha256(config_text.encode()).hexdigest()
        
        # Get latest version number
        version_result = self.execute_query(
            "SELECT MAX(version_number) as max_version FROM configurations WHERE device_id = %s",
            (device_id,)
        )
        next_version = (version_result[0]['max_version'] or 0) + 1
        
        query = """
            INSERT INTO configurations 
            (device_id, config_text, config_hash, version_number, backup_method, created_by)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        params = (device_id, config_text, config_hash, next_version, backup_method, created_by)
        return self.execute_update(query, params)
    
    def get_latest_configuration(self, device_id: int) -> Optional[Dict]:
        """Get the latest configuration for a device"""
        query = """
            SELECT * FROM configurations 
            WHERE device_id = %s 
            ORDER BY version_number DESC 
            LIMIT 1
        """
        results = self.execute_query(query, (device_id,))
        return results[0] if results else None

