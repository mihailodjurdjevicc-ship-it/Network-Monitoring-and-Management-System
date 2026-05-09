"""
Ping Monitor Module
Monitors network devices using ICMP ping
"""

import statistics
import time
from typing import Dict, Optional
import ping3
from src.utils.logger import setup_logger
from src.database.db_manager import DatabaseManager

logger = setup_logger("NMMS.Monitor")


class PingMonitor:
    """Monitors device availability and latency using ping"""
    
    def __init__(self, db_manager: DatabaseManager = None):
        """
        Initialize ping monitor
        
        Args:
            db_manager: DatabaseManager instance (optional)
        """
        self.db = db_manager or DatabaseManager()
        self.ping_count = 5
        self.ping_timeout = 3
    
    def ping_device(self, ip: str, count: int = None) -> Dict:
        """
        Ping a device multiple times and collect statistics
        
        Args:
            ip: IP address to ping
            count: Number of ping packets to send
        
        Returns:
            Dictionary with ping statistics
        """
        count = count or self.ping_count
        response_times = []
        successful_pings = 0
        
        logger.debug(f"Pinging {ip} ({count} packets)...")
        
        for i in range(count):
            try:
                response_time = ping3.ping(ip, timeout=self.ping_timeout)
                if response_time is not None:
                    response_times.append(response_time * 1000)  # Convert to ms
                    successful_pings += 1
                time.sleep(0.5)  # Small delay between pings
            except Exception as e:
                logger.debug(f"Ping {i+1} failed for {ip}: {e}")
        
        # Calculate statistics
        if response_times:
            avg_latency = statistics.mean(response_times)
            min_latency = min(response_times)
            max_latency = max(response_times)
            packet_loss = ((count - successful_pings) / count) * 100
            is_reachable = True
        else:
            avg_latency = None
            min_latency = None
            max_latency = None
            packet_loss = 100.0
            is_reachable = False
        
        result = {
            'ip': ip,
            'is_reachable': is_reachable,
            'latency_ms': round(avg_latency, 2) if avg_latency else None,
            'min_latency_ms': round(min_latency, 2) if min_latency else None,
            'max_latency_ms': round(max_latency, 2) if max_latency else None,
            'packet_loss_percent': round(packet_loss, 2),
            'successful_pings': successful_pings,
            'total_pings': count
        }
        
        logger.info(f"Ping results for {ip}: Latency={result['latency_ms']}ms, "
                   f"Packet Loss={result['packet_loss_percent']}%")
        
        return result
    
    def monitor_device(self, ip: str, save_to_db: bool = True) -> Dict:
        """
        Monitor a device and optionally save results to database
        
        Args:
            ip: IP address to monitor
            save_to_db: Whether to save results to database
        
        Returns:
            Monitoring results dictionary
        """
        result = self.ping_device(ip)
        
        if save_to_db:
            device = self.db.get_device_by_ip(ip)
            if device:
                self.db.add_monitoring_data(
                    device_id=device['device_id'],
                    latency_ms=result['latency_ms'],
                    packet_loss_percent=result['packet_loss_percent'],
                    is_reachable=result['is_reachable']
                )
            else:
                logger.warning(f"Device {ip} not found in database. Skipping data save.")
        
        return result
    
    def monitor_multiple_devices(self, ip_list: list, save_to_db: bool = True) -> Dict[str, Dict]:
        """
        Monitor multiple devices
        
        Args:
            ip_list: List of IP addresses to monitor
            save_to_db: Whether to save results to database
        
        Returns:
            Dictionary mapping IP addresses to their monitoring results
        """
        results = {}
        logger.info(f"Monitoring {len(ip_list)} devices...")
        
        for ip in ip_list:
            try:
                results[ip] = self.monitor_device(ip, save_to_db)
            except Exception as e:
                logger.error(f"Error monitoring {ip}: {e}")
                results[ip] = {
                    'ip': ip,
                    'is_reachable': False,
                    'error': str(e)
                }
        
        return results

