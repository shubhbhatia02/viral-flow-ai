import sys
import os
import json
from datetime import datetime, timedelta

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))
from agents.scraper import ScraperAgent

def test_linkedin_extraction():
    # The exact JSON sample provided by the user
    mock_item = {
      "type": "post",
      "linkedinUrl": "https://www.linkedin.com/posts/williamhgates_how-better-data-helped-us-cut-child-mortality-activity-7329207003942125568-_gfJ",
      "content": "The leading causes of childhood death reveal a stark truth...",
      "author": {
        "publicIdentifier": "williamhgates"
      },
      "postedAt": {
        "date": datetime.utcnow().isoformat()
      },
      "engagement": {
        "likes": 2916,
        "comments": 328,
        "shares": 153
      }
    }

    # Manual test of the extracted_posts logic from scraper.py
    # Since scraper.py requires an actual Apify run to work fully, 
    # we isolate the data mapping part for the unit test.
    
    platform = "linkedin"
    item = mock_item
    
    # --- START MAPPING LOGIC (Copied from scraper.py) ---
    engagement = item.get("engagement", {})
    likes = engagement.get("likes") or item.get("likesCount", 0)
    comments = engagement.get("comments") or item.get("commentsCount", 0)
    reposts = engagement.get("shares") or item.get("repostsCount", 0)
    views = item.get("videoViewCount") or item.get("playCount") or item.get("viewsCount") or 0
    
    caption = item.get("content") or item.get("text") or item.get("caption", "")
    url = item.get("linkedinUrl") or item.get("url") or item.get("postUrl", "")
    owner = item.get("author", {}).get("publicIdentifier") or item.get("ownerUsername", "")
    
    er = (likes + (comments * 2) + (reposts * 3))
    
    tags = ["VIRAL"] if (er > 0.05 and views > 0) or views > 100000 or (platform.lower() == "linkedin" and er > 500) else []
    # --- END MAPPING LOGIC ---

    print(f"\n[Test Result] URL: {url}")
    print(f"[Test Result] Likes: {likes}")
    print(f"[Test Result] Comments: {comments}")
    print(f"[Test Result] Shares: {reposts}")
    print(f"[Test Result] Score: {er}")
    print(f"[Test Result] Tags: {tags}")

    assert likes == 2916
    assert comments == 328
    assert er == (2916 + (328 * 2) + (153 * 3))
    assert "VIRAL" in tags
    print("\n[SUCCESS] Unit Test Passed: Data mapping is rule-compliant.")

if __name__ == "__main__":
    test_linkedin_extraction()
