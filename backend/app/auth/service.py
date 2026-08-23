"""Authentication service supporting SQL database persistence with in-memory fallback."""
import hashlib
import logging
import uuid
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from ..core.settings import settings
from ..models.database import DBPasswordResetToken, DBUser, SessionLocal, init_db
from ..services.email_service import get_email_service
from .models import Token, TokenData, User, UserRole
from .security import (
    create_access_token,
    create_password_reset_token,
    hash_password,
    verify_password,
    verify_password_reset_token,
    verify_token,
)

logger = logging.getLogger(__name__)


def _hash_token(raw_token: str) -> str:
    """Hash a token for database lookup/storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


class AuthService:
    """Authentication and user management service backed by SQL database."""

    def __init__(self):
        self._users_in_mem: Dict[str, User] = {}
        self._email_index_in_mem: Dict[str, str] = {}
        self._reset_tokens_in_mem: Dict[str, Dict[str, Any]] = {}
        self.use_db = False

        try:
            init_db()
            db = SessionLocal()
            try:
                db.query(DBUser).limit(1).all()
                self.use_db = True
                logger.info("Database user store initialized successfully.")
            finally:
                db.close()
        except Exception as e:
            logger.warning("Database initialization failed for auth, falling back to in-memory store: %s", e)

        # Create default admin if configured
        self._create_default_admin()

    def _db_to_user(self, db_user: DBUser) -> User:
        """Convert SQLAlchemy DBUser record to Pydantic User model."""
        role_val = db_user.role
        try:
            user_role = UserRole(role_val)
        except ValueError:
            user_role = UserRole.USER

        return User(
            id=db_user.id,
            email=db_user.email,
            hashed_password=db_user.hashed_password,
            role=user_role,
            full_name=db_user.full_name,
            is_active=db_user.is_active,
            created_at=db_user.created_at,
            last_login=db_user.last_login,
        )

    def _create_default_admin(self):
        """Create default admin user from environment settings."""
        admin_email = getattr(settings, "admin_email", None)
        admin_password = getattr(settings, "admin_password", None)

        if admin_email and admin_password:
            existing = self.get_user_by_email(admin_email)
            if not existing:
                self.create_user(
                    email=admin_email,
                    password=admin_password,
                    full_name="System Administrator",
                    role=UserRole.ADMIN,
                )

    def create_user(
        self,
        email: str,
        password: str,
        full_name: Optional[str] = None,
        role: UserRole = UserRole.USER,
    ) -> User:
        """Create a new user."""
        email_clean = email.lower().strip()
        existing = self.get_user_by_email(email_clean)
        if existing:
            raise ValueError("Email already registered")

        user_id = str(uuid.uuid4())
        hashed_pw = hash_password(password)
        now = datetime.utcnow()

        if self.use_db:
            db = SessionLocal()
            try:
                db_user = DBUser(
                    id=user_id,
                    email=email_clean,
                    hashed_password=hashed_pw,
                    full_name=full_name,
                    role=role.value if hasattr(role, "value") else str(role),
                    is_active=True,
                    created_at=now,
                )
                db.add(db_user)
                db.commit()
                db.refresh(db_user)
                return self._db_to_user(db_user)
            except Exception as e:
                db.rollback()
                logger.error("Failed to persist user to database: %s", e)
            finally:
                db.close()

        # In-memory fallback
        user = User(
            id=user_id,
            email=email_clean,
            hashed_password=hashed_pw,
            role=role,
            full_name=full_name,
            is_active=True,
            created_at=now,
        )
        self._users_in_mem[user_id] = user
        self._email_index_in_mem[email_clean] = user_id
        return user

    def get_user(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        if self.use_db:
            db = SessionLocal()
            try:
                db_user = db.query(DBUser).filter(DBUser.id == user_id).first()
                if db_user:
                    return self._db_to_user(db_user)
            except Exception as e:
                logger.error("Failed to query user by ID: %s", e)
            finally:
                db.close()

        return self._users_in_mem.get(user_id)

    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        email_clean = email.lower().strip()
        if self.use_db:
            db = SessionLocal()
            try:
                db_user = db.query(DBUser).filter(DBUser.email == email_clean).first()
                if db_user:
                    return self._db_to_user(db_user)
            except Exception as e:
                logger.error("Failed to query user by email: %s", e)
            finally:
                db.close()

        user_id = self._email_index_in_mem.get(email_clean)
        if user_id:
            return self._users_in_mem.get(user_id)
        return None

    def update_user_profile(
        self,
        user_id: str,
        full_name: Optional[str] = None,
        email: Optional[str] = None,
    ) -> User:
        """Update a user's profile details."""
        user = self.get_user(user_id)
        if not user:
            raise ValueError("User not found")

        old_email = user.email
        email_changed = False
        new_email = None

        if email:
            clean_email = email.lower().strip()
            if clean_email != old_email:
                existing = self.get_user_by_email(clean_email)
                if existing and existing.id != user_id:
                    raise ValueError("Email already in use by another account")
                email_changed = True
                new_email = clean_email

        if self.use_db:
            db = SessionLocal()
            try:
                db_user = db.query(DBUser).filter(DBUser.id == user_id).first()
                if not db_user:
                    raise ValueError("User not found in database")
                if full_name is not None:
                    db_user.full_name = full_name
                if email_changed and new_email:
                    db_user.email = new_email
                db.commit()
                db.refresh(db_user)
                updated = self._db_to_user(db_user)
            except Exception as e:
                db.rollback()
                logger.error("Failed to update user profile in database: %s", e)
                raise
            finally:
                db.close()
        else:
            if full_name is not None:
                user.full_name = full_name
            if email_changed and new_email:
                del self._email_index_in_mem[old_email]
                user.email = new_email
                self._email_index_in_mem[new_email] = user_id
            self._users_in_mem[user_id] = user
            updated = user

        if email_changed:
            get_email_service().send_security_alert_email(
                old_email,
                f"Your account email address was changed to {new_email}",
            )
        return updated

    def authenticate(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password."""
        user = self.get_user_by_email(email)
        if not user:
            return None
        if not user.is_active:
            return None
        if not verify_password(password, user.hashed_password):
            return None

        # Update last login
        now = datetime.utcnow()
        if self.use_db:
            db = SessionLocal()
            try:
                db_user = db.query(DBUser).filter(DBUser.id == user.id).first()
                if db_user:
                    db_user.last_login = now
                    db.commit()
            except Exception as e:
                logger.error("Failed to update last login: %s", e)
            finally:
                db.close()

        user.last_login = now
        return user

    def create_token(self, user: User) -> Token:
        """Create access token for user."""
        access_token_expires = timedelta(minutes=60 * 24)  # 24 hours
        access_token = create_access_token(
            data={
                "sub": user.id,
                "email": user.email,
                "role": user.role.value if hasattr(user.role, "value") else str(user.role),
            },
            expires_delta=access_token_expires,
        )
        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=int(access_token_expires.total_seconds()),
        )

    def verify_token(self, token: str) -> Optional[TokenData]:
        """Verify token and return token data."""
        payload = verify_token(token)
        if not payload:
            return None

        user_id = payload.get("sub")
        if not user_id:
            return None

        user = self.get_user(user_id)
        if not user or not user.is_active:
            return None

        return TokenData(
            sub=user.id,
            email=user.email,
            role=user.role,
            exp=datetime.fromtimestamp(payload.get("exp", 0)),
        )

    def create_password_reset_token_for_user(self, email: str) -> Optional[str]:
        """Generate a signed reset token and store record for single use."""
        user = self.get_user_by_email(email)
        if not user or not user.is_active:
            return None

        raw_token = create_password_reset_token(user.email, expires_minutes=30)
        token_hash = _hash_token(raw_token)
        now = datetime.utcnow()
        expires_at = now + timedelta(minutes=30)

        if self.use_db:
            db = SessionLocal()
            try:
                # Invalidate any prior active tokens for this email
                db.query(DBPasswordResetToken).filter(
                    DBPasswordResetToken.email == user.email,
                    DBPasswordResetToken.used == False,
                ).update({"used": True})

                reset_record = DBPasswordResetToken(
                    id=str(uuid.uuid4()),
                    token_hash=token_hash,
                    email=user.email,
                    expires_at=expires_at,
                    used=False,
                    created_at=now,
                )
                db.add(reset_record)
                db.commit()
            except Exception as e:
                db.rollback()
                logger.error("Failed to store password reset token in database: %s", e)
            finally:
                db.close()
        else:
            self._reset_tokens_in_mem[token_hash] = {
                "email": user.email,
                "expires_at": expires_at,
                "used": False,
            }

        # Dispatch email
        get_email_service().send_password_reset_email(user.email, raw_token)
        return raw_token

    def reset_password_with_token(self, token: str, new_password: str) -> bool:
        """Validate single-use reset token and update user password."""
        email = verify_password_reset_token(token)
        if not email:
            logger.warning("Password reset failed: Invalid or expired token payload.")
            return False

        token_hash = _hash_token(token)
        now = datetime.utcnow()

        if self.use_db:
            db = SessionLocal()
            try:
                token_record = (
                    db.query(DBPasswordResetToken)
                    .filter(
                        DBPasswordResetToken.token_hash == token_hash,
                        DBPasswordResetToken.used == False,
                        DBPasswordResetToken.expires_at > now,
                    )
                    .first()
                )
                if not token_record:
                    logger.warning("Password reset token already used or expired in database.")
                    return False

                db_user = db.query(DBUser).filter(DBUser.email == email).first()
                if not db_user:
                    return False

                db_user.hashed_password = hash_password(new_password)
                token_record.used = True
                db.commit()
            except Exception as e:
                db.rollback()
                logger.error("Failed to execute password reset in database: %s", e)
                return False
            finally:
                db.close()
        else:
            record = self._reset_tokens_in_mem.get(token_hash)
            if not record or record["used"] or record["expires_at"] <= now:
                logger.warning("In-memory password reset token not found, used, or expired.")
                return False

            user = self.get_user_by_email(email)
            if not user:
                return False

            user.hashed_password = hash_password(new_password)
            record["used"] = True

        # Send security notification
        get_email_service().send_security_alert_email(
            email,
            "Your password was successfully reset",
        )
        return True

    def change_password(self, user_id: str, current_password: str, new_password: str) -> bool:
        """Change user password after verifying current password."""
        user = self.get_user(user_id)
        if not user:
            return False
        if not verify_password(current_password, user.hashed_password):
            return False

        new_hash = hash_password(new_password)
        if self.use_db:
            db = SessionLocal()
            try:
                db_user = db.query(DBUser).filter(DBUser.id == user_id).first()
                if db_user:
                    db_user.hashed_password = new_hash
                    db.commit()
            except Exception as e:
                logger.error("Failed to update password in database: %s", e)
                return False
            finally:
                db.close()

        user.hashed_password = new_hash
        get_email_service().send_security_alert_email(
            user.email,
            "Your account password was updated",
        )
        return True

    def deactivate_user(self, user_id: str) -> bool:
        """Deactivate a user."""
        if self.use_db:
            db = SessionLocal()
            try:
                db_user = db.query(DBUser).filter(DBUser.id == user_id).first()
                if db_user:
                    db_user.is_active = False
                    db.commit()
                    return True
            except Exception as e:
                logger.error("Failed to deactivate user in database: %s", e)
            finally:
                db.close()

        user = self.get_user(user_id)
        if not user:
            return False
        user.is_active = False
        return True

    def list_users(self, admin_only: bool = False) -> List[User]:
        """List all users (admin only)."""
        if self.use_db:
            db = SessionLocal()
            try:
                query = db.query(DBUser)
                if admin_only:
                    query = query.filter(DBUser.role == "admin")
                return [self._db_to_user(u) for u in query.all()]
            except Exception as e:
                logger.error("Failed to list users from database: %s", e)
            finally:
                db.close()

        users = list(self._users_in_mem.values())
        if admin_only:
            users = [u for u in users if u.role == UserRole.ADMIN]
        return users


# Singleton instance
_auth_service: Optional[AuthService] = None


def get_auth_service() -> AuthService:
    """Get or create auth service singleton."""
    global _auth_service
    if _auth_service is None:
        _auth_service = AuthService()
    return _auth_service