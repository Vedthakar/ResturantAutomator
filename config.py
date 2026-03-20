import os
from typing import Dict, Any
from dataclasses import dataclass
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@dataclass
class TwilioConfig:
    """Twilio configuration"""
    account_sid: str = os.getenv("TWILIO_ACCOUNT_SID", "")
    auth_token: str = os.getenv("TWILIO_AUTH_TOKEN", "")
    phone_number: str = os.getenv("TWILIO_PHONE_NUMBER", "")
    
    def is_valid(self) -> bool:
        return all([self.account_sid, self.auth_token, self.phone_number])


@dataclass
class RetellConfig:
    """RETELL API configuration (commented out - using Gemini instead)"""
    # api_key: str = os.getenv("RETELL_API_KEY", "")
    # agent_id: str = os.getenv("RETELL_AGENT_ID", "")
    # api_base: str = "https://api.retellai.com/v2"

    # def is_valid(self) -> bool:
    #     return all([self.api_key, self.agent_id])


@dataclass
class GeminiConfig:
    """Gemini API configuration"""
    api_key: str = os.getenv("GEMINI_API_KEY", "")
    model: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

    def is_valid(self) -> bool:
        return bool(self.api_key)


@dataclass
class ElevenLabsConfig:
    """Eleven Labs configuration"""
    api_key: str = os.getenv("ELEVENLABS_API_KEY", "")
    voice_id: str = os.getenv("ELEVENLABS_VOICE_ID", "")
    api_base: str = "https://api.elevenlabs.io/v1"
    
    def is_valid(self) -> bool:
        return all([self.api_key, self.voice_id])


@dataclass
class CalComConfig:
    """Cal.com configuration"""
    api_key: str = os.getenv("CALCOM_API_KEY", "")
    api_base: str = os.getenv("CALCOM_API_URL", "https://api.cal.com/v1")
    
    def is_valid(self) -> bool:
        return bool(self.api_key)


@dataclass
class AgentConfig:
    """Agent configuration"""
    name: str = os.getenv("AGENT_NAME", "CallBooker")
    timezone: str = os.getenv("TIMEZONE", "America/New_York")
    expected_caller_number: str = os.getenv("EXPECTED_CALLER_NUMBER", "")
    port: int = int(os.getenv("PORT", 5000))
    debug: bool = os.getenv("DEBUG", "False").lower() == "true"


class Config:
    """Main configuration class"""
    
    twilio: TwilioConfig = TwilioConfig()
    # retell: RetellConfig = RetellConfig()  # Commented out - using Gemini
    gemini: GeminiConfig = GeminiConfig()
    elevenlabs: ElevenLabsConfig = ElevenLabsConfig()
    calcom: CalComConfig = CalComConfig()
    agent: AgentConfig = AgentConfig()
    
    @classmethod
    def validate_all(cls) -> tuple[bool, list[str]]:
        """Validate all configurations"""
        errors = []
        
        if not cls.twilio.is_valid():
            errors.append("❌ Twilio configuration incomplete")
        # if not cls.retell.is_valid():
        #     errors.append("❌ RETELL configuration incomplete")
        if not cls.gemini.is_valid():
            errors.append("❌ Gemini configuration incomplete")
        if not cls.elevenlabs.is_valid():
            errors.append("❌ Eleven Labs configuration incomplete")
        if not cls.calcom.is_valid():
            errors.append("❌ Cal.com configuration incomplete")
        
        return len(errors) == 0, errors
    
    @classmethod
    def print_status(cls):
        """Print configuration status"""
        print("\n📋 Configuration Status:")
        print("=" * 50)
        print(f"✓ Twilio: {'✅' if cls.twilio.is_valid() else '❌'}")
        # print(f"✓ RETELL: {'✅' if cls.retell.is_valid() else '❌'}")
        print(f"✓ Gemini: {'✅' if cls.gemini.is_valid() else '❌'}")
        print(f"✓ Eleven Labs: {'✅' if cls.elevenlabs.is_valid() else '❌'}")
        print(f"✓ Cal.com: {'✅' if cls.calcom.is_valid() else '❌'}")
        print("=" * 50)


if __name__ == "__main__":
    Config.print_status()
    is_valid, errors = Config.validate_all()
    
    if not is_valid:
        print("\n⚠️  Configuration Issues:")
        for error in errors:
            print(f"   {error}")
    else:
        print("\n✅ All configurations are valid!")
