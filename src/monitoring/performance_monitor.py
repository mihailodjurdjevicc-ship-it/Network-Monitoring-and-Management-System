"""
Performance Monitor Module
Monitors network device performance using SNMP
"""

from typing import Dict, Optional
from pysnmp.hlapi import *
from src.utils.logger import setup_logger
from src.database.db_manager import DatabaseManager
from src.monitoring.ping_monitor import PingMonitor
import os

logger = setup_logger("NMMS.Performance")


class PerformanceMonitor:
    """Monitors device performance metrics using SNMP and ping"""
    
    def __init__(self, db_manager: DatabaseManager = None):
        """
        Initialize performance monitor
        
        Args:
            db_manager: DatabaseManager instance (optional)
        """
        self.db = db_manager or DatabaseManager()
        self.ping_monitor = PingMonitor(db_manager)
        self.snmp_community = os.getenv('SNMP_COMMUNITY', 'public')
        self.snmp_timeout = 5
        self.snmp_retries = 3
    
    def get_snmp_value(self, ip: str, oid: str) -> Optional[float]:
        """
        Get a single SNMP value
        
        Args:
            ip: Device IP address
            oid: SNMP OID to query
        
        Returns:
            SNMP value or None
        """
        try:
            for (errorIndication, errorStatus, errorIndex, varBinds) in getCmd(
                SnmpEngine(),
                CommunityData(self.snmp_community),
                UdpTransportTarget((ip, 161), timeout=self.snmp_timeout, retries=self.snmp_retries),
                ContextData(),
                ObjectType(ObjectIdentity(oid)),
                lexicographicMode=False):
                
                if errorIndication:
                    logger.debug(f"SNMP error for {ip} OID {oid}: {errorIndication}")
                    return None
                elif errorStatus:
                    logger.debug(f"SNMP error status for {ip}: {errorStatus.prettyPrint()}")
                    return None
                else:
                    for varBind in varBinds:
                        value = varBind[1]
                        try:
                            return float(value)
                        except (ValueError, TypeError):
                            return None
        except Exception as e:
            logger.debug(f"SNMP exception for {ip}: {e}")
            return None
        
        return None
    
    def get_bandwidth_utilization(self, ip: str, interface_index: int = 1) -> Dict:
        """
        Get bandwidth utilization for an interface
        
        Args:
            ip: Device IP address
            interface_index: SNMP interface index
        
        Returns:
            Dictionary with bandwidth statistics
        """
        # OIDs for interface statistics
        if_in_octets_oid = f"1.3.6.1.2.1.2.2.1.10.{interface_index}"  # ifInOctets
        if_out_octets_oid = f"1.3.6.1.2.1.2.2.1.16.{interface_index}"  # ifOutOctets
        if_speed_oid = f"1.3.6.1.2.1.2.2.1.5.{interface_index}"  # ifSpeed
        
        in_octets = self.get_snmp_value(ip, if_in_octets_oid)
        out_octets = self.get_snmp_value(ip, if_out_octets_oid)
        speed = self.get_snmp_value(ip, if_speed_oid)
        
        # Note: For accurate bandwidth, you need to sample twice and calculate delta
        # This is a simplified version
        bandwidth_in_mbps = None
        bandwidth_out_mbps = None
        
        if speed:
            speed_mbps = speed / 1000000  # Convert from bits to Mbps
            
            # Simplified calculation (would need time-based sampling for accuracy)
            if in_octets:
                bandwidth_in_mbps = (in_octets * 8) / 1000000  # Approximate
            if out_octets:
                bandwidth_out_mbps = (out_octets * 8) / 1000000  # Approximate
        
        return {
            'bandwidth_in_mbps': round(bandwidth_in_mbps, 2) if bandwidth_in_mbps else None,
            'bandwidth_out_mbps': round(bandwidth_out_mbps, 2) if bandwidth_out_mbps else None,
            'interface_speed_mbps': round(speed / 1000000, 2) if speed else None
        }
    
    def get_cpu_usage(self, ip: str) -> Optional[float]:
        """
        Get CPU usage percentage (Cisco devices)
        
        Args:
            ip: Device IP address
        
        Returns:
            CPU usage percentage or None
        """
        # Cisco CPU OID (1 minute average)
        cpu_oid = "1.3.6.1.4.1.9.9.109.1.1.1.1.5.1"
        cpu_usage = self.get_snmp_value(ip, cpu_oid)
        return round(cpu_usage, 2) if cpu_usage is not None else None
    
    def get_memory_usage(self, ip: str) -> Optional[float]:
        """
        Get memory usage percentage (Cisco devices)
        
        Args:
            ip: Device IP address
        
        Returns:
            Memory usage percentage or None
        """
        # Cisco Memory OID (used memory percentage)
        memory_oid = "1.3.6.1.4.1.9.9.48.1.1.1.5.1"
        memory_usage = self.get_snmp_value(ip, memory_oid)
        return round(memory_usage, 2) if memory_usage is not None else None
    
    def monitor_device(self, ip: str, save_to_db: bool = True) -> Dict:
        """
        Perform comprehensive monitoring of a device
        
        Args:
            ip: Device IP address
            save_to_db: Whether to save results to database
        
        Returns:
            Dictionary with all monitoring metrics
        """
        logger.info(f"Monitoring device: {ip}")
        
        # Get ping statistics
        ping_results = self.ping_monitor.ping_device(ip)
        
        # Get SNMP metrics (may fail if SNMP not available)
        bandwidth = self.get_bandwidth_utilization(ip)
        cpu_usage = self.get_cpu_usage(ip)
        memory_usage = self.get_memory_usage(ip)
        
        result = {
            'ip': ip,
            'is_reachable': ping_results['is_reachable'],
            'latency_ms': ping_results['latency_ms'],
            'packet_loss_percent': ping_results['packet_loss_percent'],
            'bandwidth_in_mbps': bandwidth.get('bandwidth_in_mbps'),
            'bandwidth_out_mbps': bandwidth.get('bandwidth_out_mbps'),
            'cpu_usage_percent': cpu_usage,
            'memory_usage_percent': memory_usage
        }
        
        # Save to database
        if save_to_db:
            device = self.db.get_device_by_ip(ip)
            if device:
                self.db.add_monitoring_data(
                    device_id=device['device_id'],
                    latency_ms=result['latency_ms'],
                    packet_loss_percent=result['packet_loss_percent'],
                    bandwidth_in_mbps=result['bandwidth_in_mbps'],
                    bandwidth_out_mbps=result['bandwidth_out_mbps'],
                    is_reachable=result['is_reachable']
                )
        
        logger.info(f"Monitoring complete for {ip}: "
                   f"Latency={result['latency_ms']}ms, "
                   f"Packet Loss={result['packet_loss_percent']}%")
        
        return result

