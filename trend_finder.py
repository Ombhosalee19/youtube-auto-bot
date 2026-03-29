"""
trend_finder.py - Finds trending topics for the configured niche
Combines Google Trends + RSS feeds + YouTube trending for maximum freshness.
100% FREE — no paid APIs required.
"""
import sys
import logging
import requests
import feedparser
from datetime import date
import config

logger = logging.getLogger(__name__)

# ── RSS Feeds by Niche ───────────────────────────────────────
NICHE_RSS_FEEDS = {
    "facts": [
        "https://www.livescience.com/feeds/all",
        "https://www.sciencedaily.com/rss/all.xml",
        "https://www.newscientist.com/feed/home/",
        "https://rss.nytimes.com/services/xml/rss/nyt/Science.xml",
        "https://www.nationalgeographic.com/feed",
        "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
    ],
    "tech": [
        "https://feeds.feedburner.com/TechCrunch/",
        "https://www.theverge.com/rss/index.xml",
        "https://feeds.arstechnica.com/arstechnica/index",
        "https://www.wired.com/feed/rss",
    ],
    "motivation": [
        "https://www.success.com/feed/",
        "https://www.lifehack.org/feed",
        "https://feeds.feedburner.com/tinybuddha",
    ],
    "stories": [
        "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
        "https://feeds.bbci.co.uk/news/rss.xml",
    ],
}


def get_google_trends(country: str = None, count: int = 10) -> list[dict]:
    """Fetch trending searches from Google Trends (free, no API key)."""
    country = country or config.TRENDS_COUNTRY
    try:
        from pytrends.request import TrendReq
        pytrends = TrendReq(hl='en-US', tz=330)
        trending_df = pytrends.trending_searches(pn=country.lower())
        topics = trending_df[0].tolist()[:count]
        logger.info(f"✅ Google Trends: {len(topics)} topics fetched")
        return [{"topic": t, "source": "google_trends", "score": count - i} for i, t in enumerate(topics)]
    except Exception as e:
        logger.warning(f"⚠️ Google Trends failed: {e}")
        return []


def get_rss_headlines() -> list[dict]:
    """Fetch latest headlines from niche-specific RSS feeds (free)."""
    headlines = []
    feeds = NICHE_RSS_FEEDS.get(config.CONTENT_NICHE, NICHE_RSS_FEEDS["facts"])
    
    for feed_url in feeds:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:5]:
                topic = entry.title.strip()
                summary = getattr(entry, "summary", "")
                # Clean HTML from summary
                if summary:
                    import re
                    summary = re.sub(r'<[^>]+>', '', summary)[:300]
                
                headlines.append({
                    "topic": topic,
                    "summary": summary,
                    "url": getattr(entry, "link", ""),
                    "source": "rss",
                    "score": 7,
                })
        except Exception as e:
            logger.warning(f"⚠️ RSS feed failed: {feed_url[:40]}... — {e}")
    
    logger.info(f"✅ RSS Headlines: fetched {len(headlines)} items")
    return headlines


def get_youtube_trending_topics() -> list[dict]:
    """Scrape YouTube trending page for hot topics (free, no API key)."""
    topics = []
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        resp = requests.get(
            f"https://www.youtube.com/feed/trending",
            headers=headers,
            timeout=10
        )
        # Extract video titles from the page
        import re
        titles = re.findall(r'"title":\{"runs":\[\{"text":"([^"]+)"\}', resp.text)
        for i, title in enumerate(titles[:8]):
            topics.append({
                "topic": title,
                "source": "youtube_trending",
                "score": 9 - i,
            })
        logger.info(f"✅ YouTube Trending: {len(topics)} topics")
    except Exception as e:
        logger.warning(f"⚠️ YouTube Trending scrape failed: {e}")
    return topics


