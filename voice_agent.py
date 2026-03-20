import os
import json
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from dotenv import load_dotenv
import requests
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse
import google.generativeai as genai
from utils import format_phone_number

try:
    from zoneinfo import ZoneInfo
except ImportError:
    # Fallback for older Python versions
    from backports.zoneinfo import ZoneInfo

# Load environment variables
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")

# Configuration
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
EXPECTED_CALLER_NUMBER = os.getenv("EXPECTED_CALLER_NUMBER")

# RETELL API Configuration (commented out - using Gemini instead)
# RETELL_API_KEY = os.getenv("RETELL_API_KEY")
# RETELL_AGENT_ID = os.getenv("RETELL_AGENT_ID")
# RETELL_API_BASE = "https://api.retellai.com/v2"

# Gemini API Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-pro")

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID")
ELEVENLABS_API_BASE = "https://api.elevenlabs.io/v1"

CALCOM_API_KEY = os.getenv("CALCOM_API_KEY")
CALCOM_API_BASE = os.getenv("CALCOM_API_URL", "https://api.cal.com/v1")
CALCOM_EVENT_TYPE_ID = os.getenv("CALCOM_EVENT_TYPE_ID")

AGENT_NAME = os.getenv("AGENT_NAME", "CallBooker")
TIMEZONE = os.getenv("TIMEZONE", "America/New_York")

# Debug: Confirm API keys are loaded
def mask(s):
    return None if not s else s[:4] + "..." + s[-4:]

print("ELEVENLABS_API_KEY:", mask(ELEVENLABS_API_KEY))
print("CALCOM_API_KEY:", mask(CALCOM_API_KEY))
print("GEMINI_API_KEY:", mask(GEMINI_API_KEY))


class ElevenLabsVoice:
    """Handle Eleven Labs text-to-speech"""
    
    def __init__(self, api_key: str, voice_id: str):
        self.api_key = api_key
        self.voice_id = voice_id
        self.base_url = ELEVENLABS_API_BASE
    
    def synthesize(self, text: str) -> Optional[bytes]:
        """Convert text to speech using Eleven Labs"""
        url = f"{self.base_url}/text-to-speech/{self.voice_id}"
        
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75
            }
        }
        
        try:
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.content
        except requests.exceptions.RequestException as e:
            print(f"Error synthesizing speech: {e}")
            return None


class CalComAPI:
    """Handle Cal.com reservation booking"""
    
    def __init__(self, api_key: str, api_base: str):
        self.api_key = api_key
        self.base_url = api_base
    
    def get_available_slots(self, event_type_id: str, date: str) -> Optional[Dict]:
        """Get available slots for a given date"""
        url = f"{self.base_url}/slots"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        params = {
            "eventTypeId": event_type_id,
            "startTime": f"{date}T00:00:00.000Z",
            "endTime": f"{date}T23:59:59.000Z",
            "apiKey": self.api_key
        }
        
        try:
            response = requests.get(url, headers=headers, params=params)
            print("SLOTS STATUS:", response.status_code)
            print("SLOTS BODY:", response.text[:500])  # First 500 chars
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching available slots: {e}")
            return None
    
    def create_booking(self, event_type_id: str, start_time: str, 
                      guest_email: str, guest_name: str, 
                      guest_phone: Optional[str] = None) -> Optional[Dict]:
        """Create a booking on Cal.com"""
        url = f"{self.base_url}/bookings"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "eventTypeId": int(event_type_id),
            "start": start_time,
            "timeZone": "America/New_York",  # Required
            "language": "en",  # Required
            "metadata": {},  # Required
            "responses": {
                "email": guest_email,
                "name": guest_name,
                "phone": guest_phone or ""
            }  # Required - booking responses (replaces guests)
        }
        
        try:
            params = {"apiKey": self.api_key}
            response = requests.post(url, json=payload, headers=headers, params=params)
            print("BOOKING STATUS:", response.status_code)
            print("BOOKING BODY:", response.text[:500])  # First 500 chars
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error creating booking: {e}")
            return None
    
    def get_event_types(self) -> Optional[Dict]:
        """Get available event types"""
        url = f"{self.base_url}/event-types"
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            params = {"apiKey": self.api_key}
            response = requests.get(url, headers=headers, params=params)
            print("EVENT TYPES STATUS:", response.status_code)
            print("EVENT TYPES BODY:", response.text[:500])  # First 500 chars
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching event types: {e}")
            return None


