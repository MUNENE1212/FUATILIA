"""
Encryption Module

Utilities for encrypting and decrypting sensitive data
using industry-standard encryption algorithms.
"""
import base64
import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, Optional, Tuple, Union

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


class EncryptionAlgorithm(str, Enum):
    """Supported encryption algorithms."""

    AES_256_GCM = "aes-256-gcm"
    FERNET = "fernet"
    RSA_2048 = "rsa-2048"


@dataclass
class EncryptionConfig:
    """Encryption configuration settings."""

    # Default algorithm
    default_algorithm: EncryptionAlgorithm = EncryptionAlgorithm.AES_256_GCM

    # Key derivation settings
    kdf_iterations: int = 100000
    kdf_salt_length: int = 16

    # AES settings
    aes_key_length: int = 32  # 256 bits
    aes_iv_length: int = 12  # 96 bits for GCM
    aes_tag_length: int = 16  # 128 bits

    # RSA settings
    rsa_key_size: int = 2048
    rsa_public_exponent: int = 65537

    # Token settings
    token_length: int = 32


class KeyManager:
    """
    Encryption key manager.

    Handles key generation, derivation, and storage.
    """

    def __init__(self, master_key: Optional[bytes] = None):
        """
        Initialize key manager.

        Args:
            master_key: Master encryption key (generated if not provided)
        """
        self._master_key = master_key or self._get_or_create_master_key()
        self._fernet = Fernet(base64.urlsafe_b64encode(self._master_key))
        self._rsa_keys: Dict[str, Tuple] = {}  # Cache for RSA key pairs

    def _get_or_create_master_key(self) -> bytes:
        """Get master key from environment or create new one."""
        env_key = os.environ.get("ENCRYPTION_MASTER_KEY")
        if env_key:
            return base64.urlsafe_b64decode(env_key)
        return Fernet.generate_key()

    def generate_key(self, length: int = 32) -> bytes:
        """
        Generate a cryptographically secure random key.

        Args:
            length: Key length in bytes

        Returns:
            Generated key
        """
        return secrets.token_bytes(length)

    def derive_key(
        self,
        password: str,
        salt: Optional[bytes] = None,
        iterations: int = 100000,
        length: int = 32,
    ) -> Tuple[bytes, bytes]:
        """
        Derive encryption key from password.

        Args:
            password: Password string
            salt: Salt bytes (generated if not provided)
            iterations: KDF iterations
            length: Derived key length

        Returns:
            Tuple of (derived_key, salt)
        """
        if salt is None:
            salt = os.urandom(16)

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=length,
            salt=salt,
            iterations=iterations,
            backend=default_backend(),
        )

        key = kdf.derive(password.encode())
        return key, salt

    def get_or_create_rsa_key_pair(self, key_id: str = "default") -> Tuple[bytes, bytes]:
        """
        Get or create RSA key pair.

        Args:
            key_id: Key identifier

        Returns:
            Tuple of (private_key_pem, public_key_pem)
        """
        if key_id in self._rsa_keys:
            return self._rsa_keys[key_id]

        # Generate new key pair
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
            backend=default_backend(),
        )

        # Serialize private key
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

        # Serialize public key
        public_key = private_key.public_key()
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

        self._rsa_keys[key_id] = (private_pem, public_pem)
        return private_pem, public_pem


