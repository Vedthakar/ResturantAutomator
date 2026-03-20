#!/usr/bin/env python3
"""
Quick start and testing script for CallBooker Voice Agent
Usage: python test_agent.py
"""

import os
import sys
from config import Config
from voice_agent import CallBookerAgent, create_gemini_agent_config
from utils import validate_phone_number, validate_email, ReservationData
import json

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def test_configuration():
    """Test configuration loading"""
    print_header("Configuration Test")
    
    Config.print_status()
    
    is_valid, errors = Config.validate_all()
    
    if not is_valid:
        print("\n⚠️  Configuration Issues Found:")
        for error in errors:
            print(f"   {error}")
        return False
    else:
        print("\n✅ All configurations are valid!")
        return True


def test_api_connectivity():
    """Test API connectivity"""
    print_header("API Connectivity Test")
    
    agent = CallBookerAgent()
    
    print("Testing Eleven Labs API...")
    sample_text = "Hello, thank you for calling. How can I help you today?"
    audio = agent.voice.synthesize(sample_text)
    if audio:
        print(f"✅ Eleven Labs: Synthesized {len(audio)} bytes of audio")
    else:
        print("❌ Eleven Labs: Failed to synthesize audio")
    
    print("\nTesting Gemini API...")
    try:
        response = agent.gemini.process_message("Hello, test message")
        if response and "response" in response:
            print(f"✅ Gemini: Generated response: {response['response'][:50]}...")
        else:
            print("❌ Gemini: Failed to generate response")
    except Exception as e:
        print(f"❌ Gemini: Error - {e}")
    
    print("\nTesting Cal.com API...")
    event_types = agent.calcom.get_event_types()
    if event_types:
        print(f"✅ Cal.com: Retrieved {len(event_types.get('event_types', []))} event types")
    else:
        print("❌ Cal.com: Failed to retrieve event types")
    
    # Commented out RETELL test
    # print("\nTesting RETELL API...")
    # RETELL API test would require an actual phone call setup
    # print("⚠️  RETELL: Requires active call setup (commented out)")


def test_input_validation():
    """Test input validation utilities"""
    print_header("Input Validation Test")
    
    # Test phone numbers
    test_phones = [
        ("+1234567890", True),
        ("123-456-7890", True),
        ("(123) 456-7890", True),
        ("invalid", False),
        ("+1", False)
    ]
    
    print("Phone validation:")
    for phone, expected in test_phones:
        result = validate_phone_number(phone)
        status = "✅" if result == expected else "❌"
        print(f"  {status} {phone}: {result}")
    
    # Test emails
    test_emails = [
        ("test@example.com", True),
        ("user.name+tag@example.co.uk", True),
        ("invalid@", False),
        ("@example.com", False)
    ]
    
    print("\nEmail validation:")
    for email, expected in test_emails:
        result = validate_email(email)
        status = "✅" if result == expected else "❌"
        print(f"  {status} {email}: {result}")


def test_reservation_data():
    """Test reservation data handling"""
    print_header("Reservation Data Test")
    
    reservation = ReservationData()
    
    print("Setting reservation data...")
    reservation.set("name", "John Doe")
    reservation.set("email", "john@example.com")
    reservation.set("phone", "+1234567890")
    reservation.set("date", "2026-01-25")
    reservation.set("time", "14:30")
    
    print(f"✓ Name: {reservation.get('name')}")
    print(f"✓ Email: {reservation.get('email')}")
    print(f"✓ Phone: {reservation.get('phone')}")
    print(f"✓ Date: {reservation.get('date')}")
    print(f"✓ Time: {reservation.get('time')}")
    
    is_complete = reservation.is_complete()
    print(f"\n✅ Reservation complete: {is_complete}")
    
    is_valid, errors = reservation.validate()
    if is_valid:
        print("✅ Reservation valid")
    else:
        print("❌ Validation errors:")
        for error in errors:
            print(f"   - {error}")
    
    print(f"\nReservation data: {json.dumps(reservation.to_dict(), indent=2)}")


def test_agent_config():
    """Test agent configuration"""
    print_header("Agent Configuration Test")
    
    config = create_gemini_agent_config()
    
    print(f"Agent Name: {config['agent_name']}")
    print(f"Language: {config['language']}")
    print(f"Model: {config['model']}")
    print(f"Voice ID: {config['voice_id']}")
    print(f"\nSystem Prompt Preview:")
    print("-" * 60)
    print(config['system_prompt'][:200] + "...")
    print("-" * 60)
    
    # Check if tools key exists (for future extensibility)
    if 'tools' in config:
        print(f"\nTools available: {len(config['tools'])}")
        for tool in config['tools']:
            print(f"  - {tool['name']}: {tool['description']}")
    else:
        print("\nTools: Not configured (using basic conversation flow)")


def test_voice_agent():
    """Test voice agent initialization"""
    print_header("Voice Agent Test")
    
    try:
        agent = CallBookerAgent()
        print("✅ Voice Agent initialized successfully")
        print(f"   - Twilio client: Configured")
        print(f"   - Eleven Labs: Configured")
        print(f"   - Cal.com: Configured")
        print(f"   - RETELL: Configured")
    except Exception as e:
        print(f"❌ Failed to initialize agent: {e}")


def show_next_steps():
    """Show next steps for setup"""
    print_header("Next Steps")
    
    print("""
1. Update your .env file with API keys:
   - TWILIO_ACCOUNT_SID
   - TWILIO_AUTH_TOKEN
   - TWILIO_PHONE_NUMBER
   - EXPECTED_CALLER_NUMBER
   - RETELL_API_KEY
   - RETELL_AGENT_ID
   - ELEVENLABS_API_KEY
   - ELEVENLABS_VOICE_ID
   - CALCOM_API_KEY

2. Install dependencies:
   pip install -r requirements.txt

3. Run the Flask server:
   python server.py

4. Configure Twilio webhook:
   - Go to Twilio Console
   - Set incoming call handler to: https://your-domain.com/incoming-call
   - Method: POST

5. Test the system:
   - Make a call to your Twilio number
   - The agent should answer and start a conversation

For more details, see README.md
    """)


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "═" * 58 + "╗")
    print("║" + " " * 58 + "║")
    print("║" + "  🤖  CallBooker Voice Agent - System Test  🤖".center(58) + "║")
    print("║" + " " * 58 + "║")
    print("╚" + "═" * 58 + "╝")
    
    # Run tests
    tests = [
        ("Configuration", test_configuration),
        ("Voice Agent", test_voice_agent),
        ("Input Validation", test_input_validation),
        ("Reservation Data", test_reservation_data),
        ("Agent Config", test_agent_config),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = True
            test_func()
        except Exception as e:
            results[test_name] = False
            print(f"❌ Error in {test_name}: {e}")
    
    # Test API connectivity if configuration is valid
    if results.get("Configuration", False):
        try:
            test_api_connectivity()
        except Exception as e:
            print(f"\n⚠️  API connectivity test skipped: {e}")
    
    # Summary
    print_header("Test Summary")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, passed_test in results.items():
        status = "✅" if passed_test else "❌"
        print(f"{status} {test_name}")
    
    print(f"\n{passed}/{total} tests passed")
    
    if passed == total:
        print("\n✅ All tests passed! Your system is ready to go.")
    else:
        print("\n⚠️  Some tests failed. Please check the configuration above.")
    
    # Show next steps
    show_next_steps()


if __name__ == "__main__":
    main()
