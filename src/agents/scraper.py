import os
from typing import List, Dict, Any
from apify_client import ApifyClient
from dotenv import load_dotenv
import json

load_dotenv()

class ScraperAgent:
    """
    Agent 01: The Scraper
    Pulls viral posts from competitor Instagram accounts using Apify.
    """
    def __init__(self):
        self.token = os.getenv("APIFY_TOKEN")
        if not self.token:
            raise ValueError("APIFY_TOKEN is not set in the .env file.")
        self.client = ApifyClient(self.token)
        # Using a reliable third-party Instagram scraper on Apify
        self.actor_id = "apify/instagram-scraper"

    def scrape_topics(self, platform: str, topics: List[str], max_posts_per_topic: int = 15) -> List[Dict[str, Any]]:
        """
        Scrapes the latest posts from given topics/hashtags based on the platform.
        """
        print(f"\n[Agent 01] Launching {platform.capitalize()} Scraper for topics: {', '.join(topics)}")
        
        # Adding target keywords from the PDF this is for the search part of the scraper
        target_keywords = topics
        print(f"[Agent 01] Focusing on hashtags/keywords: {', '.join(target_keywords)}")
        
        if platform.lower() == "linkedin":
            # LinkedIn scrape by topic is complex with Harvest API, falling back to basic search or a dummy logic
            # For now, if someone forces linkedin, we'll just try to use keywords as search terms
            self.actor_id = "harvestapi/linkedin-search-posts"
            run_input = {
                "keywords": topics,
                "count": max_posts_per_topic
            }
        elif platform.lower() == "tiktok":
            self.actor_id = "clockworks/tiktok-scraper" # Popular TikTok scraper
            run_input = {
                "hashtags": topics,
                "maxResults": max_posts_per_topic * len(topics)
            }
        else:
            self.actor_id = "apify/instagram-scraper"
            run_input = {
                "search": topics,
                "searchType": "hashtag",
                "searchLimit": len(topics),
                "resultsType": "posts",
                "resultsLimit": max_posts_per_topic * len(topics)
            }

        try:
            print("[Agent 01] Calling Apify API. This may take 1-2 minutes...")
            # Run the Actor and wait for it to finish
            run = self.client.actor(self.actor_id).call(run_input=run_input)
            
            print(f"[Agent 01] Scraping complete. Processing dataset {run['defaultDatasetId']}...")
            
            from datetime import datetime, timedelta
            seven_days_ago = datetime.utcnow() - timedelta(days=7)
            
            # Fetch results from the dataset
            extracted_posts = []
            for item in self.client.dataset(run["defaultDatasetId"]).iterate_items():
                
                # Filter for last 7 days only (PDF Rule)
                try:
                    time_str = item.get("timestamp", "").replace("Z", "")
                    post_date = datetime.fromisoformat(time_str) if time_str else datetime.utcnow()
                except Exception:
                    post_date = datetime.utcnow()
                    
                if post_date < seven_days_ago:
                    continue

                # Collect specific data points required by PDF (Adapted for LinkedIn Sample)
                if platform.lower() == "linkedin":
                    engagement = item.get("engagement", {})
                    likes = engagement.get("likes") or item.get("likesCount", 0)
                    comments = engagement.get("comments") or item.get("commentsCount", 0)
                    reposts = engagement.get("shares") or item.get("repostsCount", 0)
                    views = item.get("videoViewCount") or item.get("playCount") or item.get("viewsCount") or 0
                    
                    caption = item.get("content") or item.get("text") or item.get("caption", "")
                    url = item.get("linkedinUrl") or item.get("url") or item.get("postUrl", "")
                    owner = item.get("author", {}).get("publicIdentifier") or item.get("ownerUsername", "")
                    
                    # Engagement Score: (likes + comments*2 + shares*3)
                    er = (likes + (comments * 2) + (reposts * 3))
                else:
                    likes = item.get("likesCount", 0)
                    comments = item.get("commentsCount", 0)
                    views = item.get("videoViewCount") or item.get("playCount") or 0
                    reposts = 0 # Not common on IG reels
                    caption = item.get("caption", item.get("text", ""))
                    url = item.get("url", item.get("shortCode", ""))
                    owner = item.get("ownerUsername", "")
                    er = (likes + comments) / views if views > 0 else 0
                
                post = {
                    "url": url,
                    "caption": caption,
                    "commentsCount": comments,
                    "likesCount": likes,
                    "videoViewCount": views,
                    "engagement_rate": er,
                    "timestamp": item.get("timestamp", item.get("postedAt", {}).get("date", "")),
                    "ownerUsername": owner,
                    "platform": platform.capitalize(),
                    "content_format": "Post" if platform.lower() == "linkedin" else ("Reel" if views > 0 else "Image"),
                    # PDF Rule: ER > 5% OR Views > 100K = VIRALtag 
                    # For LinkedIn text posts, we also flag if absolute engagement > 500
                    "tags": ["VIRAL"] if (er > 0.05 and views > 0) or views > 100000 or (platform.lower() == "linkedin" and er > 500) else []
                }
                extracted_posts.append(post)
            
            # Sort output as a table sorted by (views or engagement), highest first
            if platform.lower() == "linkedin":
                extracted_posts.sort(key=lambda x: x["engagement_rate"], reverse=True)
            else:
                extracted_posts.sort(key=lambda x: x["videoViewCount"], reverse=True)
            
            print(f"[Agent 01] Successfully extracted {len(extracted_posts)} posts from the last 7 days.")
            return extracted_posts

        except Exception as e:
            print(f"[Agent 01] Error during scraping: {str(e)}")
            raise

    def save_to_file(self, data: List[Dict[str, Any]], platform: str, filename: str = "raw_data.json"):
        """Helper function to save scraped data locally."""
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        output_dir = os.path.join(project_root, "data", platform.lower())
        os.makedirs(output_dir, exist_ok=True)
        
        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        print(f"[Agent 01] Saved raw data to {filepath}")
        return filepath
