"""
Database operations and models for Claude IT Help Desk Agent
"""
import asyncio
import aiosqlite
from datetime import datetime
from typing import Optional, Dict
from config import DB_PATH
from logger import get_logger

logger = get_logger(__name__)

class UltraFastTicketDB:
    """Ultra-fast ticket database with optimized operations"""
    
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self.current_ticket_id: Optional[str] = None
        self._conn: Optional[aiosqlite.Connection] = None
        self._finalize_locks: Dict[str, asyncio.Lock] = {}
        self.ticket_finalized: bool = False
        
        # Session state tracking
        self.session_state = {
            "has_name": False,
            "has_email": False,
            "has_phone": False,
            "has_address": False,
            "has_issue": False,
            "ready_for_quote": False
        }

    async def init_database(self):
        """Initialize database connection and create tables"""
        if self._conn:
            return
            
        self._conn = await aiosqlite.connect(self.db_path)
        await self._conn.execute("PRAGMA journal_mode=WAL;")
        await self._conn.execute("PRAGMA synchronous=NORMAL;")  # Faster writes
        
        await self._conn.execute('''
            CREATE TABLE IF NOT EXISTS tickets (
                id TEXT PRIMARY KEY, 
                name TEXT, 
                email TEXT, 
                phone TEXT, 
                address TEXT,
                issue TEXT, 
                price REAL, 
                status TEXT DEFAULT 'draft', 
                created_at TEXT, 
                updated_at TEXT
            )
        ''')
        await self._conn.commit()

    def _get_finalize_lock(self, ticket_id: str) -> asyncio.Lock:
        """Get or create a lock for ticket finalization"""
        if ticket_id not in self._finalize_locks:
            self._finalize_locks[ticket_id] = asyncio.Lock()
        return self._finalize_locks[ticket_id]

    async def create_ticket_with_name_email(self, ticket_id: str, name: str, email: str):
        """Create a new ticket with name and email"""
        await self._conn.execute(
            "INSERT INTO tickets (id, name, email, status, created_at) VALUES (?, ?, ?, ?, ?)",
            (ticket_id, name, email, 'draft', datetime.now().isoformat())
        )
        await self._conn.commit()
        self.current_ticket_id = ticket_id
        self.ticket_finalized = False
        
        # Update session state
        self.session_state.update({
            "has_name": True,
            "has_email": True,
            "has_phone": False,
            "has_address": False,
            "has_issue": False,
            "ready_for_quote": False
        })

    async def add_phone_to_ticket(self, ticket_id: str, phone: str):
        """Add phone number to existing ticket"""
        await self._conn.execute(
            "UPDATE tickets SET phone = ?, updated_at = ? WHERE id = ?",
            (phone, datetime.now().isoformat(), ticket_id)
        )
        await self._conn.commit()
        self.session_state["has_phone"] = True

    async def add_address_to_ticket(self, ticket_id: str, address: str):
        """Add address to existing ticket"""
        await self._conn.execute(
            "UPDATE tickets SET address = ?, updated_at = ? WHERE id = ?",
            (address, datetime.now().isoformat(), ticket_id)
        )
        await self._conn.commit()
        self.session_state["has_address"] = True

    async def add_issue_to_ticket(self, ticket_id: str, issue: str):
        """Add issue description to existing ticket"""
        await self._conn.execute(
            "UPDATE tickets SET issue = ?, updated_at = ? WHERE id = ?",
            (issue, datetime.now().isoformat(), ticket_id)
        )
        await self._conn.commit()
        self.session_state["has_issue"] = True
        self.session_state["ready_for_quote"] = True

    async def finalize_ticket_fast(self, ticket_id: str, price: float) -> bool:
        """Finalize ticket with price"""
        lock = self._get_finalize_lock(ticket_id)
        async with lock:
            try:
                cur = await self._conn.execute("SELECT status FROM tickets WHERE id = ? LIMIT 1", (ticket_id,))
                row = await cur.fetchone()
                if row and row[0] == 'finalized':
                    return True
                    
                await self._conn.execute(
                    "UPDATE tickets SET price = ?, status = 'finalized', updated_at = ? WHERE id = ?",
                    (price, datetime.now().isoformat(), ticket_id)
                )
                await self._conn.commit()
                return True
            except Exception:
                logger.exception("finalize_ticket_fast error")
                return False

    async def get_ticket_fast(self, ticket_id: str) -> Optional[dict]:
        """Get ticket information"""
        try:
            self._conn.row_factory = aiosqlite.Row
            cur = await self._conn.execute("SELECT * FROM tickets WHERE id = ? LIMIT 1", (ticket_id,))
            r = await cur.fetchone()
            return dict(r) if r else None
        except Exception:
            logger.exception("get_ticket_fast error")
            return None

    async def update_ticket_fields(self, ticket_id: str, **fields):
        """Update multiple ticket fields"""
        if not fields:
            return
        cols = ", ".join(f"{k} = ?" for k in fields.keys())
        vals = list(fields.values()) + [datetime.now().isoformat(), ticket_id]
        sql = f"UPDATE tickets SET {cols}, updated_at = ? WHERE id = ?"
        await self._conn.execute(sql, vals)
        await self._conn.commit()

    def get_next_required_field(self) -> Optional[str]:
        """Returns the next required field that needs to be collected"""
        if not self.session_state["has_name"] or not self.session_state["has_email"]:
            return "name_email"
        elif not self.session_state["has_phone"]:
            return "phone"
        elif not self.session_state["has_address"]:
            return "address"
        elif not self.session_state["has_issue"]:
            return "issue"
        return None

    async def close(self):
        """Close database connection"""
        if self._conn:
            await self._conn.close()

ultra_db = UltraFastTicketDB()
