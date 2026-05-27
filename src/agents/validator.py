import os
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any
import anthropic
from dotenv import load_dotenv

load_dotenv()

class ValidatorAgent:
    """
    Agent 02: The Validator
    Calculates engagement rates and uses Claude to cluster topics.
    """
    def __init__(self):
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY is not set in the .env file.")
        
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model_name = os.getenv("DEFAULT_MODEL", "claude-sonnet-4-6")

    def validate_and_score(self, raw_data_path: str, platform: str) -> List[Dict[str, Any]]:
        """Reads raw scraped data and applies the scoring algorithm."""
        print(f"\n[Agent 02] Loading raw data from {raw_data_path}...")
        
        if not os.path.exists(raw_data_path):
            raise FileNotFoundError(f"Could not find raw data at {raw_data_path}")
            
        with open(raw_data_path, 'r', encoding='utf-8') as f:
            posts = json.load(f)
            
        print(f"[Agent 02] Processing {len(posts)} posts...")
        
        valid_posts = []
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        for post in posts:
            views = post.get("videoViewCount") or post.get("playCount") or post.get("viewsCount") or 0
            likes = post.get("likesCount", 0)
            comments = post.get("commentsCount", 0)
            
            try:
                time_str = post.get("timestamp", "").replace("Z", "")
                post_date = datetime.fromisoformat(time_str) if time_str else datetime.utcnow()
            except Exception:
                post_date = datetime.utcnow()
                
            if post_date < thirty_days_ago:
                continue
                
            if platform.lower() == "linkedin":
                er = post.get("engagement_rate", 0)
                # Normalize LinkedIn engagement (assuming 1K is top tier)
                er_score = min((er / 1000) * 100, 100) * 0.70
                comment_score = min((comments / 100) * 100, 100) * 0.30
                post["final_score"] = er_score + comment_score
            else:
                er = (likes + comments) / views if views > 0 else 0
                if er < 0.02 and views < 50000: 
                    continue
                
                view_score = min((views / 1000000) * 100, 100) * 0.40
                er_score = min((er / 0.10) * 100, 100) * 0.35 
                comment_score = min((comments / 5000) * 100, 100) * 0.25 
                post["final_score"] = view_score + er_score + comment_score
            
            valid_posts.append(post)
            
        valid_posts.sort(key=lambda x: x.get("final_score", 0), reverse=True)
        print(f"[Agent 02] Filtering complete. {len(valid_posts)} high-performing posts remained.")
        return valid_posts

    def cluster_topics_with_ai(self, posts: List[Dict[str, Any]], platform: str) -> str:
        """Passes the top posts to Claude to cluster them by topic and find the winner."""
        print("[Agent 02] Asking Claude to cluster topics and find the winner...")
        
        if not posts:
            return "No valid posts found to analyze."
            
        # Take the top 30 posts max
        top_posts = posts[:30]
        
        post_summaries = []
        for p in top_posts:
            is_v = "[VIRAL]" if p.get('is_viral') else ""
            summary = f"Views: {p.get('videoViewCount') or p.get('playCount', 0)} | ER: {p.get('engagement_rate', 0):.2%} | Score: {p.get('final_score',0):.1f} {is_v}\nCaption: {p.get('caption', '')[:200]}...\n---"
            post_summaries.append(summary)
            
        prompt = f"""
        Act as an expert social media strategist. 
        I am giving you the top-performing content from my competitors this month.

        POST DATA:
        {chr(10).join(post_summaries)}

        YOUR TASK:
        1. TOPIC CLUSTERING: Group these posts by topic. Label each cluster clearly, for example:
           "Claude Code tutorials", "AI automation income",
           "Agent setup walkthroughs", "AI vs traditional tools"

        2. RANKING OUTPUT — Always show me:
           1. Top 5 topics ranked by average views this week
           2. Top 3 content formats getting the most shares
           3. One recommended topic for my next {platform} post — with the reason why
           4. Any topic appearing 3 or more times in top results — flag as repeat viral signal
           5. Any format in the top 10 last week AND this week — flag as sustained trend
        
        OUTPUT FORMAT:
        - Clean table for topic rankings
        - One-line recommendation at the top in bold
        - Keep it specific — give numbers, not vague advice
        """
        
        message = self.client.messages.create(
            model=self.model_name,
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )
        return message.content[0].text

    def extract_top_topics(self, posts: List[Dict[str, Any]], platform: str, count: int = 5) -> List[str]:
        """
        Uses Claude to extract the top N viral topics as a clean list.
        This powers the automated pipeline — no human review needed.
        """
        print(f"[Agent 02] Extracting top {count} viral topics from scraped data...")
        
        if not posts:
            return []
            
        top_posts = posts[:30]
        
        post_summaries = []
        for p in top_posts:
            er = p.get('engagement_rate', 0)
            score = p.get('final_score', 0)
            caption = p.get('caption', '')[:250]
            post_summaries.append(f"Score: {score:.1f} | Engagement: {er} | Caption: {caption}")
        
        prompt = f"""
        Analyze these top-performing {platform} posts from my competitors:

        {chr(10).join(post_summaries)}

        Extract exactly {count} distinct viral topic ideas that I could write about.
        
        Rules:
        - Each topic should be specific and actionable (e.g., "How Claude Code replaces junior developers" NOT "AI tools")
        - Rank them by viral potential (highest engagement signals first)
        - Topics should be DIFFERENT from each other — no overlap
        - Each topic should be 5-10 words maximum
        
        OUTPUT FORMAT:
        Return ONLY a JSON array of strings. No explanation, no markdown, no numbering.
        Example: ["Topic one here", "Topic two here", "Topic three here"]
        """
        
        message = self.client.messages.create(
            model=self.model_name,
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}]
        )
        
        raw = message.content[0].text.strip()
        
        # Parse the JSON array from Claude's response
        try:
            topics = json.loads(raw)
            if isinstance(topics, list):
                print(f"[Agent 02] Extracted {len(topics)} topics: {topics}")
                return topics[:count]
        except json.JSONDecodeError:
            pass
        
        # Fallback: try to extract from markdown-wrapped JSON
        import re
        match = re.search(r'\[.*?\]', raw, re.DOTALL)
        if match:
            try:
                topics = json.loads(match.group())
                print(f"[Agent 02] Extracted {len(topics)} topics: {topics}")
                return topics[:count]
            except json.JSONDecodeError:
                pass
        
        # Last resort: split by newlines
        lines = [line.strip().strip('-').strip('*').strip('"').strip() for line in raw.split('\n') if line.strip()]
        print(f"[Agent 02] Fallback extraction: {lines[:count]}")
        return lines[:count]

    def save_validation_report(self, ai_report: str, platform: str, filename: str = "validation_report.md"):
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        output_dir = os.path.join(project_root, "outputs", platform.lower())
        os.makedirs(output_dir, exist_ok=True)
        
        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(ai_report)
            
        print(f"[Agent 02] Validation report saved to {filepath}")
        return filepath

