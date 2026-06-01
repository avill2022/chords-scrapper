import requests
from bs4 import BeautifulSoup
import time
import json
import re
import sys
from urllib.parse import urljoin
from pathlib import Path

# ================== CONFIG ==================
BASE_URL = "https://acordes.lacuerda.net"
HEADERS = {
    "User-Agent": "PersonalChordScraper/1.0 (for personal educational use only)"
}
DELAY = 4  # seconds between requests

# ===========================================

def get_artist_songs(artist_slug):
    """Get all song links from artist page"""
    url = f"{BASE_URL}/{artist_slug}/"
    print(f"🔍 Fetching song list for: {artist_slug}")
    
    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        print(f"❌ Error {response.status_code} accessing {url}")
        return []
    
    soup = BeautifulSoup(response.text, 'html.parser')
    songs = []
    
    for link in soup.find_all('a', href=True):
        href = link['href']
        if f"/{artist_slug}/" in href and not href.endswith(f"/{artist_slug}/") and href.endswith('/'):
            full_url = urljoin(BASE_URL, href)
            title = link.get_text().strip()
            if title and len(title) > 2 and not any(x in title for x in ["Volver", "Ir a", "Página"]):
                songs.append({"title": title, "url": full_url})
    
    # Remove duplicates while preserving order
    seen = {}
    unique_songs = []
    for song in songs:
        if song["url"] not in seen:
            seen[song["url"]] = True
            unique_songs.append(song)
    
    print(f"   Found {len(unique_songs)} songs")
    return unique_songs


def scrape_song(song_url):
    """Scrape chords and lyrics from a song page"""
    print(f"   → Scraping: {song_url}")
    response = requests.get(song_url, headers=HEADERS)
    if response.status_code != 200:
        return None
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Get song title
    title_tag = soup.find('h1') or soup.find('title')
    title = title_tag.get_text().strip().replace(" - Acordes", "") if title_tag else "Unknown"
    
    # Main content with chords (usually in <pre> or specific div)
    content_block = (
        soup.find('pre') or 
        soup.find('div', class_=re.compile(r'cancion|letra|acordes|chord', re.I)) or
        soup.find('div', id=re.compile(r'contenido|cancion', re.I))
    )
    
    raw_content = content_block.get_text() if content_block else soup.get_text()
    
    # Clean up excessive whitespace
    lines = [line.strip() for line in raw_content.split('\n') if line.strip()]
    clean_content = '\n'.join(lines)
    
    # Try to extract key and capo
    key_match = re.search(r'(?:Tono|Key|Tonalidad|Tonality)[:\s]*([A-G][#b]?m?)\b', clean_content, re.I)
    capo_match = re.search(r'Capo[:\s]*(\d+)', clean_content, re.I)
    
    return {
        "title": title,
        "url": song_url,
        "chords_lyrics": clean_content,
        "key": key_match.group(1) if key_match else None,
        "capo": capo_match.group(1) if capo_match else None
    }


# ================== MAIN ==================
if len(sys.argv) < 2:
    print("Usage: python scraper.py <artist_slug>")
    print("Example: python scraper.py mana")
    sys.exit(1)

artist_slug = sys.argv[1].strip().lower()
print(f"🎸 Starting scraper for artist: {artist_slug}\n")

songs_list = get_artist_songs(artist_slug)

all_data = {
    "artist": artist_slug.replace('_', ' ').title(),
    "artist_slug": artist_slug,
    "total_songs": len(songs_list),
    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    "songs": []
}

for i, song in enumerate(songs_list, 1):
    data = scrape_song(song["url"])
    if data:
        all_data["songs"].append(data)
        print(f"     [{i:2d}/{len(songs_list)}] Saved → {data['title']}")
    else:
        print(f"     [{i:2d}/{len(songs_list)}] Failed → {song['title']}")
    
    time.sleep(DELAY)

# Save to JSON
output_file = f"{artist_slug}.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(all_data, f, ensure_ascii=False, indent=2)

print(f"\n✅ Done! Saved {len(all_data['songs'])} songs to → {output_file}")