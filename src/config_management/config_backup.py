"""
Configuration Backup Module
Backs up network device configurations
"""

import sys
import hashlib
from typing import Dict, Optional

# Import compatibility shim for Python 3.13+ BEFORE netmiko
# This must happen before netmiko imports telnetlib
if sys.version_info >= (3, 13):
    import src.compat.telnetlib  # This patches sys.modules['telnetlib']

from netmiko import ConnectHandler, NetmikoTimeoutException, NetmikoAuthenticationException
from src.utils.logger import setup_logger
from src.database.db_manager import DatabaseManager

logger = setup_logger("NMMS.Config")


class ConfigBackup:
    """Manages network device configuration backups"""
    
    # Device type mappings for Netmiko
    DEVICE_TYPES = {
        'cisco_ios': 'cisco_ios',
        'cisco_asa': 'cisco_asa',
        'juniper': 'juniper_junos',
        'hp': 'hp_procurve',
        'arista': 'arista_eos',
        'router': 'cisco_ios',
        'switch': 'cisco_ios',
        'firewall': 'cisco_asa'
    }
    
    def __init__(self, db_manager: DatabaseManager = None):
        """
        Initialize configuration backup manager
        
        Args:
            db_manager: DatabaseManager instance (optional)
        """
        self.db = db_manager or DatabaseManager()
    
    def get_config_hash(self, config_text: str) -> str:
        """
        Calculate SHA-256 hash of configuration
        
        Args:
            config_text: Configuration text
        
        Returns:
            SHA-256 hash string
        """
        return hashlib.sha256(config_text.encode()).hexdigest()
    
    def backup_cisco_ios(self, ip: str, username: str, password: str, 
                        enable_password: str = None) -> Optional[str]:
        """
        Backup configuration from Cisco IOS device
        
        Args:
            ip: Device IP address
            username: SSH username
            password: SSH password
            enable_password: Enable password (optional)
        
        Returns:
            Configuration text or None
        """
        try:
            device = {
                'device_type': 'cisco_ios',
                'host': ip,
                'username': username,
                'password': password,
                'secret': enable_password,
                'timeout': 30
            }
            
            logger.info(f"Connecting to {ip} (Cisco IOS)...")
            connection = ConnectHandler(**device)
            
            # Get running configuration
            config = connection.send_command('show running-config')
            connection.disconnect()
            
            logger.info(f"Configuration backup successful for {ip}")
            return config
            
        except NetmikoAuthenticationException:
            logger.error(f"Authentication failed for {ip}")
            return None
        except NetmikoTimeoutException:
            logger.error(f"Connection timeout for {ip}")
            return None
        except Exception as e:
            logger.error(f"Error backing up {ip}: {e}")
            return None
    
    def backup_juniper(self, ip: str, username: str, password: str) -> Optional[str]:
        """
        Backup configuration from Juniper device
        
        Args:
            ip: Device IP address
            username: SSH username
            password: SSH password
        
        Returns:
            Configuration text or None
        """
        try:
            device = {
                'device_type': 'juniper_junos',
                'host': ip,
                'username': username,
                'password': password,
                'timeout': 30
            }
            
            logger.info(f"Connecting to {ip} (Juniper)...")
            connection = ConnectHandler(**device)
            
            # Get configuration
            config = connection.send_command('show configuration | display set')
            connection.disconnect()
            
            logger.info(f"Configuration backup successful for {ip}")
            return config
            
        except Exception as e:
            logger.error(f"Error backing up Juniper device {ip}: {e}")
            return None
    
    def backup_device(self, ip: str, device_type: str, username: str, 
                     password: str, enable_password: str = None,
                     save_to_db: bool = True) -> Dict:
        """
        Backup configuration from a network device
        
        Args:
            ip: Device IP address
            device_type: Device type (cisco_ios, juniper, etc.)
            username: SSH username
            password: SSH password
            enable_password: Enable password (optional)
            save_to_db: Whether to save to database
        
        Returns:
            Dictionary with backup results
        """
        logger.info(f"Starting configuration backup for {ip} ({device_type})")
        
        # Map device type
        netmiko_type = self.DEVICE_TYPES.get(device_type.lower(), 'cisco_ios')
        
        # Get configuration based on device type
        config_text = None
        if 'cisco' in device_type.lower() or device_type.lower() in ['router', 'switch', 'firewall']:
            config_text = self.backup_cisco_ios(ip, username, password, enable_password)
        elif 'juniper' in device_type.lower():
            config_text = self.backup_juniper(ip, username, password)
        else:
            # Try generic Cisco IOS as default
            config_text = self.backup_cisco_ios(ip, username, password, enable_password)
        
        if not config_text:
            return {
                'success': False,
                'ip': ip,
                'error': 'Failed to retrieve configuration'
            }
        
        # Calculate hash
        config_hash = self.get_config_hash(config_text)
        
        # Check if configuration changed
        device = self.db.get_device_by_ip(ip)
        config_changed = True
        
        if device:
            latest_config = self.db.get_latest_configuration(device['device_id'])
            if latest_config and latest_config['config_hash'] == config_hash:
                config_changed = False
                logger.info(f"Configuration unchanged for {ip}")
        
        result = {
            'success': True,
            'ip': ip,
            'config_hash': config_hash,
            'config_length': len(config_text),
            'config_changed': config_changed
        }
        
        # Save to database
        if save_to_db and device:
            self.db.save_configuration(
                device_id=device['device_id'],
                config_text=config_text,
                backup_method='ssh',
                created_by='system'
            )
            
            # Alert if configuration changed
            if config_changed and latest_config:
                self.db.add_alert(
                    device_id=device['device_id'],
                    alert_type='config_change',
                    severity='medium',
                    title=f'Configuration Changed: {ip}',
                    message=f'Device configuration has changed. New version saved.'
                )
        
        return result
    
    def compare_configurations(self, device_id: int, version1: int, version2: int) -> Dict:
        """
        Compare two configuration versions
        
        Args:
            device_id: Device ID
            version1: First version number
            version2: Second version number
        
        Returns:
            Comparison results
        """
        # This would require fetching both configs and doing a diff
        # Simplified version for now
        return {
            'device_id': device_id,
            'version1': version1,
            'version2': version2,
            'note': 'Full diff implementation would go here'
        }

