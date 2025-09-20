import os
from livekit import api
from flask import Flask, request
from dotenv import load_dotenv
from flask_cors import CORS
from livekit.api import LiveKitAPI, ListRoomsRequest
import uuid

load_dotenv()

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

async def generate_room_name():
    name = "room-" + str(uuid.uuid4())[:8]
    rooms = await get_rooms()
    while name in rooms:
        name = "room-" + str(uuid.uuid4())[:8]
    return name

async def get_rooms():
    api = LiveKitAPI()
    rooms = await api.room.list_rooms(ListRoomsRequest())
    await api.aclose()
    return [room.name for room in rooms.rooms]

@app.route("/getToken")
def get_token():
    import asyncio
    name = request.args.get("name", "Anonymous")
    room = request.args.get("room", None)
    
    async def _get_token():
        if not room:
            room_name = await generate_room_name()
        else:
            room_name = room
            
        token = api.AccessToken(os.getenv("LIVEKIT_API_KEY"), os.getenv("LIVEKIT_API_SECRET")) \
            .with_identity(name)\
            .with_name(name)\
            .with_grants(api.VideoGrants(
                room_join=True,
                room=room_name
            ))
        
        return token.to_jwt()
    
    return asyncio.run(_get_token())

@app.route("/api/getToken")
def api_get_token():
    """Proxy endpoint for frontend"""
    return get_token()

@app.route("/api/getLatestTicket")
def get_latest_ticket():
    """Get the most recent ticket from the database"""
    try:
        import asyncio
        from database import ultra_db
        
        async def get_latest():
            await ultra_db.init_database()
            # Get the most recent ticket from our modular database
            import aiosqlite
            conn = await aiosqlite.connect(ultra_db.db_path)
            conn.row_factory = aiosqlite.Row
            cur = await conn.execute("SELECT * FROM tickets ORDER BY created_at DESC LIMIT 1")
            row = await cur.fetchone()
            await conn.close()
            return dict(row) if row else None
        
        latest_ticket = asyncio.run(get_latest())
        
        if not latest_ticket:
            return {"error": "No tickets found"}, 404
        
        return {
            "ticketId": latest_ticket["id"],
            "name": latest_ticket["name"],
            "email": latest_ticket["email"],
            "phone": latest_ticket["phone"],
            "address": latest_ticket["address"],
            "issue": latest_ticket["issue"],
            "price": latest_ticket["price"],
            "createdAt": latest_ticket["created_at"],
            "status": latest_ticket["status"]
        }
        
    except Exception as e:
        return {"error": f"Failed to get ticket: {str(e)}"}, 500

@app.route("/api/getTicketById/<ticket_id>")
def get_ticket_by_id(ticket_id):
    """Get a specific ticket by ID"""
    try:
        import asyncio
        from database import ultra_db
        
        async def get_ticket():
            await ultra_db.init_database()
            return await ultra_db.get_ticket_fast(ticket_id)
        
        ticket = asyncio.run(get_ticket())
        
        if not ticket:
            return {"error": "Ticket not found"}, 404
        
        return {
            "ticketId": ticket["id"],
            "name": ticket["name"],
            "email": ticket["email"],
            "phone": ticket["phone"],
            "address": ticket["address"],
            "issue": ticket["issue"],
            "price": ticket["price"],
            "createdAt": ticket["created_at"],
            "status": ticket["status"]
        }
        
    except Exception as e:
        return {"error": f"Failed to get ticket: {str(e)}"}, 500

if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5002))
    app.run(host="0.0.0.0", port=port, debug=True)