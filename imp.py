import re
import json
import uuid
from groq import Groq

GROQ_API_KEY = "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"
MODEL = "llama-3.1-8b-instant"
client = Groq(api_key=GROQ_API_KEY)


class TikTokAPIError(Exception):
    def __init__(self, code, message):
        self.code = code
        self.message = message


class MockTikTokAdsAPI:

    def exchange_oauth_code(self, cid, secret, code):
        if cid != "valid_client":
            raise TikTokAPIError("INVALID_CLIENT", "Invalid client_id")
        if secret != "valid_secret":
            raise TikTokAPIError("INVALID_SECRET", "Invalid client_secret")
        if code != "auth_code_123":
            raise TikTokAPIError("INVALID_CODE", "Invalid auth code")
        return {"access_token": "access_token_abc"}

    def validate_music_id(self, token, music_id):
        if token != "access_token_abc":
            raise TikTokAPIError("INVALID_TOKEN", "Expired token")
        if not music_id:
            raise TikTokAPIError("INVALID_MUSIC", "Missing music id")

    def upload_music(self, token):
        return f"music_{uuid.uuid4().hex[:6]}"

    def submit_ad(self, token, payload):
        if token != "access_token_abc":
            raise TikTokAPIError("INVALID_TOKEN", "Expired token")
        return {"ad_id": f"ad_{uuid.uuid4().hex[:8]}"}

class TikTokAdAgent:

    def __init__(self):
        self.api = MockTikTokAdsAPI()
        self.access_token = None

    def authenticate(self):
        cid = input("Client ID: ")
        secret = input("Client Secret: ")
        code = input("Auth Code: ")

        try:
            self.access_token = self.api.exchange_oauth_code(cid, secret, code)["access_token"]
            print(" OAuth success\n")
            return True
        except TikTokAPIError as e:
            print("NO", e.message)
            return False

    # ---------- FIELD EXTRACTION ----------

    def extract(self, text):

        campaign = re.search(r"campaign name is ([\w\s]+)", text, re.I)
        adtext = re.search(r"ad text is ([\w\s]+)", text, re.I)
        cta = re.search(r"cta ([\w\s]+)", text, re.I)
        music = re.search(r"id ([\w\d]+)", text, re.I)

        objective = "Traffic" if "traffic" in text.lower() else "Conversions"

        return {
            "campaign_name": campaign.group(1).strip() if campaign else None,
            "objective": objective,
            "ad_text": adtext.group(1).strip() if adtext else None,
            "cta": cta.group(1).strip() if cta else None,
            "music_option": "existing" if "existing music" in text.lower() else "none",
            "music_id": music.group(1) if music else None
        }

    # ---------- VALIDATION ----------

    def validate(self, data):

        for k, v in data.items():
            if k != "music_id" and v is None:
                raise ValueError(f"Missing {k}")

        if data["music_option"] == "existing":
            self.api.validate_music_id(self.access_token, data["music_id"])

        if data["music_option"] == "none" and data["objective"] == "Conversions":
            raise ValueError("Music required for Conversions")

        return data

    # ---------- SUBMIT ----------

    def submit(self, data):

        payload = {
            "campaign_name": data["campaign_name"],
            "objective": data["objective"],
            "creative": {
                "text": data["ad_text"],
                "cta": data["cta"],
                "music_id": data["music_id"]
            }
        }

        print("\nFinal Payload:")
        print(json.dumps(payload, indent=2))

        if input("Submit? (y/n): ") != "y":
            return

        res = self.api.submit_ad(self.access_token, payload)
        print("Ad Created:", res["ad_id"])

# ---------------- MAIN ----------------

if __name__ == "__main__":

    agent = TikTokAdAgent()

    if not agent.authenticate():
        exit()

    print("Describe your TikTok ad:")
    user_input = input("You: ")

    data = agent.extract(user_input)
    data = agent.validate(data)
    agent.submit(data)
