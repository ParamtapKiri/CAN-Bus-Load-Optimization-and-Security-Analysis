import can
import hmac
import hashlib
import time
import struct
from typing import Tuple, Optional

class CANMessageAuthenticator:
    """Lightweight message authentication for CAN"""
    
    def __init__(self, shared_key: bytes):
        """
        Initialize authenticator
        
        Args:
            shared_key: Shared secret key (16-32 bytes recommended)
        """
        self.shared_key = shared_key
        self.mac_length = 4  # 4 bytes (32 bits) for MAC - tradeoff for CAN payload limit
    
    def sign_message(self, can_id: int, data: bytes, timestamp: Optional[float] = None) -> bytes:
        """
        Sign message with truncated HMAC
        
        Args:
            can_id: CAN identifier
            data: Message payload (max 4 bytes to leave room for MAC)
            timestamp: Optional timestamp (default: current time)
        
        Returns:
            Authenticated payload (data + MAC)
        """
        if len(data) > (8 - self.mac_length):
            raise ValueError(f"Data too long: max {8 - self.mac_length} bytes")
        
        if timestamp is None:
            timestamp = time.time()
        
        # Create message to authenticate: CAN_ID || timestamp || data
        timestamp_bytes = struct.pack('>I', int(timestamp * 1000) & 0xFFFFFFFF)  # Milliseconds, 4 bytes
        message = struct.pack('>H', can_id) + timestamp_bytes + data
        
        # Compute HMAC-SHA256
        mac = hmac.new(self.shared_key, message, hashlib.sha256).digest()
        
        # Truncate to mac_length bytes
        truncated_mac = mac[:self.mac_length]
        
        # Concatenate data + MAC
        authenticated_payload = data + truncated_mac
        
        return authenticated_payload
    
    def verify_message(self, can_id: int, payload: bytes, timestamp: float, 
                       time_window_ms: float = 500) -> Tuple[bool, Optional[bytes]]:
        """
        Verify authenticated message
        
        Args:
            can_id: CAN identifier
            payload: Received payload (data + MAC)
            timestamp: Timestamp when message was received
            time_window_ms: Acceptable time window for replay protection
        
        Returns:
            (is_valid, data) tuple
        """
        if len(payload) < self.mac_length:
            return False, None
        
        # Split payload
        data = payload[:-self.mac_length]
        received_mac = payload[-self.mac_length:]
        
        # Reconstruct message with received timestamp
        timestamp_bytes = struct.pack('>I', int(timestamp * 1000) & 0xFFFFFFFF)
        message = struct.pack('>H', can_id) + timestamp_bytes + data
        
        # Compute expected MAC
        expected_mac = hmac.new(self.shared_key, message, hashlib.sha256).digest()
        truncated_expected_mac = expected_mac[:self.mac_length]
        
        # Constant-time comparison
        is_valid = hmac.compare_digest(received_mac, truncated_expected_mac)
        
        # Additional timestamp-based freshness check could be added here
        
        if is_valid:
            return True, data
        else:
            return False, None

# Example usage
if __name__ == "__main__":
    # Shared secret key (in real system, securely distributed)
    shared_key = b"SecureCANKey1234567890123456"
    
    # Create authenticator
    auth = CANMessageAuthenticator(shared_key)
    
    # Sign message
    can_id = 0x100
    original_data = bytes([0x12, 0x34, 0x56, 0x78])
    
    authenticated_payload = auth.sign_message(can_id, original_data)
    
    print(f"Original data: {original_data.hex()}")
    print(f"Authenticated payload: {authenticated_payload.hex()}")
    print(f"MAC (last {auth.mac_length} bytes): {authenticated_payload[-auth.mac_length:].hex()}")
    
    # Verify message
    timestamp = time.time()
    is_valid, recovered_data = auth.verify_message(can_id, authenticated_payload, timestamp)
    
    print(f"\nVerification result: {is_valid}")
    print(f"Recovered data: {recovered_data.hex() if recovered_data else 'None'}")
    
    # Test with tampered message
    tampered_payload = authenticated_payload[:-1] + bytes([authenticated_payload[-1] ^ 0xFF])
    is_valid, recovered_data = auth.verify_message(can_id, tampered_payload, timestamp)
    
    print(f"\nTampered message verification: {is_valid}")