class SymmetricEncryption:
    """
    Symmetric encryption using AES-256-GCM.

    Provides authenticated encryption with associated data (AEAD).
    """

    def __init__(self, config: Optional[EncryptionConfig] = None):
        """
        Initialize symmetric encryption.

        Args:
            config: Encryption configuration
        """
        self.config = config or EncryptionConfig()

    def encrypt(
        self,
        plaintext: Union[str, bytes],
        key: Optional[bytes] = None,
        associated_data: Optional[bytes] = None,
    ) -> Dict[str, str]:
        """
        Encrypt data using AES-256-GCM.

        Args:
            plaintext: Data to encrypt
            key: Encryption key (generated if not provided)
            associated_data: Additional authenticated data

        Returns:
            Dictionary with encrypted data, IV, tag, and optionally key
        """
        if isinstance(plaintext, str):
            plaintext = plaintext.encode("utf-8")

        # Generate key if not provided
        if key is None:
            key = secrets.token_bytes(self.config.aes_key_length)
            return_key = True
        else:
            return_key = False

        # Generate IV
        iv = secrets.token_bytes(self.config.aes_iv_length)

        # Create cipher
        cipher = Cipher(
            algorithms.AES(key),
            modes.GCM(iv),
            backend=default_backend(),
        )
        encryptor = cipher.encryptor()

        # Add associated data
        if associated_data:
            encryptor.authenticate_additional_data(associated_data)

        # Encrypt
        ciphertext = encryptor.update(plaintext) + encryptor.finalize()

        result = {
            "ciphertext": base64.urlsafe_b64encode(ciphertext).decode(),
            "iv": base64.urlsafe_b64encode(iv).decode(),
            "tag": base64.urlsafe_b64encode(encryptor.tag).decode(),
        }

        if return_key:
            result["key"] = base64.urlsafe_b64encode(key).decode()

        return result

    def decrypt(
        self,
        ciphertext: str,
        key: bytes,
        iv: str,
        tag: str,
        associated_data: Optional[bytes] = None,
    ) -> bytes:
        """
        Decrypt data using AES-256-GCM.

        Args:
            ciphertext: Base64-encoded ciphertext
            key: Decryption key
            iv: Base64-encoded IV
            tag: Base64-encoded authentication tag
            associated_data: Additional authenticated data

        Returns:
            Decrypted plaintext bytes

        Raises:
            ValueError: If decryption fails
        """
        try:
            # Decode inputs
            ct = base64.urlsafe_b64decode(ciphertext)
            iv_bytes = base64.urlsafe_b64decode(iv)
            tag_bytes = base64.urlsafe_b64decode(tag)

            # Create cipher
            cipher = Cipher(
                algorithms.AES(key),
                modes.GCM(iv_bytes, tag_bytes),
                backend=default_backend(),
            )
            decryptor = cipher.decryptor()

            # Add associated data
            if associated_data:
                decryptor.authenticate_additional_data(associated_data)

            # Decrypt
            plaintext = decryptor.update(ct) + decryptor.finalize()
            return plaintext

        except Exception as e:
            logger.error("decryption_failed", error=str(e))
            raise ValueError("Decryption failed") from e


class AsymmetricEncryption:
    """
    Asymmetric encryption using RSA.
    """

    def __init__(self, key_manager: KeyManager):
        """
        Initialize asymmetric encryption.

        Args:
            key_manager: Key manager instance
        """
        self.key_manager = key_manager

    def encrypt(self, plaintext: Union[str, bytes], public_key_pem: bytes) -> bytes:
        """
        Encrypt data using RSA public key.

        Args:
            plaintext: Data to encrypt
            public_key_pem: PEM-encoded public key

        Returns:
            Encrypted ciphertext
        """
        if isinstance(plaintext, str):
            plaintext = plaintext.encode("utf-8")

        public_key = serialization.load_pem_public_key(
            public_key_pem,
            backend=default_backend(),
        )

        ciphertext = public_key.encrypt(
            plaintext,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )

        return ciphertext

    def decrypt(self, ciphertext: bytes, private_key_pem: bytes) -> bytes:
        """
        Decrypt data using RSA private key.

        Args:
            ciphertext: Encrypted data
            private_key_pem: PEM-encoded private key

        Returns:
            Decrypted plaintext

        Raises:
            ValueError: If decryption fails
        """
        try:
            private_key = serialization.load_pem_private_key(
                private_key_pem,
                password=None,
                backend=default_backend(),
            )

            plaintext = private_key.decrypt(
                ciphertext,
                padding.OAEP(
                    mgf=padding.MGF1(algorithm=hashes.SHA256()),
                    algorithm=hashes.SHA256(),
                    label=None,
                ),
            )

            return plaintext

        except Exception as e:
            logger.error("rsa_decryption_failed", error=str(e))
            raise ValueError("RSA decryption failed") from e


