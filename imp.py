import json
import uuid
from groq import Groq

# ----------------- GROQ SETUP -----------------
GROQ_API_KEY = "API_KEY"
client = Groq(api_key=GROQ_API_KEY)

# ---------------- MOCK TikTok Ads API ----------------
class TikTokAPIError(Exception):
    def __init__(self, code, message):
        self.code = code
        self.message = message

class MockTikTokAdsAPI:
    """Simulates TikTok Ads API for OAuth, Music validation, upload, and Ad submission"""
    def exchange_oauth_code(self, cid, secret, code):
        if cid != "valid_client":
            raise TikTokAPIError("INVALID_CLIENT", "Invalid Client ID.")
        if secret != "valid_secret":
            raise TikTokAPIError("INVALID_SECRET", "Invalid Client Secret.")
        if code != "auth_code_123":
            raise TikTokAPIError("INVALID_CODE", "Invalid Auth Code.")
        return {"access_token": "access_token_abc"}

    def validate_music_id(self, token, music_id):
        if token != "access_token_abc":
            raise TikTokAPIError("INVALID_TOKEN", "Access token expired or revoked.")
        if music_id == "bad_music":
            raise TikTokAPIError("INVALID_MUSIC", "Music ID is invalid.")
        return True

    def upload_music(self, token):
        if token != "access_token_abc":
            raise TikTokAPIError("INVALID_TOKEN", "Access token expired or revoked.")
        return f"music_{uuid.uuid4().hex[:6]}"

    def submit_ad(self, token, payload):
        if token != "access_token_abc":
            raise TikTokAPIError("INVALID_TOKEN", "Access token expired or revoked.")
        if payload["campaign_name"].lower().startswith("geo"):
            raise TikTokAPIError("GEO_BLOCK", "Campaign blocked in your region (403).")
        return {"ad_id": f"ad_{uuid.uuid4().hex[:8]}"}