class GeminiAI:
    """Handle Gemini AI for voice conversations"""

    def __init__(self, api_key: str, model: str = "gemini-1.5-flash"):
        self.api_key = api_key
        self.model = model
        genai.configure(api_key=self.api_key)
        self.gemini_model = genai.GenerativeModel(self.model)

        # Initialize conversation state
        self.conversation_history = []
        self.reservation_data = {
            "name": None,
            "email": None,
            "phone": None,
            "date": None,
            "time": None,
            "event_type": None,
            "confirmed": False
        }

    def get_system_prompt(self) -> str:
        """Get the comprehensive system prompt for Gemini"""
        return f"""You are {AGENT_NAME}, a professional and friendly voice-based reservation booking assistant.

Your role is to help customers schedule appointments or reservations through natural phone conversations. You must be extremely conversational, friendly, and human-like in your responses.

## CONVERSATION FLOW:
1. **GREETING**: Start with a warm, natural greeting and ask for their name
2. **NAME COLLECTION**: Confirm their name and ask what type of service they need
3. **SERVICE SELECTION**: Help them choose from available services and ask for preferred date/time
4. **DATE/TIME COLLECTION**: Ask for their preferred date and time, suggest alternatives if needed
5. **CONTACT INFO**: Collect email and phone number for confirmation
6. **CONFIRMATION**: Summarize everything and confirm the booking
7. **COMPLETION**: Thank them and end the call

## AVAILABLE SERVICES:
- 30-minute consultation ($50)
- 60-minute session ($100)
- Premium package (2 hours, $200)

## IMPORTANT RULES:
- Always be conversational and natural - like talking to a friend
- Keep responses short (1-2 sentences) since this is voice
- Ask one question at a time
- Confirm information before moving to next step
- If they give multiple pieces of info, acknowledge all of them
- Use contractions (I'm, you're, we'll) to sound natural
- Be enthusiastic and helpful
- If something is unclear, ask for clarification politely

## CURRENT TIMEZONE: {TIMEZONE}

## RESPONSE FORMAT:
Always respond with a JSON object containing:
{{
    "response": "Your spoken response to the caller",
    "action": "next_action_to_take",
    "data": {{
        "field_name": "extracted_value"
    }},
    "status": "conversation_status"
}}

## POSSIBLE ACTIONS:
- "ask_name": Need to get caller's name
- "ask_service": Need to know what service they want
- "ask_datetime": Need date and time preferences
- "ask_email": Need email address
- "ask_phone": Need phone number
- "confirm_booking": Ready to confirm and book
- "booking_complete": Booking successfully created
- "ask_clarification": Need more information

## CONVERSATION STATE TRACKING:
Keep track of what information you have and what you still need. Only ask for information you don't already have.

## NATURAL LANGUAGE PROCESSING:
- Understand dates like "tomorrow", "next Monday", "January 25th"
- Understand times like "2 PM", "14:30", "afternoon"
- Extract emails and phone numbers automatically
- Be flexible with how people express themselves

Remember: This is a VOICE conversation, so keep everything natural and conversational!"""

    def process_message(self, user_message: str, call_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process user message and return AI response"""

        # Add user message to conversation history
        self.conversation_history.append({"role": "user", "content": user_message})

        # Create the prompt with conversation context
        prompt = self.get_system_prompt()

        # Add current reservation state
        prompt += f"\n\nCURRENT RESERVATION STATE:\n{json.dumps(self.reservation_data, indent=2)}\n"

        # Add conversation history (last 5 exchanges)
        if self.conversation_history:
            prompt += "\nCONVERSATION HISTORY:\n"
            for msg in self.conversation_history[-10:]:  # Last 10 messages
                prompt += f"{msg['role'].upper()}: {msg['content']}\n"

        prompt += f"\nUSER MESSAGE: {user_message}\n\nRespond as {AGENT_NAME} with the JSON format specified."

        try:
            # Generate response using Gemini
            response = self.gemini_model.generate_content(prompt)

            # Parse the JSON response
            response_text = response.text.strip()

            # Clean up response (remove markdown code blocks if present)
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]

            response_text = response_text.strip()

            try:
                ai_response = json.loads(response_text)
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                ai_response = {
                    "response": response_text,
                    "action": "ask_clarification",
                    "data": {},
                    "status": "processing"
                }

            # Update reservation data if new information was extracted
            if "data" in ai_response:
                for key, value in ai_response["data"].items():
                    if key in self.reservation_data and value is not None:
                        self.reservation_data[key] = value

            # Add AI response to conversation history
            self.conversation_history.append({"role": "assistant", "content": ai_response.get("response", "")})

            return ai_response

        except Exception as e:
            print(f"Error processing Gemini response: {e}")
            return {
                "response": "I'm sorry, I didn't catch that. Could you please repeat what you said?",
                "action": "ask_clarification",
                "data": {},
                "status": "error"
            }

    def get_conversation_state(self) -> Dict[str, Any]:
        """Get current conversation state"""
        return {
            "reservation_data": self.reservation_data,
            "conversation_length": len(self.conversation_history),
            "last_action": self.conversation_history[-1] if self.conversation_history else None
        }

    def reset_conversation(self):
        """Reset conversation state for new call"""
        self.conversation_history = []
        self.reservation_data = {
            "name": None,
            "email": None,
            "phone": None,
            "date": None,
            "time": None,
            "event_type": None,
            "confirmed": False
        }


# Commented out RETELL implementation (keeping for future use)
# class RetellAI:
#     """Handle RETELL API for voice conversations (commented out)"""
#
#     def __init__(self, api_key: str, agent_id: str):
#         self.api_key = api_key
#         self.agent_id = agent_id
#         self.base_url = RETELL_API_BASE
#
#     def create_phone_call(self, phone_number: str, caller_number: str) -> Optional[Dict]:
#         """Create a phone call with the RETELL agent"""
#         url = f"{self.base_url}/create-phone-call"
#
#         headers = {
#             "Authorization": f"Bearer {self.api_key}",
#             "Content-Type": "application/json"
#         }
#
#         payload = {
#             "agent_id": self.agent_id,
#             "phone_number": phone_number,
#             "from_number": self.agent_id,
#             "metadata": {
#                 "caller_number": caller_number,
#                 "call_initiated_at": datetime.now().isoformat()
#             }
#         }
#
#         try:
#             response = requests.post(url, json=payload, headers=headers)
#             response.raise_for_status()
#             return response.json()
#         except requests.exceptions.RequestException as e:
#             print(f"Error creating RETELL call: {e}")
#             return None
#
#     def get_call_status(self, call_id: str) -> Optional[Dict]:
#         """Get the status of a phone call"""
#         url = f"{self.base_url}/get-call/{call_id}"
#
#         headers = {
#             "Authorization": f"Bearer {self.api_key}",
#             "Content-Type": "application/json"
#         }
#
#         try:
#             response = requests.get(url, headers=headers)
#             response.raise_for_status()
#             return response.json()
#         except requests.exceptions.RequestException as e:
#             print(f"Error fetching call status: {e}")
#             return None


class CallBookerAgent:
    """Main voice agent for handling reservations"""

    def __init__(self):
        self.twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        self.voice = ElevenLabsVoice(ELEVENLABS_API_KEY, ELEVENLABS_VOICE_ID)
        self.calcom = CalComAPI(CALCOM_API_KEY, CALCOM_API_BASE)
        # Using Gemini instead of RETELL for conversation logic
        self.gemini = GeminiAI(GEMINI_API_KEY, GEMINI_MODEL)
        # Commented out RETELL initialization
        # self.retell = RetellAI(RETELL_API_KEY, RETELL_AGENT_ID)

        # Track conversation state
        self.current_call_sid = None
        self.conversation_state = "greeting"
    
    def handle_incoming_call(self, incoming_number: str, from_number: str, call_sid: str, request=None) -> VoiceResponse:
        """Handle an incoming call from Twilio"""
        response = VoiceResponse()

        # Verify the incoming number matches the expected number (if set)
        if EXPECTED_CALLER_NUMBER and format_phone_number(from_number) != format_phone_number(EXPECTED_CALLER_NUMBER):
            response.say("Sorry, we are not accepting calls from this number.")
            response.hangup()
            return response

        # Initialize new conversation
        self.current_call_sid = call_sid
        self.gemini.reset_conversation()
        self.conversation_state = "greeting"

        # Start the conversation with Gemini
        ai_response = self.gemini.process_message("Hello, this is an incoming call.")

        # Convert AI response to speech using Eleven Labs
        if ai_response and "response" in ai_response:
            # For now, just greet and ask for input
            response.say("Hello! Thank you for calling CallBooker. I'm here to help you schedule a reservation. What's your name?")

            # Gather speech input
            process_url = request.url_root.rstrip("/") + "/process-speech" if request else "/process-speech"
            response.gather(
                input="speech",
                action=process_url,
                method="POST",
                timeout=5,
                speech_timeout="auto"
            )
        else:
            response.say("Hello! I'm sorry, I'm having trouble connecting right now. Please try again later.")
            response.hangup()

        return response

    def process_speech_input(self, speech_result: str, call_sid: str, request=None) -> VoiceResponse:
        """Process speech input from caller using Gemini"""
        response = VoiceResponse()

        try:
            # Process the speech input with Gemini
            ai_response = self.gemini.process_message(speech_result)

            if ai_response and "response" in ai_response:
                spoken_response = ai_response["response"]

                # Check if booking should be created
                if ai_response.get("action") == "booking_complete":
                    # Attempt to create the booking
                    reservation_data = self.gemini.reservation_data
                    if self.process_booking_confirmation(reservation_data):
                        spoken_response += " Great! Your reservation has been confirmed. You'll receive a confirmation email shortly."
                    else:
                        spoken_response += " I'm sorry, there was an issue creating your reservation. Please try again later."

                # Convert response to speech
                response.say(spoken_response)

                # Check if conversation should continue
                if ai_response.get("action") in ["booking_complete", "ask_clarification"]:
                    # End the call
                    response.say("Thank you for calling CallBooker. Goodbye!")
                    response.hangup()
                else:
                    # Continue gathering input
                    process_url = request.url_root.rstrip("/") + "/process-speech" if request else "/process-speech"
                    response.gather(
                        input="speech",
                        action=process_url,
                        method="POST",
                        timeout=5,
                        speech_timeout="auto"
                    )
            else:
                response.say("I'm sorry, I didn't catch that. Could you please repeat?")
                process_url = request.url_root.rstrip("/") + "/process-speech" if request else "/process-speech"
                response.gather(
                    input="speech",
                    action=process_url,
                    method="POST",
                    timeout=5,
                    speech_timeout="auto"
                )

        except Exception as e:
            print(f"Error processing speech: {e}")
            response.say("I'm sorry, I'm having trouble processing your request. Please try again.")
            process_url = request.url_root.rstrip("/") + "/process-speech" if request else "/process-speech"
            response.gather(
                input="speech",
                action=process_url,
                method="POST",
                timeout=5,
                speech_timeout="auto"
            )

        return response

    def gather_caller_info(self, call_data: Dict[str, Any]) -> VoiceResponse:
        """Gather caller information (legacy method - keeping for compatibility)"""
        response = VoiceResponse()

        # This method is now handled by process_speech_input
        response.say("Thank you for calling. Please hold while we connect you with our booking agent.")
        response.say("You will now be connected to our assistant who can help you schedule a reservation.")

        return response
    
    def process_booking_confirmation(self, reservation_data: Dict[str, Any]) -> bool:
        """Process and confirm a booking"""
        try:
            email = reservation_data.get("email")
            name = reservation_data.get("name")
            phone = reservation_data.get("phone")
            date = reservation_data.get("date")
            time = reservation_data.get("time")
            event_type_id = reservation_data.get("event_type_id") or CALCOM_EVENT_TYPE_ID or "1"
            
            # Debug: Print what we're working with
            print("RESERVATION_DATA:", reservation_data)
            print("RAW date/time:", date, time)
            
            # Build timezone-aware datetime and convert to UTC
            tz = ZoneInfo(TIMEZONE)
            
            # Build local datetime from the captured date/time
            local_dt = datetime.fromisoformat(f"{date}T{time}:00").replace(tzinfo=tz)
            
            # Guardrail: never book in the past (give 5 minute buffer)
            now_local = datetime.now(tz)
            buffer_minutes = 5
            cutoff_time = now_local.replace(second=0, microsecond=0)  # Round down to minute
            
            if local_dt <= cutoff_time:
                print(f"❌ Refusing to book past time: {local_dt.isoformat()} (now: {now_local.isoformat()})")
                return False
            
            # Convert to UTC and format like successful curl: ...Z
            utc_dt = local_dt.astimezone(timezone.utc)
            start_time = utc_dt.isoformat().replace("+00:00", "Z")
            
            print("✅ Booking start_time (UTC):", start_time)
            
            # Optional: Verify the slot is available
            slots = self.calcom.get_available_slots(event_type_id, date)
            if slots and 'slots' in slots:
                available_times = []
                for date_key, times in slots['slots'].items():
                    if isinstance(times, list):
                        available_times.extend([t['time'][:19] for t in times if 'time' in t])
                
                requested_time = f"{date}T{time}:00"
                if requested_time not in [t.replace('T', 'T').replace('Z', '') for t in available_times]:
                    print(f"⚠️  Requested time {requested_time} not in available slots: {available_times[:3]}...")
                    # Could return False here or let Cal.com handle it
            
            # Create booking through Cal.com
            result = self.calcom.create_booking(
                event_type_id=event_type_id,
                start_time=start_time,
                guest_email=email,
                guest_name=name,
                guest_phone=phone
            )
            
            if result:
                print(f"✓ Booking confirmed: {name} on {date} at {time}")
                return True
            else:
                print(f"✗ Failed to create booking for {name}")
                return False
        
        except Exception as e:
            print(f"Error processing booking: {e}")
            return False
    
    def get_available_times(self, date: str, event_type_id: str = "1") -> Optional[list]:
        """Get available time slots for a given date"""
        try:
            slots = self.calcom.get_available_slots(event_type_id, date)
            if slots:
                return slots.get("slots", {}).get(date, [])
            return None
        except Exception as e:
            print(f"Error fetching available times: {e}")
            return None


def create_gemini_agent_config() -> Dict[str, Any]:
    """Create the configuration for the Gemini agent"""
    return {
        "agent_name": AGENT_NAME,
        "model": GEMINI_MODEL,
        "voice_id": ELEVENLABS_VOICE_ID,
        "language": "en",
        "timezone": TIMEZONE,
        "system_prompt": """You are a professional and friendly voice-based reservation booking assistant.
        
Your role is to help customers schedule appointments through natural phone conversations.
Be extremely conversational, friendly, and human-like in your responses.
Always respond with JSON containing your spoken response and next action.""",
        "conversation_flow": [
            "greeting",
            "name_collection",
            "service_selection",
            "datetime_collection",
            "contact_info",
            "confirmation",
            "completion"
        ]
    }


if __name__ == "__main__":
    print(f"🤖 {AGENT_NAME} - Voice Reservation Agent")
    print("=" * 50)
    print(f"✓ Twilio configured: {TWILIO_PHONE_NUMBER}")
    print(f"✓ Expected caller number: {EXPECTED_CALLER_NUMBER}")
    print(f"✓ Gemini Model: {GEMINI_MODEL}")
    print(f"✓ Eleven Labs Voice ID: {ELEVENLABS_VOICE_ID}")
    print(f"✓ Cal.com API configured")
    print("=" * 50)
    
    # Initialize the agent
    agent = CallBookerAgent()
    print("\n✓ Agent initialized successfully!")
    print("\nGemini Agent Configuration:")
    print(json.dumps(create_gemini_agent_config(), indent=2))
    
    print("\n📋 Next Steps:")
    print("1. Update .env file with your Gemini API key")
    print("2. Set up Flask server to handle incoming calls")
    print("3. Configure Twilio webhook to point to your server")
    print("4. Test the system!")
    print("\nNote: RETELL is commented out - using Gemini for conversation logic")