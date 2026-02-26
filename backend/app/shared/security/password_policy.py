"""
Password Policy Module

Enforces strong password requirements for user authentication.
"""
import re
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Tuple


class PasswordStrength(Enum):
    """Password strength levels."""

    VERY_WEAK = 1
    WEAK = 2
    MEDIUM = 3
    STRONG = 4
    VERY_STRONG = 5


@dataclass
class PasswordPolicy:
    """
    Password policy configuration.

    Defines requirements for secure passwords.
    """

    min_length: int = 12
    max_length: int = 128
    require_uppercase: bool = True
    require_lowercase: bool = True
    require_numbers: bool = True
    require_special_chars: bool = True
    min_special_chars: int = 1
    min_unique_chars: int = 6
    prevent_common_passwords: bool = True
    prevent_user_info: bool = True
    max_repeating_chars: int = 3
    prevent_keyboard_patterns: bool = True
    password_history_size: int = 5


# Common weak passwords to block
COMMON_PASSWORDS = {
    "password",
    "password1",
    "password123",
    "123456",
    "12345678",
    "123456789",
    "qwerty",
    "abc123",
    "monkey",
    "letmein",
    "dragon",
    "master",
    "admin",
    "login",
    "welcome",
    "football",
    "iloveyou",
    "starwars",
    "batman",
    "superman",
    "trustno1",
    "princess",
    "passw0rd",
    "shadow",
    "michael",
    "jennifer",
    "thomas",
    "charlie",
    "hunter",
    "ranger",
}

# Keyboard patterns to detect
KEYBOARD_PATTERNS = [
    r"qwerty",
    r"asdfgh",
    r"zxcvbn",
    r"qwertyuiop",
    r"asdfghjkl",
    r"zxcvbnm",
    r"1234567890",
    r"0987654321",
    r"qazwsx",
    r"edcrfv",
    r"tgbyhn",
    r"ujmik",
]


