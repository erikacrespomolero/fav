'''
Universidad de La Laguna
Escuela Superior de Ingeniería y Tecnología
Grado en Ingeniería Informática
Sistemas Inteligentes
Curso: 4o
Autores: Candela, Andrés y Érika
'''

import hashlib
import hmac
import os
import re

from fav.storage.user_repository import UserRepository


class AuthError(ValueError):
    """Error whose message can be shown directly to the user."""


class PasswordHasher:
    """Hashes passwords with PBKDF2-HMAC-SHA256 and a random salt."""

    ITERATIONS = 200_000

    def hash_password(self, password: str) -> tuple:
        """Hashes a password with a new random salt.

        Args:
            password: Plain text password.

        Returns:
            A (salt, hash) tuple of hex strings.
        """
        salt = os.urandom(16)
        return salt.hex(), self._derive(password, salt)

    def verify(self, password: str, salt_hex: str, hash_hex: str) -> bool:
        """Checks a password against a stored hash.

        Args:
            password: Plain text password to check.
            salt_hex: Stored salt, as hex text.
            hash_hex: Stored hash, as hex text.

        Returns:
            True if the password is correct.
        """
        return hmac.compare_digest(self._derive(password, bytes.fromhex(salt_hex)), hash_hex)

    def _derive(self, password: str, salt: bytes) -> str:
        """Derives the hash of a password.

        Args:
            password: Plain text password.
            salt: Salt bytes.

        Returns:
            The hash as hex text.
        """
        return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, self.ITERATIONS).hex()


class AuthService:
    """Registers users and checks their credentials."""

    USERNAME_PATTERN = re.compile(r"^[a-z0-9_]{3,30}$")
    MIN_PASSWORD_LENGTH = 8

    def __init__(self, repository: UserRepository, hasher: PasswordHasher):
        """Initializes the service.

        Args:
            repository: Storage of accounts.
            hasher: Password hashing helper.
        """
        self._repository = repository
        self._hasher = hasher

    def register(self, username: str, password: str, confirmation: str) -> str:
        """Creates a new account.

        Args:
            username: Desired user name (letters, numbers and underscores).
            password: Desired password.
            confirmation: Password typed a second time.

        Returns:
            The normalized user name of the new account.

        Raises:
            AuthError: If the data is invalid or the user name is taken.
        """
        name = username.strip().lower()
        if not self.USERNAME_PATTERN.match(name):
            raise AuthError("User name: 3-30 characters, only letters, numbers and _.")
        if len(password) < self.MIN_PASSWORD_LENGTH:
            raise AuthError(f"Password: at least {self.MIN_PASSWORD_LENGTH} characters.")
        if password != confirmation:
            raise AuthError("The passwords do not match.")
        if self._repository.get(name) is not None:
            raise AuthError("That user name is already taken.")
        salt, password_hash = self._hasher.hash_password(password)
        self._repository.add(name, salt, password_hash)
        return name

    def login(self, username: str, password: str) -> str:
        """Checks the credentials of a user.

        Args:
            username: User name.
            password: Plain text password.

        Returns:
            The normalized user name.

        Raises:
            AuthError: If the user does not exist or the password is wrong.
        """
        name = username.strip().lower()
        account = self._repository.get(name)
        if account is None or not self._hasher.verify(
                password, account["password_salt"], account["password_hash"]):
            raise AuthError("Wrong user name or password.")
        return name
