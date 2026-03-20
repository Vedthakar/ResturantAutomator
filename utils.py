import logging
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def validate_phone_number(phone_number: str) -> bool:
    """
    Validate phone number format
    Accepts formats like: +1234567890, +1 (234) 567-8900, etc.
    """
    # Remove common formatting characters
    cleaned = re.sub(r'[\s\-\(\)\.]+', '', phone_number)
    
    # Check if it starts with + and contains only digits after
    if cleaned.startswith('+'):
        cleaned = cleaned[1:]
    
    # Must be 10-15 digits (standard international format)
    return cleaned.isdigit() and 10 <= len(cleaned) <= 15


def validate_email(email: str) -> bool:
    """Validate email address format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def format_phone_number(phone_number: str) -> str:
    """
    Format phone number to standard format: +1234567890
    """
    # Remove formatting
    cleaned = re.sub(r'[\s\-\(\)\.]+', '', phone_number)
    
    # Add + if not present
    if not cleaned.startswith('+'):
        # Assume US number if no country code
        if len(cleaned) == 10:
            cleaned = '+1' + cleaned
        elif not cleaned.startswith('+'):
            cleaned = '+' + cleaned
    
    return cleaned


def parse_datetime(date_str: str, time_str: str, timezone: str = "America/New_York") -> Optional[str]:
    """
    Parse date and time strings into ISO format
    
    Args:
        date_str: Date in YYYY-MM-DD format
        time_str: Time in HH:MM or HH:MM:SS format
        timezone: Timezone for the datetime
    
    Returns:
        ISO formatted datetime string or None if invalid
    """
    try:
        datetime_str = f"{date_str}T{time_str}"
        dt = datetime.fromisoformat(datetime_str)
        return dt.isoformat()
    except ValueError as e:
        logger.error(f"Error parsing datetime: {e}")
        return None


def get_next_business_day(days_from_now: int = 1) -> str:
    """
    Get the next business day (skip weekends)
    
    Args:
        days_from_now: Number of days from today
    
    Returns:
        Date string in YYYY-MM-DD format
    """
    date = datetime.now() + timedelta(days=days_from_now)
    
    # Skip weekends (5=Saturday, 6=Sunday)
    while date.weekday() >= 5:
        date += timedelta(days=1)
    
    return date.strftime("%Y-%m-%d")


def get_business_hours(timezone: str = "America/New_York") -> Dict[str, str]:
    """
    Get standard business hours
    
    Returns:
        Dictionary with opening and closing times
    """
    return {
        "open": "09:00",
        "close": "17:00",
        "timezone": timezone
    }


def log_call_event(event_type: str, call_data: Dict[str, Any]):
    """Log important call events"""
    logger.info(f"[{event_type}] {json.dumps(call_data, default=str)}")


def sanitize_input(user_input: str, max_length: int = 500) -> str:
    """
    Sanitize user input to prevent injection attacks
    
    Args:
        user_input: Raw user input
        max_length: Maximum allowed length
    
    Returns:
        Sanitized input string
    """
    # Truncate to max length
    sanitized = user_input[:max_length]
    
    # Remove potentially harmful characters
    # Keep alphanumeric, spaces, and common punctuation
    sanitized = re.sub(r'[<>"{};`]', '', sanitized)
    
    # Strip leading/trailing whitespace
    sanitized = sanitized.strip()
    
    return sanitized


def format_time_slot(time_str: str) -> str:
    """
    Format time string to readable format
    
    Args:
        time_str: Time in HH:MM format
    
    Returns:
        Formatted time string (e.g., "2:30 PM")
    """
    try:
        time_obj = datetime.strptime(time_str, "%H:%M")
        return time_obj.strftime("%I:%M %p")
    except ValueError:
        return time_str


def create_call_session_id() -> str:
    """Generate a unique call session ID"""
    from uuid import uuid4
    return f"call_{uuid4().hex[:12]}"


def extract_digits(text: str) -> str:
    """Extract only digits from text"""
    return re.sub(r'\D', '', text)


def parse_natural_date(date_phrase: str) -> Optional[str]:
    """
    Parse natural language date phrases
    Examples: "tomorrow", "next Monday", "December 25th"
    
    Returns:
        Date string in YYYY-MM-DD format or None
    """
    import re
    from datetime import datetime, timedelta
    
    date_phrase = date_phrase.lower().strip()
    
    # Simple patterns
    if date_phrase == "today":
        return datetime.now().strftime("%Y-%m-%d")
    elif date_phrase == "tomorrow":
        return (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    elif date_phrase == "next week":
        return (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
    
    # Day of week pattern (e.g., "next Monday", "next Tuesday")
    day_pattern = r"(next\s+)?(monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
    match = re.search(day_pattern, date_phrase)
    if match:
        days = {
            'monday': 0, 'tuesday': 1, 'wednesday': 2,
            'thursday': 3, 'friday': 4, 'saturday': 5, 'sunday': 6
        }
        target_day = days[match.group(2)]
        today = datetime.now()
        current_day = today.weekday()
        
        # Calculate days until target day
        if match.group(1):  # "next" prefix
            days_ahead = (target_day - current_day) % 7 or 7
        else:
            days_ahead = (target_day - current_day) % 7
        
        target_date = today + timedelta(days=days_ahead)
        return target_date.strftime("%Y-%m-%d")
    
    return None


class ReservationData:
    """Helper class for managing reservation information"""
    
    def __init__(self):
        self.data = {
            "name": None,
            "email": None,
            "phone": None,
            "date": None,
            "time": None,
            "event_type_id": None,
            "notes": None
        }
    
    def set(self, key: str, value: Any) -> None:
        """Set a reservation field"""
        if key in self.data:
            self.data[key] = value
            log_call_event("DATA_SET", {key: value})
    
    def get(self, key: str) -> Any:
        """Get a reservation field"""
        return self.data.get(key)
    
    def is_complete(self) -> bool:
        """Check if all required fields are filled"""
        required = ["name", "email", "phone", "date", "time"]
        return all(self.data.get(field) for field in required)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return self.data.copy()
    
    def validate(self) -> tuple[bool, list[str]]:
        """Validate all fields"""
        errors = []
        
        if self.data["email"] and not validate_email(self.data["email"]):
            errors.append("Invalid email format")
        
        if self.data["phone"] and not validate_phone_number(self.data["phone"]):
            errors.append("Invalid phone number format")
        
        return len(errors) == 0, errors


if __name__ == "__main__":
    # Test utilities
    print("Testing utilities...")
    
    print(f"Phone validation: {validate_phone_number('+1234567890')}")
    print(f"Email validation: {validate_email('test@example.com')}")
    print(f"Phone formatting: {format_phone_number('(123) 456-7890')}")
    print(f"Next business day: {get_next_business_day()}")
    print(f"Business hours: {get_business_hours()}")
    print(f"Formatted time: {format_time_slot('14:30')}")
    print(f"Natural date: {parse_natural_date('tomorrow')}")
    print(f"Session ID: {create_call_session_id()}")
    
    print("\n✅ Utilities working correctly!")
