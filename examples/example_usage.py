"""
Example usage scripts
Demonstrates various use cases
"""

from src.database.db_manager import DatabaseManager
from src.discovery.network_scanner import NetworkScanner
from src.monitoring.performance_monitor import PerformanceMonitor
from src.monitoring.ping_monitor import PingMonitor
from src.config_management.config_backup import ConfigBackup
from src.alerts.alert_manager import AlertManager


def example_discovery():
    """Example: Network device discovery"""
    print("="*60)
    print("Example 1: Network Device Discovery")
    print("="*60)
    
    db = DatabaseManager()
    scanner = NetworkScanner(db)
    
    # Discover devices on a network
    devices = scanner.scan_network("192.168.1.0/24", save_to_db=True)
    
    print(f"\nDiscovered {len(devices)} devices:")
    for device in devices:
        print(f"  - {device['ip']} ({device['hostname'] or 'Unknown'}) - {device['device_type']}")


def example_monitoring():
    """Example: Device monitoring"""
    print("\n" + "="*60)
    print("Example 2: Device Performance Monitoring")
    print("="*60)
    
    db = DatabaseManager()
    monitor = PerformanceMonitor(db)
    
    # Monitor a specific device
    ip = "192.168.1.1"  # Replace with actual IP
    result = monitor.monitor_device(ip, save_to_db=True)
    
    print(f"\nMonitoring results for {ip}:")
    print(f"  Reachable: {result['is_reachable']}")
    print(f"  Latency: {result['latency_ms']} ms")
    print(f"  Packet Loss: {result['packet_loss_percent']}%")
    if result.get('cpu_usage_percent'):
        print(f"  CPU Usage: {result['cpu_usage_percent']}%")
    if result.get('memory_usage_percent'):
        print(f"  Memory Usage: {result['memory_usage_percent']}%")


def example_config_backup():
    """Example: Configuration backup"""
    print("\n" + "="*60)
    print("Example 3: Device Configuration Backup")
    print("="*60)
    
    db = DatabaseManager()
    backup = ConfigBackup(db)
    
    # Backup device configuration
    ip = "192.168.1.1"  # Replace with actual IP
    username = "admin"  # Replace with actual username
    password = "password"  # Replace with actual password
    
    result = backup.backup_device(
        ip=ip,
        device_type="cisco_ios",
        username=username,
        password=password,
        save_to_db=True
    )
    
    if result['success']:
        print(f"\nConfiguration backup successful for {ip}")
        print(f"  Config Hash: {result['config_hash']}")
        print(f"  Config Length: {result['config_length']} bytes")
        print(f"  Config Changed: {result['config_changed']}")
    else:
        print(f"\nConfiguration backup failed: {result.get('error')}")


def example_alerting():
    """Example: Alert management"""
    print("\n" + "="*60)
    print("Example 4: Alert Management")
    print("="*60)
    
    db = DatabaseManager()
    alert_manager = AlertManager(db)
    
    # Get active alerts
    alerts = alert_manager.get_active_alerts()
    
    print(f"\nActive Alerts: {len(alerts)}")
    for alert in alerts[:5]:  # Show first 5
        print(f"\n  [{alert['severity'].upper()}] {alert['title']}")
        print(f"    {alert['message']}")
        print(f"    Created: {alert['created_at']}")


def example_database_queries():
    """Example: Database queries"""
    print("\n" + "="*60)
    print("Example 5: Database Queries")
    print("="*60)
    
    db = DatabaseManager()
    
    # Get all devices
    devices = db.get_all_devices()
    print(f"\nTotal Devices in Database: {len(devices)}")
    
    # Get device status summary
    status_query = """
        SELECT 
            d.ip_address,
            d.hostname,
            d.device_type,
            COUNT(md.monitoring_id) as monitoring_count,
            MAX(md.timestamp) as last_check
        FROM devices d
        LEFT JOIN monitoring_data md ON d.device_id = md.device_id
        GROUP BY d.device_id
        ORDER BY d.ip_address
        LIMIT 10
    """
    
    results = db.execute_query(status_query)
    print("\nDevice Status Summary:")
    print("-" * 60)
    for device in results:
        print(f"  {device['ip_address']:15} {device['hostname'] or 'N/A':20} "
              f"{device['device_type']:10} Checks: {device['monitoring_count']}")


def example_batch_monitoring():
    """Example: Batch monitoring of multiple devices"""
    print("\n" + "="*60)
    print("Example 6: Batch Monitoring")
    print("="*60)
    
    db = DatabaseManager()
    ping_monitor = PingMonitor(db)
    
    # Get list of devices to monitor
    devices = db.get_all_devices(status='active')
    ip_list = [device['ip_address'] for device in devices[:10]]  # Monitor first 10
    
    print(f"\nMonitoring {len(ip_list)} devices...")
    results = ping_monitor.monitor_multiple_devices(ip_list, save_to_db=True)
    
    print("\nMonitoring Results:")
    print("-" * 60)
    for ip, result in results.items():
        status = "✓" if result['is_reachable'] else "✗"
        print(f"  {status} {ip:15} Latency: {result.get('latency_ms', 'N/A')}ms "
              f"Loss: {result.get('packet_loss_percent', 'N/A')}%")


if __name__ == '__main__':
    print("\n" + "="*60)
    print("NMMS - Example Usage Scripts")
    print("="*60)
    print("\nNote: Replace IP addresses and credentials with your actual values")
    print("      Some examples require network access to devices\n")
    
    # Uncomment the examples you want to run:
    
    # example_discovery()
    # example_monitoring()
    # example_config_backup()
    # example_alerting()
    # example_database_queries()
    # example_batch_monitoring()
    
    print("\n" + "="*60)
    print("Uncomment examples in the script to run them")
    print("="*60)

