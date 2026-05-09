"""
Network Scanner Module
Discovers network devices using ICMP and SNMP
"""

import ipaddress
import socket
import subprocess
import threading
from typing import List, Dict, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import ping3
from src.utils.logger import setup_logger
from src.database.db_manager import DatabaseManager

logger = setup_logger("NMMS.Discovery")


class NetworkScanner:
    """Scans network for devices and adds them to inventory"""
    
    def __init__(self, db_manager: DatabaseManager = None):
        """
        Initialize network scanner
        
        Args:
            db_manager: DatabaseManager instance (optional)
        """
        self.db = db_manager or DatabaseManager()
        self.scan_timeout = 3
        self.max_threads = 50
    
    def ping_host(self, ip: str, timeout: float = 3) -> bool:
        """
        Ping a host to check if it's reachable
        
        Args:
            ip: IP address to ping
            timeout: Timeout in seconds
        
        Returns:
            True if host is reachable, False otherwise
        """
        try:
            response_time = ping3.ping(ip, timeout=timeout)
            return response_time is not None
        except Exception as e:
            logger.debug(f"Ping failed for {ip}: {e}")
            return False
    
    def get_hostname(self, ip: str) -> Optional[str]:
        """
        Get hostname for an IP address
        
        Args:
            ip: IP address
        
        Returns:
            Hostname or None
        """
        try:
            hostname = socket.gethostbyaddr(ip)[0]
            return hostname
        except (socket.herror, socket.gaierror):
            return None
    
    def detect_device_type(self, ip: str) -> str:
        """
        Attempt to detect device type based on open ports
        
        Args:
            ip: IP address to check
        
        Returns:
            Detected device type
        """
        common_ports = {
            'router': [23, 80, 443, 161],  # Telnet, HTTP, HTTPS, SNMP
            'switch': [23, 80, 161],
            'firewall': [443, 22, 161],
            'server': [22, 80, 443, 3389, 3306],
        }
        
        detected_type = 'other'
        max_matches = 0
        
        for device_type, ports in common_ports.items():
            matches = 0
            for port in ports[:3]:  # Check first 3 ports for speed
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(0.5)
                    result = sock.connect_ex((ip, port))
                    sock.close()
                    if result == 0:
                        matches += 1
                except:
                    pass
            
            if matches > max_matches:
                max_matches = matches
                detected_type = device_type
        
        return detected_type if max_matches > 0 else 'other'
    
    def scan_single_host(self, ip: str) -> Optional[Dict]:
        """
        Scan a single host and return device information
        
        Args:
            ip: IP address to scan
        
        Returns:
            Dictionary with device information or None
        """
        try:
            if not self.ping_host(ip, self.scan_timeout):
                return None
            
            hostname = self.get_hostname(ip)
            device_type = self.detect_device_type(ip)
            
            device_info = {
                'ip': ip,
                'hostname': hostname,
                'device_type': device_type,
                'reachable': True
            }
            
            logger.info(f"Discovered device: {ip} ({hostname or 'Unknown'}) - {device_type}")
            return device_info
            
        except Exception as e:
            logger.error(f"Error scanning {ip}: {e}")
            return None
    
    def scan_network(self, network: str, save_to_db: bool = True) -> List[Dict]:
        """
        Scan a network subnet for devices
        
        Args:
            network: Network in CIDR notation (e.g., '192.168.1.0/24')
            save_to_db: Whether to save discovered devices to database
        
        Returns:
            List of discovered devices
        """
        logger.info(f"Starting network scan: {network}")
        discovered_devices = []
        
        try:
            # Parse network
            net = ipaddress.ip_network(network, strict=False)
            ip_list = [str(ip) for ip in net.hosts()]
            
            logger.info(f"Scanning {len(ip_list)} IP addresses...")
            
            # Use thread pool for concurrent scanning
            with ThreadPoolExecutor(max_workers=self.max_threads) as executor:
                future_to_ip = {
                    executor.submit(self.scan_single_host, ip): ip 
                    for ip in ip_list
                }
                
                for future in as_completed(future_to_ip):
                    ip = future_to_ip[future]
                    try:
                        device = future.result()
                        if device:
                            discovered_devices.append(device)
                            
                            # Save to database if requested
                            if save_to_db:
                                self.db.add_device(
                                    ip_address=device['ip'],
                                    hostname=device['hostname'],
                                    device_type=device['device_type']
                                )
                    except Exception as e:
                        logger.error(f"Error processing {ip}: {e}")
            
            logger.info(f"Scan complete. Discovered {len(discovered_devices)} devices")
            return discovered_devices
            
        except ValueError as e:
            logger.error(f"Invalid network format: {network} - {e}")
            return []
        except Exception as e:
            logger.error(f"Error during network scan: {e}")
            return []
    
    def scan_ip_range(self, start_ip: str, end_ip: str, save_to_db: bool = True) -> List[Dict]:
        """
        Scan a range of IP addresses
        
        Args:
            start_ip: Starting IP address
            end_ip: Ending IP address
            save_to_db: Whether to save discovered devices to database
        
        Returns:
            List of discovered devices
        """
        try:
            start = ipaddress.IPv4Address(start_ip)
            end = ipaddress.IPv4Address(end_ip)
            
            ip_list = [str(ipaddress.IPv4Address(ip)) 
                      for ip in range(int(start), int(end) + 1)]
            
            discovered_devices = []
            
            with ThreadPoolExecutor(max_workers=self.max_threads) as executor:
                future_to_ip = {
                    executor.submit(self.scan_single_host, ip): ip 
                    for ip in ip_list
                }
                
                for future in as_completed(future_to_ip):
                    ip = future_to_ip[future]
                    try:
                        device = future.result()
                        if device:
                            discovered_devices.append(device)
                            if save_to_db:
                                self.db.add_device(
                                    ip_address=device['ip'],
                                    hostname=device['hostname'],
                                    device_type=device['device_type']
                                )
                    except Exception as e:
                        logger.error(f"Error processing {ip}: {e}")
            
            return discovered_devices
            
        except Exception as e:
            logger.error(f"Error scanning IP range: {e}")
            return []

