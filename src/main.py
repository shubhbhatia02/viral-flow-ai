import os
import argparse
from dotenv import load_dotenv

# Import the 4 Agents
from agents.scraper import ScraperAgent
from agents.validator import ValidatorAgent
from agents.writer import VoiceWriterAgent
from agents.hooks import HookGeneratorAgent

load_dotenv()

def main():
    parser = argparse.ArgumentParser(description="ViralFlow AI: 4-Agent Content Pipeline")
    parser.add_argument("--platform", type=str, help="linkedin or instagram", default="linkedin")
    parser.add_argument("--skip_scrape", action="store_true", help="Skip Agent 01 and use existing raw data")
    parser.add_argument("--topic", type=str, help="Generate for a single topic (skips validator)", default=None)
    parser.add_argument("--count", type=int, help="Number of topics to generate (default 5)", default=5)
    args = parser.parse_args()

    print("=== Launching ViralFlow AI Pipeline ===")
    
    # ---------------------------------------------------------
    # PRE-FLIGHT CHECK (Protect API Credits)
    # ---------------------------------------------------------
    import anthropic
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if not anthropic_key or anthropic_key.startswith("YOUR_"):
        print("[FAIL] Anthropic API key is missing. Please update your .env file.")
        return
        
    print("[Pre-flight] Verifying Anthropic Model Access (preventing credit drain)...")
    try:
        client = anthropic.Anthropic(api_key=anthropic_key)
        client.messages.create(
            max_tokens=1,
            messages=[{"role": "user", "content": "ping"}],
            model=os.getenv("DEFAULT_MODEL", "claude-sonnet-4-6"),
        )
        print("[Pre-flight] API Authentication verified.\n")
    except anthropic.NotFoundError:
        print("\n[CRITICAL ERROR] Anthropic Model 404 Not Found.")
        print("Pipeline terminated BEFORE calling Apify. No credits were spent.\n")
        return
    except Exception as e:
        print(f"\n[CRITICAL ERROR] Anthropic authentication failed: {str(e)}")
        print("Pipeline terminated. No scraping credits were spent.\n")
        return
    
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # ---------------------------------------------------------
    # AGENT 01: SCRAPER
    # ---------------------------------------------------------
    scraper = ScraperAgent()
    raw_data_path = os.path.join(project_root, "data", args.platform.lower(), "raw_data.json")
    
    if not args.skip_scrape and not args.topic:
        topics_str = os.getenv("MACRO_TOPICS", "")
        macro_topics = [t.strip() for t in topics_str.split(",") if t.strip()]
        if not macro_topics:
            print("[FAIL] No topics found in .env file. Add MACRO_TOPICS=tag1,tag2")
            return
        raw_posts = scraper.scrape_topics(args.platform, macro_topics)
        raw_data_path = scraper.save_to_file(raw_posts, args.platform)
    
    # ---------------------------------------------------------
    # AGENT 02: VALIDATOR → Extract Top 5 Topics
    # ---------------------------------------------------------
    validator = ValidatorAgent()
    
    if args.topic:
        # Single topic mode (manual override)
        topics = [args.topic]
        print(f"\n[Manual Mode] Generating content for: {args.topic}")
    else:
        valid_posts = validator.validate_and_score(raw_data_path, args.platform)
        
        # Save the human-readable report for reference
        validation_report = validator.cluster_topics_with_ai(valid_posts, args.platform)
        validator.save_validation_report(validation_report, args.platform)
        
        # Extract top 5 topics programmatically
        topics = validator.extract_top_topics(valid_posts, args.platform, count=args.count)
        
        if not topics:
            print("[FAIL] Could not extract any topics from the data.")
            return
    
    # ---------------------------------------------------------
    # AGENT 03 & 04: GENERATE CONTENT FOR EACH TOPIC
    # ---------------------------------------------------------
    writer = VoiceWriterAgent()
    hook_gen = HookGeneratorAgent()
    
    # Sample past scripts for voice mapping (Professional English for LinkedIn)
    past_scripts = [
        "Everyone is talking about Claude Code right now. But here's what most people are missing — it's not just for developers. I connected it to my project management workflow last week and it cut my sprint planning time in half. The trick? Treat it like a junior engineer, not a chatbot. Give it context, constraints, and a clear deliverable. Comment 'WORKFLOW' and I'll share my exact setup.",
        "Stop writing boilerplate code manually. Seriously. I tested 4 different AI coding tools over the past month and one clear winner emerged. It didn't just autocomplete — it understood the architecture. It reasoned about edge cases I hadn't even considered. The future of software engineering isn't about writing more code. It's about writing better prompts. Drop a comment if you want the breakdown."
    ]
    
    # Analyze voice blueprint once (reused for all posts)
    blueprint = writer.analyze_voice(past_scripts)
    
    # Output directory setup
    output_dir = os.path.join(project_root, "outputs", args.platform.lower())
    os.makedirs(output_dir, exist_ok=True)
    
    master_output = "# ViralFlow AI — Content Batch\n\n"
    master_output += f"**Platform:** {args.platform.capitalize()}\n"
    master_output += f"**Topics Generated:** {len(topics)}\n\n---\n\n"
    
    for i, topic in enumerate(topics, 1):
        print(f"\n{'='*60}")
        print(f"[Topic {i}/{len(topics)}] {topic}")
        print(f"{'='*60}")
        
        # Generate 5 hooks for this topic
        hooks = hook_gen.generate_hooks(topic, args.platform)
        
        # Generate the content based on platform
        if args.platform.lower() in ["tiktok", "instagram"]:
            content = writer.generate_production_card(topic, args.platform)
            content_type = "Production Card"
        else:
            content = writer.write_script(topic, blueprint, args.platform)
            content_type = "Post"
        
        # Save individual post file (ready to copy-paste)
        topic_slug = topic.lower().replace(" ", "_")[:40]
        post_dir = os.path.join(output_dir, "posts")
        os.makedirs(post_dir, exist_ok=True)
        
        post_path = os.path.join(post_dir, f"topic_{i}_{topic_slug}.txt")
        with open(post_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # Add to master file
        master_output += f"## Topic {i}: {topic}\n\n"
        master_output += f"### 5 Hooks\n{hooks}\n\n"
        master_output += f"### {content_type}\n{content}\n\n"
        master_output += "---\n\n"
        
        print(f"[Output] Topic {i} saved to {post_path}")
    
    # Save master file
    master_path = os.path.join(output_dir, "final_content.md")
    with open(master_path, 'w', encoding='utf-8') as f:
        f.write(master_output)
    
    print(f"\n{'='*60}")
    print(f"[SUCCESS] Pipeline complete!")
    print(f"  Topics generated: {len(topics)}")
    print(f"  Individual posts: {os.path.join(output_dir, 'posts')}")
    print(f"  Master file:      {master_path}")
    print(f"{'='*60}")
    print(f"\nEach topic has 5 hooks + 1 post. Pick your favorite hook, pair it with the post, and ship it!")

if __name__ == "__main__":
    main()