class PasswordValidator:
    """
    Password validator with configurable policy.

    Validates passwords against security requirements and returns
    detailed feedback for failed validations.
    """

    def __init__(self, policy: Optional[PasswordPolicy] = None):
        """
        Initialize password validator.

        Args:
            policy: Password policy configuration
        """
        self.policy = policy or PasswordPolicy()

    def validate(
        self,
        password: str,
        user_info: Optional[dict] = None,
        password_history: Optional[List[str]] = None,
    ) -> Tuple[bool, List[str], PasswordStrength]:
        """
        Validate password against policy.

        Args:
            password: Password to validate
            user_info: User information (username, email, etc.)
            password_history: List of previous passwords

        Returns:
            Tuple of (is_valid, error_messages, strength)
        """
        errors = []

        # Length checks
        if len(password) < self.policy.min_length:
            errors.append(f"Password must be at least {self.policy.min_length} characters long")
        if len(password) > self.policy.max_length:
            errors.append(f"Password must not exceed {self.policy.max_length} characters")

        # Character type checks
        if self.policy.require_uppercase and not re.search(r"[A-Z]", password):
            errors.append("Password must contain at least one uppercase letter")

        if self.policy.require_lowercase and not re.search(r"[a-z]", password):
            errors.append("Password must contain at least one lowercase letter")

        if self.policy.require_numbers and not re.search(r"\d", password):
            errors.append("Password must contain at least one number")

        if self.policy.require_special_chars:
            special_count = len(re.findall(r'[!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>/?~`]', password))
            if special_count < self.policy.min_special_chars:
                errors.append(
                    f"Password must contain at least {self.policy.min_special_chars} special character(s)"
                )

        # Unique characters check
        if len(set(password)) < self.policy.min_unique_chars:
            errors.append(
                f"Password must contain at least {self.policy.min_unique_chars} unique characters"
            )

        # Repeating characters check
        if self._has_repeating_chars(password, self.policy.max_repeating_chars):
            errors.append(
                f"Password must not have more than {self.policy.max_repeating_chars} "
                "repeating characters"
            )

        # Common password check
        if self.policy.prevent_common_passwords and password.lower() in COMMON_PASSWORDS:
            errors.append("Password is too common. Please choose a more unique password")

        # User info check
        if self.policy.prevent_user_info and user_info:
            user_values = self._extract_user_values(user_info)
            for value in user_values:
                if value and value.lower() in password.lower():
                    errors.append("Password must not contain personal information")
                    break

        # Keyboard pattern check
        if self.policy.prevent_keyboard_patterns:
            for pattern in KEYBOARD_PATTERNS:
                if re.search(pattern, password.lower()):
                    errors.append("Password must not contain keyboard patterns")
                    break

        # Password history check
        if password_history and self.policy.password_history_size > 0:
            if password in password_history[-self.policy.password_history_size:]:
                errors.append(
                    f"Password must not be one of your last {self.policy.password_history_size} passwords"
                )

        # Calculate strength
        strength = self._calculate_strength(password)

        return len(errors) == 0, errors, strength

    def _has_repeating_chars(self, password: str, max_repeat: int) -> bool:
        """Check for repeating characters."""
        count = 1
        for i in range(1, len(password)):
            if password[i] == password[i - 1]:
                count += 1
                if count > max_repeat:
                    return True
            else:
                count = 1
        return False

    def _extract_user_values(self, user_info: dict) -> List[str]:
        """Extract user values to check against password."""
        values = []
        fields = ["username", "email", "first_name", "last_name", "phone", "company"]

        for field in fields:
            value = user_info.get(field)
            if value:
                # For email, extract the local part
                if field == "email" and "@" in value:
                    value = value.split("@")[0]
                if len(value) >= 3:  # Only check meaningful values
                    values.append(value)

        return values

    def _calculate_strength(self, password: str) -> PasswordStrength:
        """Calculate password strength score."""
        score = 0

        # Length scoring
        if len(password) >= 8:
            score += 1
        if len(password) >= 12:
            score += 1
        if len(password) >= 16:
            score += 1

        # Character variety scoring
        if re.search(r"[a-z]", password):
            score += 1
        if re.search(r"[A-Z]", password):
            score += 1
        if re.search(r"\d", password):
            score += 1
        if re.search(r'[!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>/?~`]', password):
            score += 2
        if len(re.findall(r'[!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>/?~`]', password)) >= 3:
            score += 1

        # Unique character bonus
        unique_ratio = len(set(password)) / len(password)
        if unique_ratio > 0.7:
            score += 1

        # Map score to strength
        if score <= 3:
            return PasswordStrength.VERY_WEAK
        elif score <= 5:
            return PasswordStrength.WEAK
        elif score <= 7:
            return PasswordStrength.MEDIUM
        elif score <= 9:
            return PasswordStrength.STRONG
        else:
            return PasswordStrength.VERY_STRONG

    def get_strength_description(self, strength: PasswordStrength) -> str:
        """Get human-readable strength description."""
        descriptions = {
            PasswordStrength.VERY_WEAK: "Very Weak - Easily guessed",
            PasswordStrength.WEAK: "Weak - Can be improved",
            PasswordStrength.MEDIUM: "Medium - Acceptable",
            PasswordStrength.STRONG: "Strong - Good password",
            PasswordStrength.VERY_STRONG: "Very Strong - Excellent password",
        }
        return descriptions[strength]

    def generate_password_suggestions(self) -> List[str]:
        """Generate suggestions for creating strong passwords."""
        return [
            "Use a passphrase: Combine 3-4 random words (e.g., 'correct-horse-battery-staple')",
            "Mix character types: uppercase, lowercase, numbers, and special characters",
            "Make it memorable but hard to guess",
            "Use a password manager to generate and store passwords",
            "Avoid personal information like birthdays or names",
            "Use at least 12 characters for better security",
        ]


# Default validator instance
default_validator = PasswordValidator()


def validate_password(
    password: str,
    user_info: Optional[dict] = None,
    password_history: Optional[List[str]] = None,
) -> Tuple[bool, List[str], PasswordStrength]:
    """
    Validate password using default policy.

    Args:
        password: Password to validate
        user_info: User information
        password_history: Previous passwords

    Returns:
        Tuple of (is_valid, errors, strength)
    """
    return default_validator.validate(password, user_info, password_history)


__all__ = [
    "PasswordPolicy",
    "PasswordStrength",
    "PasswordValidator",
    "validate_password",
    "COMMON_PASSWORDS",
]
