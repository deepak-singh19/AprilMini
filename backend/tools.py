"""
Function tools and ticket operations for Claude IT Help Desk Agent
"""
import uuid
from typing import Dict
from livekit.agents import RunContext, function_tool
from config import SUPPORTED_SERVICES
from database import ultra_db
from logger import get_logger
from validation import validate_email, validate_phone, format_phone, normalize_spoken_email

logger = get_logger(__name__)

def ultra_fast_classify(issue: str) -> str:
    """Optimized issue classification"""
    if not issue:
        return "wifi"
    s = issue.lower()
    if any(k in s for k in ("wifi", "wi-fi", "internet", "network", "connection", "connected", "connecting")):
        return "wifi"
    if any(k in s for k in ("email", "login", "password")):
        return "email"
    if any(k in s for k in ("laptop", "computer", "slow", "performance")):
        return "laptop"
    if any(k in s for k in ("printer", "print")):
        return "printer"
    return "wifi"

@function_tool
async def create_ticket_with_contact_info(ctx: RunContext, name: str, email: str) -> dict:
    """Creates a new ticket with name and email, then asks for phone and address together"""
    try:
        # Normalize and validate email
        normalized_email = normalize_spoken_email(email)
        email_valid, email_error = validate_email(normalized_email)
        if not email_valid:
            return {
                "ok": False,
                "immediate_response": f"I need a valid email address. {email_error} Please provide your email in the format: user@domain.com",
                "next_step": "collect_name_email"
            }
        
        # Validate name
        if not name or not name.strip():
            return {
                "ok": False,
                "immediate_response": "Please provide your full name.",
                "next_step": "collect_name_email"
            }
        
        ticket_id = f"TK-{uuid.uuid4().hex[:8].upper()}"
        await ultra_db.create_ticket_with_name_email(ticket_id, name.strip(), normalized_email)
        
        resp = f"Thanks, {name.strip()}. What's your phone number?"
        return {
            "ok": True, 
            "ticket_id": ticket_id, 
            "immediate_response": resp,
            "next_step": "collect_phone"
        }
    except Exception as e:
        logger.exception("create_ticket_with_contact_info error")
        return {"ok": False, "error": str(e)}

@function_tool
async def add_phone_number(ctx: RunContext, ticket_id: str, phone: str) -> dict:
    """Adds phone number to existing ticket"""
    try:
        if ticket_id != ultra_db.current_ticket_id:
            return {"ok": False, "error": "Invalid ticket"}
        
        # Validate phone number
        phone_valid, phone_error = validate_phone(phone)
        if not phone_valid:
            return {
                "ok": False,
                "immediate_response": f"I need a valid phone number. {phone_error}",
                "next_step": "collect_phone"
            }
        
        # Format phone number
        formatted_phone = format_phone(phone)
        await ultra_db.add_phone_to_ticket(ticket_id, formatted_phone)
        
        resp = f"Got your phone number: {formatted_phone}. Now what's your address?"
        return {
            "ok": True,
            "ticket_id": ticket_id,
            "immediate_response": resp,
            "next_step": "collect_address"
        }
    except Exception as e:
        logger.exception("add_phone_number error")
        return {"ok": False, "error": str(e)}

@function_tool
async def add_phone_and_address(ctx: RunContext, ticket_id: str, phone: str, address: str) -> dict:
    """Adds both phone number and address to existing ticket"""
    try:
        if ticket_id != ultra_db.current_ticket_id:
            return {"ok": False, "error": "Invalid ticket"}
        
        # Validate phone number
        phone_valid, phone_error = validate_phone(phone)
        if not phone_valid:
            return {
                "ok": False,
                "immediate_response": f"I need a valid phone number. {phone_error}",
                "next_step": "collect_phone_and_address"
            }
        
        # Validate address
        if not address or not address.strip():
            return {
                "ok": False,
                "immediate_response": "Please provide your address.",
                "next_step": "collect_phone_and_address"
            }
        
        # Format phone number
        formatted_phone = format_phone(phone)
        await ultra_db.add_phone_to_ticket(ticket_id, formatted_phone)
        await ultra_db.add_address_to_ticket(ticket_id, address.strip())
        
        resp = f"Got it. What issue are you facing today?"
        return {
            "ok": True,
            "ticket_id": ticket_id,
            "immediate_response": resp,
            "next_step": "collect_issue"
        }
    except Exception as e:
        logger.exception("add_phone_and_address error")
        return {"ok": False, "error": str(e)}

