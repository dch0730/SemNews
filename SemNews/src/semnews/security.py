import ctypes
import os
from ctypes import wintypes

class DATA_BLOB(ctypes.Structure):
    _fields_ = [
        ('cbData', wintypes.DWORD),
        ('pbData', ctypes.POINTER(ctypes.c_char))
    ]

def encrypt_api_key(api_key: str) -> str:
    """
    Encrypts the API key using Windows DPAPI.
    Returns a hex-encoded string on success, or the original key (as fallback) if not on Windows.
    """
    if not api_key:
        return ""
        
    # Windows가 아니면 평문 그대로 폴백 반환
    if os.name != 'nt':
        return api_key
        
    try:
        import binascii
        data_bytes = api_key.encode('utf-8')
        in_blob = DATA_BLOB(
            len(data_bytes), 
            ctypes.cast(ctypes.create_string_buffer(data_bytes), ctypes.POINTER(ctypes.c_char))
        )
        out_blob = DATA_BLOB()
        
        # CRYPTPROTECT_UI_FORBIDDEN = 0x01
        success = ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(in_blob),
            wintypes.LPCWSTR("SemNews_API_Key"),
            None,
            None,
            None,
            0x01,
            ctypes.byref(out_blob)
        )
        
        if success:
            encrypted_bytes = ctypes.string_at(out_blob.pbData, out_blob.cbData)
            ctypes.windll.kernel32.LocalFree(out_blob.pbData)
            return binascii.hexlify(encrypted_bytes).decode('utf-8')
    except Exception:
        pass
        
    return api_key

def decrypt_api_key(encrypted_hex: str) -> str:
    """
    Decrypts the hex-encoded API key using Windows DPAPI.
    If decryption fails or it's not a hex string, returns the input as-is (for legacy plain keys).
    """
    if not encrypted_hex:
        return ""
        
    if os.name != 'nt':
        return encrypted_hex
        
    try:
        import binascii
        # Hex 문자열 유효성 검사 겸 바이트 변환
        encrypted_bytes = binascii.unhexlify(encrypted_hex.encode('utf-8'))
        
        in_blob = DATA_BLOB(
            len(encrypted_bytes), 
            ctypes.cast(ctypes.create_string_buffer(encrypted_bytes), ctypes.POINTER(ctypes.c_char))
        )
        out_blob = DATA_BLOB()
        
        # CRYPTPROTECT_UI_FORBIDDEN = 0x01
        success = ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(in_blob),
            None,
            None,
            None,
            None,
            0x01,
            ctypes.byref(out_blob)
        )
        
        if success:
            decrypted_bytes = ctypes.string_at(out_blob.pbData, out_blob.cbData)
            ctypes.windll.kernel32.LocalFree(out_blob.pbData)
            return decrypted_bytes.decode('utf-8')
    except Exception:
        pass
        
    return encrypted_hex
