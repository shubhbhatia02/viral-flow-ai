import os
from typing import List
import anthropic
from dotenv import load_dotenv

load_dotenv()

class VoiceWriterAgent:
    """
    Agent 03: The Voice Writer
    Analyzes past scripts to build a voice blueprint and writes new scripts using Claude.
    """
    def __init__(self):
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY is not set in the .env file.")
        
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model_name = os.getenv("DEFAULT_MODEL", "claude-sonnet-4-6")

    def analyze_voice(self, past_scripts: List[str]) -> str:
        """Step 1: Analyze user's past content to extract tone and structure."""
        print("[Agent 03] Analyzing past scripts to map your voice...")
        
        scripts_text = "\n---\n".join(past_scripts)
        
        prompt = f"""
        Analyze these scripts and create a 'Voice Blueprint' for me. 
        Focus on:
        1. Tone (Confident, conversational, authoritative, witty, data-driven, etc.)
        2. Sentence structure (Short and punchy? Story-driven? Question-based hooks?)
        3. Writing style (Simple English, no jargon? Technical but accessible? First-person narrative?)
        4. Signature patterns (How do they open? How do they close? Any recurring phrases or rhythms?)

        SCRIPTS:
        {scripts_text}
        
        Output ONLY the Voice Blueprint.
        """
        
        message = self.client.messages.create(
            model=self.model_name,
            max_tokens=800,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text

    def write_script(self, topic: str, voice_blueprint: str, platform: str) -> str:
        """Step 2: Generate a single script using the rules and the blueprint via Claude."""
        print(f"[Agent 03] Drafting script for topic: {topic} on {platform}...")
        
        if platform.lower() == "linkedin":
            structure_rule = "- Format: [Hook Line] -> [Blank Line] -> [Story/Insight with Data] -> [Key Takeaway] -> [CTA]"
            target_desc = "LinkedIn text post"
            tone_rule = """- Write in clean, professional English. No slang, no Hinglish, no filler words.
        - Tone: Confident, conversational, and insight-driven. Like you're explaining something complex to a smart friend over coffee.
        - Use short paragraphs (1-2 sentences each) with line breaks between them for LinkedIn readability.
        - Include one specific data point, metric, or concrete example to build credibility.
        - End with a clear CTA that triggers comments (e.g., a question, or "Comment X and I'll send you...")."""
        else:
            structure_rule = "- Format: [BEAT 1] -> [BEAT 2] -> [BEAT 3] -> [CTA]"
            target_desc = "reel script"
            tone_rule = """- Write in natural, energetic spoken English. Keep it punchy and fast-paced. 
        - 2-3 sentences max per beat.
        - CTA is a comment trigger."""
            
        prompt = f"""
        Based on this voice blueprint:
        {voice_blueprint}
        
        Write a new {target_desc} for this topic: "{topic}".
        
        Rules:
        - Match my voice blueprint exactly — same energy, same sentence rhythm, same style.
        {tone_rule}
        - {structure_rule}
        
        Output ONLY the post text. No labels, no metadata, no explanations.
        """
        
        message = self.client.messages.create(
            model=self.model_name,
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text

    def write_batch(self, topic: str, voice_blueprint: str, platform: str, count: int = 5) -> list:
        """Step 3: Generate multiple distinct, production-ready posts in one call."""
        print(f"[Agent 03] Generating {count} production-ready {platform} posts for topic: {topic}...")
        
        if platform.lower() == "linkedin":
            prompt = f"""
            Based on this voice blueprint:
            {voice_blueprint}
            
            Write {count} COMPLETELY DIFFERENT LinkedIn posts about this topic: "{topic}".
            
            Each post MUST:
            - Use a different hook style (Negative, Outcome, Contrast, Secret, or Question)
            - Take a unique angle on the topic (different story, different data, different takeaway)
            - Be written in clean, professional English. No slang, no filler, no emojis
            - Tone: Confident, conversational, insight-driven. Like a senior engineer sharing a lesson learned
            - Use short paragraphs (1-2 sentences) with blank lines between them for LinkedIn readability
            - Include at least one specific data point, metric, or concrete example
            - End with a strong CTA that triggers comments
            - Follow this structure: [Bold Hook] -> [Blank Line] -> [Story/Insight] -> [Key Takeaway] -> [CTA]
            - Be between 150-250 words (the LinkedIn sweet spot for engagement)
            
            CRITICAL FORMATTING RULE:
            - Separate each post with exactly this delimiter on its own line: ===POST===
            - Do NOT number the posts or add any labels
            - Output ONLY the raw post text, ready to copy-paste directly into LinkedIn
            """
        else:
            prompt = f"""
            Based on this voice blueprint:
            {voice_blueprint}
            
            Write {count} COMPLETELY DIFFERENT reel scripts about this topic: "{topic}".
            
            Each script MUST:
            - Use a different hook style
            - Take a unique angle
            - Follow: [BEAT 1] -> [BEAT 2] -> [BEAT 3] -> [CTA]
            - 2-3 sentences max per beat
            
            Separate each script with exactly: ===POST===
            Output ONLY the scripts.
            """
        
        message = self.client.messages.create(
            model=self.model_name,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}]
        )
        
        raw_output = message.content[0].text
        posts = [post.strip() for post in raw_output.split("===POST===") if post.strip()]
        
        print(f"[Agent 03] Successfully generated {len(posts)} unique posts.")
        return posts

    def generate_production_card(self, topic: str, platform: str) -> str:
        """
        Generates a TikTok/IG Production Card — a shot-by-shot filming guide.
        NOT a spoken script. This is a director's sheet: what to film, how to film, what text to overlay.
        """
        print(f"[Agent 03] Creating production card for: {topic} on {platform}...")
        
        prompt = f"""
        You are a TikTok/Instagram Reels director helping a creator film viral short-form content.
        
        The creator wants to post about: "{topic}"
        
        This is NOT a tutorial or talking-head video. The creator performs/shows the content directly 
        (e.g., they drum, they cook, they code on screen, they show a place). 
        There may be NO spoken words at all — just visuals, text overlays, and music.
        
        Generate a PRODUCTION CARD with these exact sections:

        🎬 PRODUCTION CARD: [Title]
        
        CONCEPT: [One sentence describing the video's angle/story]
        
        HOOK (0-1.5s):
        - What appears on screen (text overlay, visual)
        - Why it stops the scroll
        
        SHOT 1 (1.5-5s):
        - Camera angle (close-up, wide, POV, overhead)
        - What's happening on screen
        
        SHOT 2 (5-15s):
        - The main content (the performance, the cooking, the build)
        - Any text overlays during this section
        
        SHOT 3 (15-25s):
        - The climax or payoff moment
        - Slow-mo, transition, or reveal if applicable
        
        CLOSER (25-30s):
        - Final shot or cut to black
        - Closing text overlay
        
        SOUND: [Suggest trending audio style OR "raw audio from the content"]
        
        CAPTION: [Ready-to-paste caption with 3-5 relevant hashtags]
        
        TEXT OVERLAYS: [List every text overlay in order of appearance]
        
        FILMING TIPS:
        - Phone position (vertical, tripod, handheld)
        - Lighting suggestion
        - One specific tip to make this look professional
        
        Rules:
        - The hook text overlay MUST create a curiosity gap or bold claim
        - Total video length: 15-30 seconds (TikTok sweet spot)
        - Assume the creator has only a phone to film with
        - Make it feel raw and authentic, not overproduced
        - The production card should be so detailed that the creator can film it in one take
        """
        
        message = self.client.messages.create(
            model=self.model_name,
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text