# ---------------- TikTok Ad Agent with GROQ ----------------
class TikTokAdAgent:
    def __init__(self):
        self.api = MockTikTokAdsAPI()
        self.access_token = None
        self.conversation_log = []
        self.reasoning_log = []

    # ---------- AUTHENTICATION ----------
    def authenticate(self):
        print(" Welcome! Let's authenticate your TikTok Ads account.")
        cid = input("Client ID: ").strip()
        secret = input("Client Secret: ").strip()
        code = input("Auth Code: ").strip()

        try:
            res = self.api.exchange_oauth_code(cid, secret, code)
            self.access_token = res["access_token"]
            self._log_agent("OAuth success! Access token obtained.")
            return True
        except TikTokAPIError as e:
            self._log_agent(f"Authentication failed: {e.message}")
            self._log_agent("Suggested action: Check your client ID, client secret, or auth code and retry.")
            return False

    # ---------- FIELD EXTRACTION VIA GROQ ----------
    def extract_fields(self, user_text):
        SYSTEM_PROMPT = """
        You are a JSON generator.

        Return ONLY a valid JSON object.
        No explanations.
        No markdown.
        No extra text.

        Extract these fields from the user message:

        campaign_name (string)
        objective ("Traffic" or "Conversions")
        ad_text (string)
        cta (string)
        music_option ("existing" | "upload" | "none")
        music_id (string or null)

        Rules:
        - If user says upload music -> music_option="upload"
        - If user says existing music -> music_option="existing"
        - If user says no music -> music_option="none"
        - If objective is Conversions and music_option is none, still output it (validation handled later).

        Return JSON only.
        """

        self.conversation_log.append({"user": user_text})

        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_text},
            ],
            temperature=0.0,
            max_tokens=300
        )
        raw = response.choices[0].message.content
        try:
            data = json.loads(raw)
            self.reasoning_log.append({"reason": "Extracted fields via GROQ successfully."})
            return data
        except Exception:
            self._log_agent("Failed to parse GROQ response. Fallback to manual input.")
            return self.manual_input()

    # ---------- MANUAL INPUT FALLBACK ----------
    def manual_input(self):
        self._log_agent("Starting step-by-step manual input.")
        # Campaign Name
        while True:
            campaign_name = input(" Campaign Name (min 3 chars): ").strip()
            if len(campaign_name) >= 3:
                break
            self._log_agent("Campaign name too short.")
        # Objective
        while True:
            objective = input(" Objective (Traffic / Conversions): ").strip().capitalize()
            if objective in ["Traffic", "Conversions"]:
                break
            self._log_agent("Invalid objective. Must be 'Traffic' or 'Conversions'.")
        # Ad Text
        while True:
            ad_text = input(" Ad Text (max 100 chars): ").strip()
            if 0 < len(ad_text) <= 100:
                break
            self._log_agent("Ad text invalid length.")
        # CTA
        while True:
            cta = input(" CTA Text: ").strip()
            if cta:
                break
            self._log_agent("CTA cannot be empty.")
        # Music Option
        while True:
            music_option = input(" Music Option (existing/upload/none): ").strip().lower()
            if music_option in ["existing", "upload", "none"]:
                if music_option == "none" and objective == "Conversions":
                    self._log_agent("Conversions campaigns require music.")
                    continue
                break
            self._log_agent("Invalid music option.")

        music_id = None
        if music_option == "existing":
            while True:
                music_id = input(" Existing Music ID: ").strip()
                try:
                    self.api.validate_music_id(self.access_token, music_id)
                    break
                except TikTokAPIError as e:
                    self._log_agent(f"Music validation failed: {e.message}")
                    retry = input("Enter new ID or type 'upload': ").strip().lower()
                    if retry == "upload":
                        music_option = "upload"
                        break
        if music_option == "upload":
            music_id = self.api.upload_music(self.access_token)
            self._log_agent(f"Uploaded new music. ID: {music_id}")

        return {
            "campaign_name": campaign_name,
            "objective": objective,
            "ad_text": ad_text,
            "cta": cta,
            "music_option": music_option,
            "music_id": music_id
        }

    # ---------- MUSIC LOGIC ----------
    def handle_music(self, ad_data):
        music_option = ad_data.get("music_option")
        music_id = ad_data.get("music_id")
        objective = ad_data.get("objective")

        # Music missing for Conversions
        if music_option == "missing" and objective == "Conversions":
            self._log_agent("Conversions campaign requires music. Switching to upload.")
            music_option = "upload"

        if music_option == "existing" and music_id:
            try:
                self.api.validate_music_id(self.access_token, music_id)
                self._log_agent(f"Existing music '{music_id}' validated.")
            except TikTokAPIError as e:
                self._log_agent(f"Music validation failed: {e.message}. Uploading new music.")
                music_option = "upload"

        if music_option == "upload":
            music_id = self.api.upload_music(self.access_token)
            self._log_agent(f"Uploaded new music. ID: {music_id}")

        ad_data["music_option"] = music_option
        ad_data["music_id"] = music_id
        return ad_data

    # ---------- SUBMIT AD ----------
    def submit_ad(self, ad_data):
        payload = {
            "campaign_name": ad_data["campaign_name"],
            "objective": ad_data["objective"],
            "creative": {
                "text": ad_data["ad_text"],
                "cta": ad_data["cta"],
                "music_id": ad_data["music_id"]
            }
        }

        print("\n Final Structured Payload:")
        print(json.dumps(payload, indent=2))
        confirm = input(" Submit ad? (y/n): ").strip().lower()
        if confirm != "y":
            self._log_agent("Submission cancelled by user.")
            return

        try:
            res = self.api.submit_ad(self.access_token, payload)
            self._log_agent(f"Ad submitted successfully! Ad ID: {res['ad_id']}")
        except TikTokAPIError as e:
            self._log_agent(f"Submission failed: {e.message}")
            if e.code == "INVALID_TOKEN":
                self._log_agent("Access token expired/revoked. Re-authenticate.")
            elif e.code == "GEO_BLOCK":
                self._log_agent("Campaign geo-restricted. Change campaign details.")
            elif e.code == "INVALID_MUSIC":
                self._log_agent("Music ID invalid. Provide valid music or upload new.")

    # ---------- UTILS ----------
    def _log_agent(self, msg):
        print(f" {msg}")
        self.reasoning_log.append({"agent": msg})

# ---------------- MAIN ----------------
if __name__ == "__main__":
    agent = TikTokAdAgent()
    if not agent.authenticate():
        exit()
    user_text = input(" Describe your TikTok ad in a sentence: ").strip()
    ad_data = agent.extract_fields(user_text)
    ad_data = agent.handle_music(ad_data)
    agent.submit_ad(ad_data)

    # Optional: Show logs
    print("\n--- Conversation Log ---")
    print(json.dumps(agent.conversation_log, indent=2))
    print("\n--- Internal Reasoning Log ---")
    print(json.dumps(agent.reasoning_log, indent=2))
