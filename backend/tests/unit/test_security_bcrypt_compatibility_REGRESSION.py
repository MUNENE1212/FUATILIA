"""
Regression Test: bcrypt-passlib Compatibility (BUG-001)

Bug: AttributeError: module 'bcrypt' has no attribute '__about__'
Root Cause: bcrypt 4.2.0+ removed __about__ module that passlib 1.7.4 depends on
Fix: Downgraded bcrypt from 4.2.0 to 4.0.1
Date: 2026-02-21

This test ensures that password hashing and verification work correctly
with the compatible bcrypt version and that no AttributeError is raised.
"""

import pytest
import warnings


class TestBcryptPasslibCompatibility_REGRESSION:
    """Regression tests for BUG-001: bcrypt-passlib compatibility"""

    def test_password_hashing_no_bcrypt_attribute_error_REGRESSION(self):
        """
        Test that password hashing works without AttributeError.

        Previously failed with:
        AttributeError: module 'bcrypt' has no attribute '__about__'

        This occurred with bcrypt 4.2.0+ and passlib 1.7.4.
        """
        from app.shared.security import hash_password

        # This should NOT raise AttributeError
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            hashed = hash_password("TestPassword123!")

            # Check no AttributeError in any warnings
            for warning in w:
                assert "AttributeError" not in str(warning.message)
                assert "__about__" not in str(warning.message)

        # Verify hash was created
        assert hashed is not None
        assert isinstance(hashed, str)
        assert hashed.startswith("$2b$")  # bcrypt hash prefix

    def test_password_verification_no_bcrypt_errors_REGRESSION(self):
        """
        Test that password verification works without errors.

        Previously failed due to bcrypt version incompatibility.
        """
        from app.shared.security import hash_password, verify_password

        plain_password = "TestPassword123!"
        hashed = hash_password(plain_password)

        # This should NOT raise any errors
        result = verify_password(plain_password, hashed)

        assert result is True
        assert verify_password("WrongPassword", hashed) is False

    def test_bcrypt_version_compatibility_REGRESSION(self):
        """
        Verify that the installed bcrypt version is compatible with passlib.

        bcrypt must be < 4.1.0 for passlib 1.7.4 to work correctly.
        """
        import bcrypt

        version = bcrypt.__version__
        version_parts = version.split(".")

        # Extract major and minor version
        major = int(version_parts[0])
        minor = int(version_parts[1])

        # Must be bcrypt 4.0.x for compatibility
        assert major == 4, f"Expected bcrypt 4.x, got {major}.x"
        assert minor == 0, f"Expected bcrypt 4.0.x, got 4.{minor}.x - incompatible with passlib 1.7.4"

    def test_passlib_context_creation_no_errors_REGRESSION(self):
        """
        Test that CryptContext can be created without errors.

        Previously raised AttributeError when trying to access bcrypt.__about__
        """
        from passlib.context import CryptContext

        # This should NOT raise AttributeError
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

            # Check no AttributeError in any warnings
            for warning in w:
                assert "AttributeError" not in str(warning.message)
                assert "__about__" not in str(warning.message)

        # Verify context works
        hashed = pwd_context.hash("test123")
        assert pwd_context.verify("test123", hashed) is True

    def test_long_password_handling_REGRESSION(self):
        """
        Test that passwords up to 72 bytes are handled correctly.

        bcrypt has a 72-byte limit. This test ensures our implementation
        handles this correctly after the fix.
        """
        from app.shared.security import hash_password, verify_password

        # Create a password close to the 72-byte limit
        password_70_bytes = "A" * 70
        hashed = hash_password(password_70_bytes)

        assert verify_password(password_70_bytes, hashed) is True
        assert verify_password("A" * 69, hashed) is False

    def test_various_password_complexity_REGRESSION(self):
        """
        Test password hashing with various complexity levels.

        Ensures the fix works for all password types.
        """
        from app.shared.security import hash_password, verify_password

        test_cases = [
            "simple",
            "WithCapital123",
            "with!@#$%^&*()special",
            "With Space In It",
            "Unicode\xc3\xa9\xc3\xa0\xc3\xbc",
            "Mixed123!@#ABC",
        ]

        for password in test_cases:
            hashed = hash_password(password)
            assert verify_password(password, hashed) is True, f"Failed for password: {password}"
            assert verify_password("wrong", hashed) is False, f"False positive for password: {password}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
