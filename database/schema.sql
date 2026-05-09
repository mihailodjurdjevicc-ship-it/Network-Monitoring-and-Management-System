CREATE DATABASE IF NOT EXISTS nmms_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE nmms_db;

-- Network Devices Table
CREATE TABLE IF NOT EXISTS devices (
    device_id INT AUTO_INCREMENT PRIMARY KEY,
    ip_address VARCHAR(45) NOT NULL UNIQUE,
    hostname VARCHAR(255),
    device_type ENUM('router', 'switch', 'firewall', 'server', 'access_point', 'other') DEFAULT 'other',
    vendor VARCHAR(100),
    model VARCHAR(100),
    os_version VARCHAR(100),
    snmp_community VARCHAR(50),
    snmp_version ENUM('v1', 'v2c', 'v3') DEFAULT 'v2c',
    ssh_username VARCHAR(100),
    ssh_port INT DEFAULT 22,
    status ENUM('active', 'inactive', 'maintenance') DEFAULT 'active',
    location VARCHAR(255),
    description TEXT,
    first_discovered DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_seen DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_ip_address (ip_address),
    INDEX idx_status (status),
    INDEX idx_device_type (device_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Network Monitoring Data Table
CREATE TABLE IF NOT EXISTS monitoring_data (
    monitoring_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    device_id INT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    latency_ms DECIMAL(10, 2),
    packet_loss_percent DECIMAL(5, 2),
    bandwidth_in_mbps DECIMAL(10, 2),
    bandwidth_out_mbps DECIMAL(10, 2),
    cpu_usage_percent DECIMAL(5, 2),
    memory_usage_percent DECIMAL(5, 2),
    interface_errors_in INT DEFAULT 0,
    interface_errors_out INT DEFAULT 0,
    is_reachable BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE,
    INDEX idx_device_timestamp (device_id, timestamp),
    INDEX idx_timestamp (timestamp),
    INDEX idx_reachable (is_reachable)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Device Configurations Table
CREATE TABLE IF NOT EXISTS configurations (
    config_id INT AUTO_INCREMENT PRIMARY KEY,
    device_id INT NOT NULL,
    config_text LONGTEXT NOT NULL,
    config_hash VARCHAR(64) NOT NULL,
    version_number INT NOT NULL,
    backup_method ENUM('ssh', 'telnet', 'snmp', 'manual') DEFAULT 'ssh',
    backup_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100),
    notes TEXT,
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE,
    INDEX idx_device_version (device_id, version_number),
    INDEX idx_backup_timestamp (backup_timestamp),
    INDEX idx_config_hash (config_hash)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Alerts Table
CREATE TABLE IF NOT EXISTS alerts (
    alert_id INT AUTO_INCREMENT PRIMARY KEY,
    device_id INT,
    alert_type ENUM('device_down', 'high_latency', 'high_packet_loss', 'high_bandwidth', 'config_change', 'threshold_exceeded', 'other') NOT NULL,
    severity ENUM('critical', 'high', 'medium', 'low', 'info') DEFAULT 'medium',
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    threshold_value DECIMAL(10, 2),
    actual_value DECIMAL(10, 2),
    status ENUM('open', 'acknowledged', 'resolved', 'closed') DEFAULT 'open',
    acknowledged_by VARCHAR(100),
    acknowledged_at DATETIME,
    resolved_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE SET NULL,
    INDEX idx_device_status (device_id, status),
    INDEX idx_alert_type (alert_type),
    INDEX idx_severity (severity),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Network Topology Table
CREATE TABLE IF NOT EXISTS network_topology (
    topology_id INT AUTO_INCREMENT PRIMARY KEY,
    source_device_id INT NOT NULL,
    destination_device_id INT NOT NULL,
    source_interface VARCHAR(100),
    destination_interface VARCHAR(100),
    connection_type ENUM('ethernet', 'fiber', 'wireless', 'other') DEFAULT 'ethernet',
    bandwidth_mbps INT,
    discovered_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_device_id) REFERENCES devices(device_id) ON DELETE CASCADE,
    FOREIGN KEY (destination_device_id) REFERENCES devices(device_id) ON DELETE CASCADE,
    INDEX idx_source_device (source_device_id),
    INDEX idx_destination_device (destination_device_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Monitoring Thresholds Table
CREATE TABLE IF NOT EXISTS monitoring_thresholds (
    threshold_id INT AUTO_INCREMENT PRIMARY KEY,
    device_id INT,
    threshold_type ENUM('latency', 'packet_loss', 'bandwidth', 'cpu', 'memory') NOT NULL,
    threshold_value DECIMAL(10, 2) NOT NULL,
    comparison_operator ENUM('>', '<', '>=', '<=', '=') DEFAULT '>',
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE,
    INDEX idx_device_type (device_id, threshold_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Device Availability Statistics Table
CREATE TABLE IF NOT EXISTS device_availability (
    availability_id INT AUTO_INCREMENT PRIMARY KEY,
    device_id INT NOT NULL,
    date DATE NOT NULL,
    total_checks INT DEFAULT 0,
    successful_checks INT DEFAULT 0,
    failed_checks INT DEFAULT 0,
    availability_percent DECIMAL(5, 2),
    avg_latency_ms DECIMAL(10, 2),
    max_latency_ms DECIMAL(10, 2),
    min_latency_ms DECIMAL(10, 2),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (device_id) REFERENCES devices(device_id) ON DELETE CASCADE,
    UNIQUE KEY unique_device_date (device_id, date),
    INDEX idx_date (date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Insert default thresholds
INSERT INTO monitoring_thresholds (device_id, threshold_type, threshold_value, comparison_operator) VALUES
(NULL, 'latency', 100.00, '>'),
(NULL, 'packet_loss', 5.00, '>'),
(NULL, 'bandwidth', 80.00, '>'),
(NULL, 'cpu', 85.00, '>'),
(NULL, 'memory', 90.00, '>');

-- Create views for common queries
CREATE OR REPLACE VIEW device_status_summary AS
SELECT 
    d.device_id,
    d.ip_address,
    d.hostname,
    d.device_type,
    d.status,
    COALESCE(md.latency_ms, 0) as last_latency,
    COALESCE(md.packet_loss_percent, 0) as last_packet_loss,
    md.is_reachable,
    md.timestamp as last_check
FROM devices d
LEFT JOIN (
    SELECT device_id, latency_ms, packet_loss_percent, is_reachable, timestamp
    FROM monitoring_data
    WHERE (device_id, timestamp) IN (
        SELECT device_id, MAX(timestamp)
        FROM monitoring_data
        GROUP BY device_id
    )
) md ON d.device_id = md.device_id;

CREATE OR REPLACE VIEW active_alerts_summary AS
SELECT 
    a.alert_id,
    d.ip_address,
    d.hostname,
    a.alert_type,
    a.severity,
    a.title,
    a.status,
    a.created_at
FROM alerts a
LEFT JOIN devices d ON a.device_id = d.device_id
WHERE a.status IN ('open', 'acknowledged')
ORDER BY 
    CASE a.severity
        WHEN 'critical' THEN 1
        WHEN 'high' THEN 2
        WHEN 'medium' THEN 3
        WHEN 'low' THEN 4
        ELSE 5
    END,
    a.created_at DESC;