def score_topics(topics: list[dict]) -> list[dict]:
    """Score topics by viral potential for the configured niche."""
    niche_boosters = {
        "facts": [
            "discover", "found", "reveal", "study", "research", "ancient",
            "new", "first", "record", "mystery", "brain", "body", "space",
            "ocean", "animal", "human", "earth", "science", "million", "billion",
            "secret", "hidden", "unknown", "incredible", "impossible", "rare"
        ],
        "tech": [
            "ai", "robot", "launch", "release", "update", "hack", "cyber",
            "apple", "google", "tesla", "spacex", "chip", "quantum", "future"
        ],
        "motivation": [
            "success", "billionaire", "mindset", "habit", "rich", "power",
            "growth", "discipline", "grind", "hustle", "win", "champion"
        ],
        "stories": [
            "mystery", "disappear", "found", "survive", "escape", "haunted",
            "case", "solved", "unsolved", "creepy", "strange", "bizarre"
        ],
    }
    
    boosters = niche_boosters.get(config.CONTENT_NICHE, niche_boosters["facts"])
    
    for t in topics:
        text = t["topic"].lower()
        keyword_bonus = sum(2 for kw in boosters if kw in text)
        # Bonus for niche keyword match
        niche_match = sum(2 for kw in config.NICHE_KEYWORDS if kw.lower() in text)
        t["score"] = t.get("score", 5) + keyword_bonus + niche_match
    
    # Deduplicate similar topics
    seen = set()
    unique = []
    for t in topics:
        key = t["topic"].lower()[:30]
        if key not in seen:
            seen.add(key)
            unique.append(t)
    
    return sorted(unique, key=lambda x: x["score"], reverse=True)


# ── Fallback Facts Topics (if all sources fail) ─────────────
FALLBACK_FACTS = [
    {"topic": "Mind-Blowing Facts About the Human Brain", "summary": "The brain uses 20% of total body energy despite being only 2% of body weight.", "source": "fallback", "score": 5},
    {"topic": "Incredible Space Facts That Will Shock You", "summary": "A day on Venus is longer than a year on Venus.", "source": "fallback", "score": 5},
    {"topic": "Amazing Ocean Facts Scientists Just Discovered", "summary": "More than 80% of the ocean remains unexplored.", "source": "fallback", "score": 5},
    {"topic": "Psychological Facts About Human Behavior", "summary": "Your brain rewrites memories every time you recall them.", "source": "fallback", "score": 5},
    {"topic": "Ancient History Facts That Will Blow Your Mind", "summary": "Cleopatra lived closer in time to the Moon landing than to the construction of the Great Pyramid.", "source": "fallback", "score": 5},
    {"topic": "Weird Animal Facts You Never Knew", "summary": "Octopuses have three hearts and blue blood.", "source": "fallback", "score": 5},
    {"topic": "Unbelievable Science Facts About Our World", "summary": "Hot water freezes faster than cold water, known as the Mpemba effect.", "source": "fallback", "score": 5},
    {"topic": "Facts About the Universe That Will Change How You Think", "summary": "There are more stars in the universe than grains of sand on Earth.", "source": "fallback", "score": 5},
]

import random

def get_best_trend(dry_run: bool = False) -> dict:
    """Main function: returns the best trending topic for today's video."""
    logger.info(f"🔍 Fetching {config.CONTENT_NICHE} trends for {date.today()}...")

    all_topics = []
    
    # Gather from all free sources
    all_topics.extend(get_google_trends())
    all_topics.extend(get_rss_headlines())
    all_topics.extend(get_youtube_trending_topics())

    if not all_topics:
        logger.warning("⚠️ No trends fetched from any source, using fallback topics.")
        fallback = random.choice(FALLBACK_FACTS)
        logger.info(f"🎲 Fallback: '{fallback['topic']}'")
        return fallback

    scored = score_topics(all_topics)
    
    # Pick from top 3 randomly for variety (not always #1)
    top_picks = scored[:min(3, len(scored))]
    best = random.choice(top_picks)
    
    logger.info(f"🏆 Selected topic: '{best['topic']}' (score: {best['score']}, source: {best['source']})")
    return best


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    is_test = "--test" in sys.argv
    result = get_best_trend(dry_run=is_test)
    print("\n📊 TODAY'S TOPIC:")
    print(f"   Topic  : {result['topic']}")
    print(f"   Source : {result['source']}")
    print(f"   Score  : {result['score']}")
    if result.get("summary"):
        print(f"   Summary: {result['summary'][:100]}")
