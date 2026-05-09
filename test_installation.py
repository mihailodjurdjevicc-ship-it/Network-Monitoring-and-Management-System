"""
Installation Test Script
Tests if NMMS is properly installed and configured
"""

import sys
import os

def test_imports():
    """Test if all required modules can be imported"""
    print("="*60)
    print("TEST 1: Testing Python Imports")
    print("="*60)
    
    try:
        from src.database.db_manager import DatabaseManager
        print("[OK] DatabaseManager imported successfully")
    except ImportError as e:
        print(f"[FAIL] Failed to import DatabaseManager: {e}")
        return False
    
    try:
        from src.discovery.network_scanner import NetworkScanner
        print("[OK] NetworkScanner imported successfully")
    except ImportError as e:
        print(f"[FAIL] Failed to import NetworkScanner: {e}")
        return False
    
    try:
        from src.monitoring.performance_monitor import PerformanceMonitor
        print("[OK] PerformanceMonitor imported successfully")
    except ImportError as e:
        print(f"[FAIL] Failed to import PerformanceMonitor: {e}")
        return False
    
    try:
        from src.config_management.config_backup import ConfigBackup
        print("[OK] ConfigBackup imported successfully")
    except ImportError as e:
        print(f"[FAIL] Failed to import ConfigBackup: {e}")
        return False
    
    try:
        from src.alerts.alert_manager import AlertManager
        print("[OK] AlertManager imported successfully")
    except ImportError as e:
        print(f"[FAIL] Failed to import AlertManager: {e}")
        return False
    
    print("\n[OK] All imports successful!\n")
    return True


def test_database_connection():
    """Test database connection"""
    print("="*60)
    print("TEST 2: Testing Database Connection")
    print("="*60)
    
    try:
        from src.database.db_manager import DatabaseManager
        db = DatabaseManager()
        print("[OK] DatabaseManager initialized")
        
        # Try to get all devices (tests connection)
        devices = db.get_all_devices()
        print(f"[OK] Database connection successful! Found {len(devices)} devices in database")
        
        # Test query execution
        result = db.execute_query("SELECT COUNT(*) as count FROM devices")
        print(f"[OK] Query execution successful")
        
        print("\n[OK] Database connection test passed!\n")
        return True
        
    except Exception as e:
        print(f"[FAIL] Database connection failed: {e}")
        print("\nTroubleshooting:")
        print("  1. Check if MySQL is running")
        print("  2. Verify credentials in config/.env")
        print("  3. Ensure database exists: mysql -u root -p")
        print("  4. Import schema: mysql -u nmms_user -p nmms_db < database/schema.sql\n")
        return False


def test_database_tables():
    """Test if all required tables exist"""
    print("="*60)
    print("TEST 3: Testing Database Tables")
    print("="*60)
    
    try:
        from src.database.db_manager import DatabaseManager
        db = DatabaseManager()
        
        required_tables = [
            'devices',
            'monitoring_data',
            'configurations',
            'alerts',
            'network_topology',
            'monitoring_thresholds',
            'device_availability'
        ]
        
        all_exist = True
        for table in required_tables:
            try:
                result = db.execute_query(f"SELECT COUNT(*) as count FROM {table}")
                print(f"[OK] Table '{table}' exists")
            except Exception as e:
                print(f"[FAIL] Table '{table}' missing or error: {e}")
                all_exist = False
        
        if all_exist:
            print("\n[OK] All required tables exist!\n")
        else:
            print("\n[FAIL] Some tables are missing. Run: mysql -u nmms_user -p nmms_db < database/schema.sql\n")
        
        return all_exist
        
    except Exception as e:
        print(f"[FAIL] Error checking tables: {e}\n")
        return False


def test_configuration_files():
    """Test if configuration files exist"""
    print("="*60)
    print("TEST 4: Testing Configuration Files")
    print("="*60)
    
    config_files = [
        'config/.env',
        'config/config.ini'
    ]
    
    all_exist = True
    for config_file in config_files:
        if os.path.exists(config_file):
            print(f"[OK] {config_file} exists")
        else:
            print(f"[FAIL] {config_file} missing")
            print(f"  Create it from: {config_file}.example")
            all_exist = False
    
        if all_exist:
            print("\n[OK] Configuration files exist!\n")
        else:
            print("\n[FAIL] Some configuration files are missing.\n")
    
    return all_exist


