import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Any
from ..models.database import DBSession, DBMessage, SessionLocal, init_db

logger = logging.getLogger(__name__)

@dataclass
class ChatMessageRecord:
    role: str
    content: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


class SessionRepository:
    """Session store supporting SQL database persistence with a fallback to in-memory storage."""

    def __init__(self) -> None:
        self._sessions_in_mem: Dict[str, List[ChatMessageRecord]] = {}
        self.use_db = False
        
        try:
            # Try to initialize the database
            init_db()
            db = SessionLocal()
            try:
                db.query(DBSession).limit(1).all()
                self.use_db = True
                logger.info("Database session repository initialized successfully.")
            finally:
                db.close()
        except Exception as e:
            logger.warning(
                "Database initialization failed, falling back to in-memory session store: %s",
                e,
                exc_info=True
            )

    @property
    def _sessions(self) -> Dict[str, List[ChatMessageRecord]]:
        """Expose all sessions. Dynamically queries DB if enabled."""
        if not self.use_db:
            return self._sessions_in_mem
            
        db = SessionLocal()
        try:
            sessions = db.query(DBSession).all()
            result = {}
            for sess in sessions:
                messages = db.query(DBMessage).filter(DBMessage.session_id == sess.session_id).order_by(DBMessage.id).all()
                result[sess.session_id] = [
                    ChatMessageRecord(
                        role=m.role,
                        content=m.content,
                        created_at=m.created_at,
                        metadata=m.metadata_json or {}
                    )
                    for m in messages
                ]
            return result
        except Exception as e:
            logger.error("Failed to fetch sessions from database for analytics: %s", e)
            return self._sessions_in_mem
        finally:
            db.close()

    def append_message(self, session_id: str, role: str, content: str, metadata: Dict[str, Any] = None, user_id: str = None) -> None:
        if self.use_db:
            db = SessionLocal()
            try:
                # Ensure the session exists and record user_id if provided
                sess = db.query(DBSession).filter(DBSession.session_id == session_id).first()
                if not sess:
                    sess = DBSession(session_id=session_id, user_id=user_id)
                    db.add(sess)
                    db.commit()
                elif user_id and not sess.user_id:
                    sess.user_id = user_id
                    db.commit()
                
                # Add the message
                msg = DBMessage(
                    session_id=session_id,
                    role=role,
                    content=content,
                    metadata_json=metadata or {}
                )
                db.add(msg)
                db.commit()
                return
            except Exception as e:
                logger.error("Failed to append message to database: %s. Falling back to in-memory append.", e)
            finally:
                db.close()
                
        # In-memory append
        self._sessions_in_mem.setdefault(session_id, []).append(
            ChatMessageRecord(role=role, content=content, metadata=metadata or {})
        )

    def get_messages(self, session_id: str) -> List[ChatMessageRecord]:
        if self.use_db:
            db = SessionLocal()
            try:
                sess = db.query(DBSession).filter(DBSession.session_id == session_id).first()
                if sess:
                    records = []
                    messages = db.query(DBMessage).filter(DBMessage.session_id == session_id).order_by(DBMessage.id).all()
                    for m in messages:
                        records.append(
                            ChatMessageRecord(
                                role=m.role,
                                content=m.content,
                                created_at=m.created_at,
                                metadata=m.metadata_json or {}
                            )
                        )
                    return records
                return []
            except Exception as e:
                logger.error("Failed to get messages from database: %s. Falling back to in-memory fetch.", e)
            finally:
                db.close()
                
        return self._sessions_in_mem.get(session_id, [])

    def delete_session(self, session_id: str) -> bool:
        """Delete a session and all its messages."""
        deleted = False
        if session_id in self._sessions_in_mem:
            del self._sessions_in_mem[session_id]
            deleted = True

        if self.use_db:
            db = SessionLocal()
            try:
                db.query(DBMessage).filter(DBMessage.session_id == session_id).delete()
                sess = db.query(DBSession).filter(DBSession.session_id == session_id).first()
                if sess:
                    db.delete(sess)
                    deleted = True
                db.commit()
            except Exception as e:
                logger.error("Failed to delete session from database: %s", e)
            finally:
                db.close()
        return deleted

    def list_user_sessions(self, user_id: str, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """List sessions belonging specifically to a user."""
        if self.use_db:
            db = SessionLocal()
            try:
                db_sessions = (
                    db.query(DBSession)
                    .filter(DBSession.user_id == user_id)
                    .order_by(DBSession.created_at.desc())
                    .offset(offset)
                    .limit(limit)
                    .all()
                )
                results = []
                for s in db_sessions:
                    first_msg = (
                        db.query(DBMessage)
                        .filter(DBMessage.session_id == s.session_id, DBMessage.role == "user")
                        .first()
                    )
                    msg_count = db.query(DBMessage).filter(DBMessage.session_id == s.session_id).count()
                    title = first_msg.content if first_msg else "New Chat"
                    results.append({
                        "id": s.session_id,
                        "title": title[:80] + ("..." if len(title) > 80 else ""),
                        "message_count": msg_count,
                        "created_at": s.created_at.isoformat() if s.created_at else None,
                        "updated_at": s.created_at.isoformat() if s.created_at else None,
                    })
                return results
            except Exception as e:
                logger.error("Failed to query user sessions: %s", e)
            finally:
                db.close()

        # In-memory fallback
        results = []
        for s_id, msgs in list(self._sessions_in_mem.items())[offset:offset + limit]:
            user_msgs = [m for m in msgs if m.role == "user"]
            first_text = user_msgs[0].content if user_msgs else "New Chat"
            results.append({
                "id": s_id,
                "title": first_text[:80] + ("..." if len(first_text) > 80 else ""),
                "message_count": len(msgs),
                "created_at": msgs[0].created_at.isoformat() if msgs else None,
                "updated_at": msgs[-1].created_at.isoformat() if msgs else None,
            })
        return results

    def list_sessions(self, limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
        """Legacy helper returning session list without total count."""
        sessions, _ = self.list_all_sessions(limit=limit, offset=offset)
        return sessions

    def list_all_sessions(self, limit: int = 50, offset: int = 0) -> tuple[List[Dict[str, Any]], int]:
        """List all sessions paginated with total count."""
        if self.use_db:
            db = SessionLocal()
            try:
                total = db.query(DBSession).count()
                db_sessions = db.query(DBSession).order_by(DBSession.created_at.desc()).offset(offset).limit(limit).all()
                results = []
                for s in db_sessions:
                    first_msg = db.query(DBMessage).filter(DBMessage.session_id == s.session_id, DBMessage.role == "user").first()
                    msg_count = db.query(DBMessage).filter(DBMessage.session_id == s.session_id).count()
                    title = first_msg.content if first_msg else "New Chat"
                    results.append({
                        "id": s.session_id,
                        "title": title[:80] + ("..." if len(title) > 80 else ""),
                        "message_count": msg_count,
                        "created_at": s.created_at.isoformat() if s.created_at else None,
                        "updated_at": s.created_at.isoformat() if s.created_at else None,
                    })
                return results, total
            except Exception as e:
                logger.error("Database query failed in list_all_sessions: %s", e)
            finally:
                db.close()

        # In-memory
        all_items = list(self._sessions_in_mem.items())
        total = len(all_items)
        results = []
        for s_id, msgs in all_items[offset:offset+limit]:
            user_msgs = [m for m in msgs if m.role == "user"]
            first_text = user_msgs[0].content if user_msgs else "New Chat"
            results.append({
                "id": s_id,
                "title": first_text[:80] + ("..." if len(first_text) > 80 else ""),
                "message_count": len(msgs),
                "created_at": msgs[0].created_at.isoformat() if msgs else None,
                "updated_at": msgs[-1].created_at.isoformat() if msgs else None,
            })
        return results, total

    def get_recent_messages(self, days: int = 7) -> List[Dict[str, Any]]:
        """Retrieve recent session summaries within the specified days."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        sessions_dict = self._sessions
        recent = []
        for s_id, msgs in sessions_dict.items():
            if msgs and msgs[0].created_at >= cutoff:
                recent.append({
                    "id": s_id,
                    "message_count": len(msgs),
                    "user_messages": [m for m in msgs if m.role == "user"],
                    "assistant_messages": [m for m in msgs if m.role == "assistant"],
                    "created_at": msgs[0].created_at,
                    "updated_at": msgs[-1].created_at,
                })
        return recent