class DataEncryption:
    """
    High-level data encryption utilities.

    Provides easy-to-use encryption for common use cases.
    """

    def __init__(
        self,
        key_manager: Optional[KeyManager] = None,
        config: Optional[EncryptionConfig] = None,
    ):
        """
        Initialize data encryption.

        Args:
            key_manager: Key manager instance
            config: Encryption configuration
        """
        self.key_manager = key_manager or KeyManager()
        self.config = config or EncryptionConfig()
        self.symmetric = SymmetricEncryption(self.config)
        self.asymmetric = AsymmetricEncryption(self.key_manager)

    def encrypt_field(self, value: str, context: Optional[str] = None) -> str:
        """
        Encrypt a single field value.

        Args:
            value: Value to encrypt
            context: Optional context for associated data

        Returns:
            Encrypted value string (format: iv:ciphertext:tag)
        """
        associated_data = context.encode() if context else None

        result = self.symmetric.encrypt(
            value,
            associated_data=associated_data,
        )

        return f"{result['iv']}:{result['ciphertext']}:{result['tag']}"

    def decrypt_field(self, encrypted_value: str, context: Optional[str] = None) -> str:
        """
        Decrypt a single field value.

        Args:
            encrypted_value: Encrypted value string
            context: Optional context for associated data

        Returns:
            Decrypted value

        Raises:
            ValueError: If decryption fails
        """
        try:
            parts = encrypted_value.split(":")
            if len(parts) != 3:
                raise ValueError("Invalid encrypted value format")

            iv, ciphertext, tag = parts
            associated_data = context.encode() if context else None

            # Use master key for field encryption
            key = self.key_manager._master_key[:32]

            plaintext = self.symmetric.decrypt(
                ciphertext,
                key,
                iv,
                tag,
                associated_data,
            )

            return plaintext.decode("utf-8")

        except Exception as e:
            logger.error("field_decryption_failed", error=str(e))
            raise ValueError("Field decryption failed") from e

    def encrypt_document(
        self,
        document: Dict[str, Any],
        encrypted_fields: list[str],
    ) -> Dict[str, Any]:
        """
        Encrypt specific fields in a document.

        Args:
            document: Document dictionary
            encrypted_fields: List of field names to encrypt

        Returns:
            Document with encrypted fields
        """
        result = document.copy()

        for field in encrypted_fields:
            if field in result and result[field] is not None:
                value = str(result[field])
                result[field] = self.encrypt_field(value, context=field)

        return result

    def decrypt_document(
        self,
        document: Dict[str, Any],
        encrypted_fields: list[str],
    ) -> Dict[str, Any]:
        """
        Decrypt specific fields in a document.

        Args:
            document: Document with encrypted fields
            encrypted_fields: List of field names to decrypt

        Returns:
            Document with decrypted fields
        """
        result = document.copy()

        for field in encrypted_fields:
            if field in result and result[field] is not None:
                try:
                    result[field] = self.decrypt_field(result[field], context=field)
                except ValueError:
                    # Keep original value if decryption fails
                    pass

        return result

    def hash_value(self, value: str, salt: Optional[str] = None) -> str:
        """
        Create a secure hash of a value.

        Args:
            value: Value to hash
            salt: Optional salt (generated if not provided)

        Returns:
            Hash string (format: salt:hash)
        """
        if salt is None:
            salt = secrets.token_hex(16)

        hash_value = hashlib.pbkdf2_hmac(
            "sha256",
            value.encode(),
            salt.encode(),
            100000,
        )

        return f"{salt}:{hash_value.hex()}"

    def verify_hash(self, value: str, hash_string: str) -> bool:
        """
        Verify a value against a hash.

        Args:
            value: Value to verify
            hash_string: Hash string to compare against

        Returns:
            True if value matches hash
        """
        try:
            salt, stored_hash = hash_string.split(":")
            new_hash = hashlib.pbkdf2_hmac(
                "sha256",
                value.encode(),
                salt.encode(),
                100000,
            )
            return hmac.compare_digest(new_hash.hex(), stored_hash)
        except Exception:
            return False

    def generate_token(self, length: int = 32) -> str:
        """
        Generate a secure random token.

        Args:
            length: Token length in bytes

        Returns:
            URL-safe token string
        """
        return secrets.token_urlsafe(length)

    def generate_api_key(self, prefix: str = "sk") -> str:
        """
        Generate an API key.

        Args:
            prefix: Key prefix

        Returns:
            API key string
        """
        random_part = secrets.token_urlsafe(32)
        return f"{prefix}_{random_part}"


# Lazy-loaded default encryption instance
_default_encryption: Optional["DataEncryption"] = None


def _get_default_encryption() -> "DataEncryption":
    """Get or create the default encryption instance (lazy initialization)."""
    global _default_encryption
    if _default_encryption is None:
        _default_encryption = DataEncryption()
    return _default_encryption


def encrypt_value(value: str, context: Optional[str] = None) -> str:
    """Encrypt value using default encryption."""
    return _get_default_encryption().encrypt_field(value, context)


def decrypt_value(encrypted_value: str, context: Optional[str] = None) -> str:
    """Decrypt value using default encryption."""
    return _get_default_encryption().decrypt_field(encrypted_value, context)


__all__ = [
    "AsymmetricEncryption",
    "DataEncryption",
    "EncryptionAlgorithm",
    "EncryptionConfig",
    "KeyManager",
    "SymmetricEncryption",
    "decrypt_value",
    "encrypt_value",
]
