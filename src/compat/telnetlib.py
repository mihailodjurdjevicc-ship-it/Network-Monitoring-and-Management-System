"""
Compatibility shim for telnetlib (removed in Python 3.13)
This provides a minimal implementation for netmiko compatibility
"""

import sys

if sys.version_info >= (3, 13):
    # Python 3.13+ - telnetlib was removed
    # Provide minimal stubs for netmiko compatibility
    
    # Telnet constants (from Python 3.12 telnetlib)
    IAC = bytes([255])
    DONT = bytes([254])
    DO = bytes([253])
    WONT = bytes([252])
    WILL = bytes([251])
    SB = bytes([250])
    SE = bytes([240])
    TTYPE = bytes([24])
    ECHO = bytes([1])
    SGA = bytes([3])
    NAWS = bytes([31])
    LINEMODE = bytes([34])
    # Add more common constants
    BINARY = bytes([0])
    GA = bytes([249])
    DM = bytes([242])
    BRK = bytes([243])
    IP = bytes([244])
    AO = bytes([245])
    AYT = bytes([246])
    EC = bytes([247])
    EL = bytes([248])
    
    class Telnet:
        """Minimal telnet stub for compatibility"""
        def __init__(self, *args, **kwargs):
            raise NotImplementedError(
                "telnetlib was removed in Python 3.13. "
                "Please use SSH instead of Telnet for device connections. "
                "Netmiko will use SSH by default."
            )
        
        def close(self):
            pass
        
        def read_until(self, *args, **kwargs):
            raise NotImplementedError("Telnet not supported in Python 3.13+")
        
        def write(self, *args, **kwargs):
            raise NotImplementedError("Telnet not supported in Python 3.13+")
    
    # Create a module-like object with all needed attributes
    class TelnetModule:
        Telnet = Telnet
        IAC = IAC
        DONT = DONT
        DO = DO
        WONT = WONT
        WILL = WILL
        SB = SB
        SE = SE
        TTYPE = TTYPE
        ECHO = ECHO
        SGA = SGA
        NAWS = NAWS
        LINEMODE = LINEMODE
        BINARY = BINARY
        GA = GA
        DM = DM
        BRK = BRK
        IP = IP
        AO = AO
        AYT = AYT
        EC = EC
        EL = EL
    
    # Make it available as telnetlib BEFORE netmiko imports it
    sys.modules['telnetlib'] = TelnetModule()
else:
    # Python < 3.13 - use the real telnetlib
    import telnetlib