def test_basic_functionality():
    """Test basic functionality"""
    print("="*60)
    print("TEST 5: Testing Basic Functionality")
    print("="*60)
    
    try:
        from src.database.db_manager import DatabaseManager
        from src.utils.logger import setup_logger
        
        db = DatabaseManager()
        logger = setup_logger("Test")
        
        # Test adding a test device
        print("Testing device addition...")
        test_ip = "127.0.0.1"
        
        # Check if test device already exists
        existing = db.get_device_by_ip(test_ip)
        if existing:
            print(f"[OK] Test device {test_ip} already exists (ID: {existing['device_id']})")
        else:
            device_id = db.add_device(
                ip_address=test_ip,
                hostname="localhost-test",
                device_type="server",
                location="Test"
            )
            print(f"[OK] Test device added successfully (ID: {device_id})")
        
        # Test monitoring data insertion
        print("Testing monitoring data insertion...")
        device = db.get_device_by_ip(test_ip)
        if device:
            db.add_monitoring_data(
                device_id=device['device_id'],
                latency_ms=1.5,
                packet_loss_percent=0.0,
                is_reachable=True
            )
            print("[OK] Monitoring data inserted successfully")
        
        # Test alert creation
        print("Testing alert creation...")
        alert_id = db.add_alert(
            device_id=device['device_id'] if device else None,
            alert_type="other",
            severity="info",
            title="Test Alert",
            message="This is a test alert"
        )
        print(f"[OK] Alert created successfully (ID: {alert_id})")
        
        print("\n[OK] Basic functionality test passed!\n")
        return True
        
    except Exception as e:
        print(f"[FAIL] Basic functionality test failed: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_network_scanning():
    """Test network scanning (optional - requires network access)"""
    print("="*60)
    print("TEST 6: Testing Network Scanning (Optional)")
    print("="*60)
    
    try:
        from src.discovery.network_scanner import NetworkScanner
        from src.database.db_manager import DatabaseManager
        
        db = DatabaseManager()
        scanner = NetworkScanner(db)
        
        print("Testing ping functionality...")
        # Test ping to localhost
        is_reachable = scanner.ping_host("127.0.0.1", timeout=2)
        if is_reachable:
            print("[OK] Ping to localhost successful")
        else:
            print("⚠ Ping to localhost failed (may be normal on some systems)")
        
        print("\nNote: Full network scanning requires network access and may take time.")
        print("      Run manually with: python src/main.py --discover <network>\n")
        
        return True
        
    except Exception as e:
        print(f"[SKIP] Network scanning test skipped: {e}\n")
        return True  # Don't fail on this


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("NMMS Installation Test Suite")
    print("="*60 + "\n")
    
    tests = [
        ("Python Imports", test_imports),
        ("Database Connection", test_database_connection),
        ("Database Tables", test_database_tables),
        ("Configuration Files", test_configuration_files),
        ("Basic Functionality", test_basic_functionality),
        ("Network Scanning", test_network_scanning),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"[FAIL] {test_name} failed with exception: {e}\n")
            results.append((test_name, False))
    
    # Summary
    print("="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status}: {test_name}")
    
    print("\n" + "="*60)
    print(f"Results: {passed}/{total} tests passed")
    print("="*60 + "\n")
    
    if passed == total:
        print("[SUCCESS] All tests passed! Your installation is ready to use.")
        print("\nNext steps:")
        print("  1. Run: python src/main.py --status")
        print("  2. Discover network: python src/main.py --discover <network>")
        print("  3. Start monitoring: python src/main.py --monitor")
    else:
        print("[WARNING] Some tests failed. Please review the errors above.")
        print("  See SETUP.md for detailed setup instructions.")
    
    return passed == total


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)

