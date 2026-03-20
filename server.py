import os
from flask import Flask, request, Response
from dotenv import load_dotenv
from voice_agent import CallBookerAgent

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Initialize the agent
agent = CallBookerAgent()

# Expected phone number to route calls to the agent
EXPECTED_CALLER_NUMBER = os.getenv("EXPECTED_CALLER_NUMBER")


@app.route("/incoming-call", methods=["POST"])
def incoming_call():
    """
    Handle incoming calls from Twilio
    Webhook URL: https://your-domain.com/incoming-call
    """
    # Get the phone number that the call is coming from
    from_number = request.form.get("From")
    to_number = request.form.get("To")
    call_sid = request.form.get("CallSid")
    
    print(f"📞 Incoming call: {from_number} -> {to_number} (SID: {call_sid})")
    
    # Debug phone numbers
    print("To:", to_number)
    print("From:", from_number)
    print("EXPECTED_CALLER_NUMBER:", EXPECTED_CALLER_NUMBER)
    
    # Handle the incoming call
    response = agent.handle_incoming_call(to_number, from_number, call_sid, request)
    
    return Response(str(response), mimetype="text/xml")


@app.route("/process-speech", methods=["GET", "POST"])
def process_speech():
    """
    Process speech input from caller using Gemini AI
    """
    speech_result = request.values.get("SpeechResult", "")
    call_sid = request.values.get("CallSid", "")
    
    # Check confidence if provided
    confidence = request.values.get("Confidence")
    if confidence and float(confidence) < 0.3:
        print(f"⚠️  Low confidence speech: '{speech_result}' ({confidence}) - may need user to repeat")
    
    print(f"🎤 Processing speech: '{speech_result}' (Call: {call_sid})")

    # Process the speech input with Gemini
    response = agent.process_speech_input(speech_result, call_sid, request)

    return Response(str(response), mimetype="text/xml")


@app.route("/booking-confirmation", methods=["POST"])
def booking_confirmation():
    """
    Handle booking confirmation from RETELL agent
    This webhook would be called after the conversation completes
    """
    reservation_data = request.json
    
    print(f"✅ Processing booking confirmation: {reservation_data}")
    
    # Process the booking
    success = agent.process_booking_confirmation(reservation_data)
    
    return {
        "success": success,
        "message": "Booking processed successfully" if success else "Failed to process booking"
    }


@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "CallBooker Voice Agent",
        "timestamp": __import__('datetime').datetime.now().isoformat()
    }


@app.route("/", methods=["GET"])
def home():
    """Home endpoint"""
    return {
        "service": "CallBooker Voice Agent",
        "endpoints": {
            "/incoming-call": "POST - Twilio webhook for incoming calls",
            "/gather-caller-info": "POST - Gather caller information",
            "/booking-confirmation": "POST - Process booking confirmation",
            "/health": "GET - Health check"
        }
    }


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5001))
    debug = os.getenv("DEBUG", "False").lower() == "true"
    
    print("🚀 Starting CallBooker Flask Server")
    print(f"📍 Listening on port {port}")
    print(f"🔧 Debug mode: {debug}")
    
    app.run(host="0.0.0.0", port=port, debug=debug)
