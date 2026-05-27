import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

class HookGeneratorAgent:
    """
    Agent 04: The Hook Generator
    Produces 5 high-impact hooks using the rules from the PDF via Claude.
    """
    def __init__(self):
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY is not set in the .env file.")
        
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model_name = os.getenv("DEFAULT_MODEL", "claude-sonnet-4-6")

    def generate_hooks(self, topic: str, platform: str) -> str:
        """Generates 5 psychology-backed hooks for the winner topic."""
        print(f"[Agent 04] Generating 5 hook variations for topic: {topic} on {platform}...")
        
        if platform.lower() == "linkedin":
            platform_instruction = """Format these specifically for LinkedIn text posts.
        - Maximum 2 short sentences per hook.
        - Professional but bold tone — think thought leader, not influencer.
        - Clean English, zero slang. Every word should earn its place."""
        else:
            platform_instruction = "Format these as spoken hooks for a video reel. Punchy and fast-paced."

        prompt = f"""
        Act as a viral content strategist specializing in LinkedIn growth. 
        Generate 5 high-impact opening hooks for this topic: "{topic}".
        {platform_instruction}
        
        Use these 5 patterns from my viral framework:
        1. THE NEGATIVE HOOK (e.g., "Stop doing X if you want Y")
        2. THE OUTCOME HOOK (e.g., "How I achieved X in only Y days")
        3. THE CONTRAST HOOK (e.g., "Everyone thinks X, but the truth is Y")
        4. THE 'SECRET' HOOK (e.g., "This overlooked tool is changing how we do X")
        5. THE QUESTION HOOK (e.g., "Why is no one talking about X?")

        Rules:
        - Keep them under 15 words per hook.
        - Maximize curiosity gap — the reader MUST feel compelled to read further.
        - Tone: Confident, direct, professional. Like a senior engineer sharing hard-won insight.
        - No emojis, no hashtags, no exclamation marks.
        """
        
        message = self.client.messages.create(
            model=self.model_name,
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text
