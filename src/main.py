"""
Network Monitoring and Management System - Main Application
"""

import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Import compatibility shim for Python 3.13+ BEFORE any other imports
# This must happen before netmiko imports telnetlib
if sys.version_info >= (3, 13):
    import src.compat.telnetlib  # This patches sys.modules['telnetlib']

import argparse
import time
import schedule
import configparser
import os
from pathlib import Path
from src.database.db_manager import DatabaseManager
from src.discovery.network_scanner import NetworkScanner
from src.monitoring.performance_monitor import PerformanceMonitor
from src.monitoring.ping_monitor import PingMonitor
from src.config_management.config_backup import ConfigBackup
from src.alerts.alert_manager import AlertManager
from src.utils.logger import setup_logger

logger = setup_logger("NMMS.Main")


class NMMSApplication:
    """Main application class for NMMS"""
    
    def __init__(self, config_file: str = None):
        """
        Initialize NMMS application
        
        Args:
            config_file: Path to configuration file
        """
        self.config_file = config_file or 'config/config.ini'
        self.config = configparser.ConfigParser()
        
        if os.path.exists(self.config_file):
            self.config.read(self.config_file)
        else:
            logger.warning(f"Config file not found: {self.config_file}. Using defaults.")
            self._set_default_config()
        
        # Initialize components
        self.db = DatabaseManager()
        self.scanner = NetworkScanner(self.db)
        self.monitor = PerformanceMonitor(self.db)
        self.ping_monitor = PingMonitor(self.db)
        self.config_backup = ConfigBackup(self.db)
        self.alert_manager = AlertManager(self.db, self.config_file)
        
        # Get monitoring intervals
        self.ping_interval = int(self.config.get('monitoring', 'ping_interval', fallback=60))
        self.bandwidth_interval = int(self.config.get('monitoring', 'bandwidth_interval', fallback=300))
    
    def _set_default_config(self):
        """Set default configuration"""
        self.config['monitoring'] = {
            'ping_interval': '60',
            'ping_count': '5',
            'max_packet_loss': '5.0',
            'max_latency': '100.0'
        }
        self.config['alerts'] = {
            'console_alerts': 'true',
            'log_alerts': 'true'
        }
    
    def discover_network(self, network: str):
        """Discover devices on a network"""
        logger.info(f"Starting network discovery for {network}")
        devices = self.scanner.scan_network(network, save_to_db=True)
        logger.info(f"Discovery complete. Found {len(devices)} devices")
        return devices
    
    def monitor_all_devices(self):
        """Monitor all active devices"""
        devices = self.db.get_all_devices(status='active')
        logger.info(f"Monitoring {len(devices)} devices...")
        
        for device in devices:
            try:
                ip = device['ip_address']
                device_id = device['device_id']
                
                # Perform monitoring
                result = self.monitor.monitor_device(ip, save_to_db=True)
                
                # Check thresholds and create alerts
                result['device_id'] = device_id
                self.alert_manager.check_thresholds(device_id, result)
                
                # Check if device is down
                self.alert_manager.check_device_down(device_id, ip, result['is_reachable'])
                
            except Exception as e:
                logger.error(f"Error monitoring device {device['ip_address']}: {e}")
    
    def backup_all_configurations(self, username: str, password: str, enable_password: str = None):
        """Backup configurations for all devices"""
        devices = self.db.get_all_devices(status='active')
        logger.info(f"Backing up configurations for {len(devices)} devices...")
        
        for device in devices:
            try:
                self.config_backup.backup_device(
                    ip=device['ip_address'],
                    device_type=device.get('device_type', 'cisco_ios'),
                    username=username,
                    password=password,
                    enable_password=enable_password,
                    save_to_db=True
                )
            except Exception as e:
                logger.error(f"Error backing up {device['ip_address']}: {e}")
    
    def show_status(self):
        """Display system status"""
        devices = self.db.get_all_devices()
        active_alerts = self.alert_manager.get_active_alerts()
        
        print("\n" + "="*70)
        print("NETWORK MONITORING AND MANAGEMENT SYSTEM - STATUS")
        print("="*70)
        print(f"\nTotal Devices: {len(devices)}")
        print(f"Active Alerts: {len(active_alerts)}")
        
        if active_alerts:
            print("\nActive Alerts:")
            print("-"*70)
            for alert in active_alerts[:10]:  # Show top 10
                print(f"[{alert['severity'].upper()}] {alert['title']}")
                print(f"  {alert['message']}")
                print()
        
        # Device status summary
        print("\nDevice Status Summary:")
        print("-"*70)
        status_query = """
            SELECT d.ip_address, d.hostname, d.device_type, 
                   COALESCE(md.is_reachable, FALSE) as is_reachable,
                   COALESCE(md.latency_ms, 0) as latency,
                   COALESCE(md.packet_loss_percent, 0) as packet_loss
            FROM devices d
            LEFT JOIN (
                SELECT device_id, is_reachable, latency_ms, packet_loss_percent
                FROM monitoring_data
                WHERE (device_id, timestamp) IN (
                    SELECT device_id, MAX(timestamp)
                    FROM monitoring_data
                    GROUP BY device_id
                )
            ) md ON d.device_id = md.device_id
            ORDER BY d.ip_address
            LIMIT 20
        """
        devices_status = self.db.execute_query(status_query)
        
        for device in devices_status:
            status_icon = "[OK]" if device['is_reachable'] else "[FAIL]"
            print(f"{status_icon} {device['ip_address']:15} {device['hostname'] or 'N/A':20} "
                  f"{device['device_type']:10} Latency: {device['latency']:.2f}ms "
                  f"Loss: {device['packet_loss']:.2f}%")
        
        print("="*70 + "\n")
    
    def run_continuous_monitoring(self):
        """Run continuous monitoring with scheduled tasks"""
        logger.info("Starting continuous monitoring mode...")
        
        # Schedule monitoring tasks
        schedule.every(self.ping_interval).seconds.do(self.monitor_all_devices)
        
        # Schedule daily configuration backups (example: 2 AM)
        schedule.every().day.at("02:00").do(
            lambda: self.backup_all_configurations("admin", "password")
        )
        
        logger.info(f"Monitoring scheduled every {self.ping_interval} seconds")
        logger.info("Press Ctrl+C to stop")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Network Monitoring and Management System')
    parser.add_argument('--config', type=str, default='config/config.ini',
                       help='Path to configuration file')
    parser.add_argument('--discover', type=str, metavar='NETWORK',
                       help='Discover devices on network (e.g., 192.168.1.0/24)')
    parser.add_argument('--monitor', action='store_true',
                       help='Monitor all devices once')
    parser.add_argument('--monitor-continuous', action='store_true',
                       help='Run continuous monitoring')
    parser.add_argument('--status', action='store_true',
                       help='Show system status')
    parser.add_argument('--backup', action='store_true',
                       help='Backup device configurations')
    parser.add_argument('--username', type=str, help='SSH username for backups')
    parser.add_argument('--password', type=str, help='SSH password for backups')
    parser.add_argument('--enable-password', type=str, help='Enable password for backups')
    
    args = parser.parse_args()
    
    # Initialize application
    app = NMMSApplication(config_file=args.config)
    
    # Execute requested action
    if args.discover:
        app.discover_network(args.discover)
    elif args.monitor:
        app.monitor_all_devices()
    elif args.monitor_continuous:
        app.run_continuous_monitoring()
    elif args.status:
        app.show_status()
    elif args.backup:
        if not args.username or not args.password:
            print("Error: --username and --password required for backup")
            return
        app.backup_all_configurations(
            args.username,
            args.password,
            args.enable_password
        )
    else:
        # Default: show status
        app.show_status()
        print("\nUse --help for usage information")


if __name__ == '__main__':
    main()

