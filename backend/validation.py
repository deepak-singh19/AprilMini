import re
from typing import Tuple, Optional

def normalize_spoken_email(text: str) -> str:
    """
    Convert spoken email format to proper email format
    Examples:
    - "deepak nine six one five three at g mail dot com" -> "deepak96153@gmail.com"
    - "john at company dot com" -> "john@company.com"
    """
    if not text:
        return text
    
    text = text.lower().strip()
    
    # Common spoken patterns
    replacements = {
        ' at ': '@',
        ' dot ': '.',
        'underscore': '_',
        'dash': '-',
        'hyphen': '-',
        'space': '',
        ' ': ''
    }
    
    # Apply basic replacements
    for spoken, symbol in replacements.items():
        text = text.replace(spoken, symbol)
    
    # Handle number words
    number_words = {
        'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4',
        'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9'
    }
    
    for word, digit in number_words.items():
        text = text.replace(word, digit)
    
    # Handle common email domains
    domain_replacements = {
        'gmail': 'gmail',
        'yahoo': 'yahoo',
        'hotmail': 'hotmail',
        'outlook': 'outlook',
        'company': 'company',
        'business': 'business'
    }
    
    # Clean up any remaining spaces
    text = re.sub(r'\s+', '', text)
    
    return text

def validate_email(email: str) -> Tuple[bool, Optional[str]]:
    """
    Validate email address format
    Returns: (is_valid, error_message)
    """
    if not email or not email.strip():
        return False, "Email address is required"
    
    # First try to normalize spoken email format
    normalized_email = normalize_spoken_email(email)
    email = normalized_email.strip().lower()
    
   
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    
    if not re.match(email_pattern, email):
        return False, "Please enter a valid email address (e.g., user@example.com)"
    
   
    if len(email) > 254:  
        return False, "Email address is too long"
    
    if email.count('@') != 1:
        return False, "Email address must contain exactly one @ symbol"
    
    local_part, domain = email.split('@')
    if len(local_part) > 64: 
        return False, "Email local part is too long"
    
    if len(domain) > 253:  
        return False, "Email domain is too long"
    
    return True, None

def validate_phone(phone: str) -> Tuple[bool, Optional[str]]:
    """
    Validate phone number format
    Returns: (is_valid, error_message)
    """
    if not phone or not phone.strip():
        return False, "Phone number is required"
    
    
    digits_only = re.sub(r'[^\d]', '', phone)
    
    if len(digits_only) < 10:
        return False, "Phone number must be at least 10 digits"
    
    if len(digits_only) > 15:
        return False, "Phone number cannot be longer than 15 digits"
    
    
    if len(digits_only) == 10:
        
        if not re.match(r'^[2-9]\d{2}[2-9]\d{6}$', digits_only):
            return False, "Please enter a valid 10-digit phone number"
    elif len(digits_only) == 11 and digits_only.startswith('1'):
        
        if not re.match(r'^1[2-9]\d{2}[2-9]\d{6}$', digits_only):
            return False, "Please enter a valid 11-digit phone number starting with 1"
    else:
        return False, "Please enter a valid phone number (10 or 11 digits)"
    
    return True, None

def format_phone(phone: str) -> str:
    """
    Format phone number to standard format
    """
    digits_only = re.sub(r'[^\d]', '', phone)
    
    if len(digits_only) == 10:
        return f"({digits_only[:3]}) {digits_only[3:6]}-{digits_only[6:]}"
    elif len(digits_only) == 11 and digits_only.startswith('1'):
        return f"+1 ({digits_only[1:4]}) {digits_only[4:7]}-{digits_only[7:]}"
    else:
        return phone  