@function_tool
async def add_address(ctx: RunContext, ticket_id: str, address: str) -> dict:
    """Adds address to existing ticket"""
    try:
        if ticket_id != ultra_db.current_ticket_id:
            return {"ok": False, "error": "Invalid ticket"}
        
        # Validate address
        if not address or not address.strip():
            return {
                "ok": False,
                "immediate_response": "Please provide your address.",
                "next_step": "collect_address"
            }
        
        await ultra_db.add_address_to_ticket(ticket_id, address.strip())
        resp = f"Perfect! Address saved: {address.strip()}. Now, what IT issue can I help you with today?"
        return {
            "ok": True,
            "ticket_id": ticket_id,
            "immediate_response": resp,
            "next_step": "collect_issue"
        }
    except Exception as e:
        logger.exception("add_address error")
        return {"ok": False, "error": str(e)}

@function_tool
async def quote_price_for_issue(ctx: RunContext, ticket_id: str, issue: str) -> dict:
    """Quotes price for IT issue and asks for confirmation"""
    try:
        if ticket_id != ultra_db.current_ticket_id:
            return {"ok": False, "error": "Invalid ticket"}
        
        # Check if we have all required information (name, email, phone, address)
        next_field = ultra_db.get_next_required_field()
        if next_field and next_field != "issue":
            if next_field == "name_email":
                resp = "I still need your name and email address first."
            elif next_field == "phone":
                resp = "I still need your phone number."
            elif next_field == "address":
                resp = "I still need your address."
            else:
                resp = "I still need more information before I can quote a price."
            
            return {
                "ok": False,
                "immediate_response": resp,
                "next_step": f"collect_{next_field}"
            }
        
      
        await ultra_db.add_issue_to_ticket(ticket_id, issue)
        
       
        service_type = ultra_fast_classify(issue)
        service_info = SUPPORTED_SERVICES[service_type]
        price = service_info["price"]
        service_name = service_info["name"]
        
        
        resp = f"That's one of our supported issues. The service fee is ${price}. Should I create a ticket?"
        
        return {
            "ok": True,
            "ticket_id": ticket_id,
            "service_type": service_type,
            "price": price,
            "immediate_response": resp,
            "next_step": "confirm_price"
        }
    except Exception as e:
        logger.exception("quote_price_for_issue error")
        return {"ok": False, "error": str(e)}

@function_tool
async def edit_ticket_info(ctx: RunContext, ticket_id: str, field: str, new_value: str) -> dict:
    """Edits existing ticket information"""
    try:
        if ticket_id != ultra_db.current_ticket_id:
            return {"ok": False, "error": "Invalid ticket"}
        
        field_lower = field.lower()
        
        if field_lower in ["name"]:
            await ultra_db.update_ticket_fields(ticket_id, name=new_value)
            resp = f"Updated name to: {new_value}"
        elif field_lower in ["email"]:
            await ultra_db.update_ticket_fields(ticket_id, email=new_value)
            resp = f"Updated email to: {new_value}"
        elif field_lower in ["phone", "phone_number"]:
            await ultra_db.update_ticket_fields(ticket_id, phone=new_value)
            resp = f"Updated phone to: {new_value}"
        elif field_lower in ["address"]:
            await ultra_db.update_ticket_fields(ticket_id, address=new_value)
            resp = f"Updated address to: {new_value}"
        elif field_lower in ["issue", "problem"]:
            await ultra_db.update_ticket_fields(ticket_id, issue=new_value)
            resp = f"Updated issue to: {new_value}"
        else:
            resp = f"I can update: name, email, phone, address, or issue. What would you like to change?"
        
        return {"ok": True, "ticket_id": ticket_id, "immediate_response": resp}
    except Exception as e:
        logger.exception("edit_ticket_info error")
        return {"ok": False, "error": str(e)}

@function_tool
async def finalize_ticket_ultra_fast(ctx: RunContext, ticket_id: str, service_type: str) -> dict:
    """Finalizes ticket with service type and price"""
    try:
        if ticket_id != ultra_db.current_ticket_id:
            return {"ok": False, "error": "Invalid ticket"}
        
        # Validate service type
        if service_type not in SUPPORTED_SERVICES:
            service_type = ultra_fast_classify(service_type)
        
        price = SUPPORTED_SERVICES[service_type]["price"]
        ok = await ultra_db.finalize_ticket_fast(ticket_id, price)
        
        if ok:
            info = await ultra_db.get_ticket_fast(ticket_id)
            email = info.get("email", "your email") if info else "your email"
            resp = f"Ticket created. Your confirmation number is {ticket_id}. You'll get confirmation at {email}. Thank you!"
            ultra_db.ticket_finalized = True
            ultra_db.current_ticket_id = None
            return {"ok": True, "ticket_id": ticket_id, "price": price, "immediate_response": resp}
        
        return {"ok": False, "error": "finalization failed"}
    except Exception as e:
        logger.exception("finalize_ticket_ultra_fast error")
        return {"ok": False, "error": str(e)}

ALL_TOOLS = [
    create_ticket_with_contact_info,
    add_phone_number,
    add_phone_and_address,
    add_address,
    quote_price_for_issue,
    edit_ticket_info,
    finalize_ticket_ultra_fast
]
