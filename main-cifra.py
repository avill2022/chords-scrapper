import requests
from bs4 import BeautifulSoup
import time
import json
import re
import sys
from urllib.parse import urljoin
from pathlib import Path

# ================== CONFIG ==================
BASE_URL = "https://www.cifraclub.com"
HEADERS = {
    "User-Agent": "PersonalChordScraper/1.0 (educational personal use only)"
}
DELAY = 8  # seconds between requests - slower to avoid blocking

# ===========================================

def get_artist_songs(artist_slug):
    """Get list of songs from artist page"""
    url = f"{BASE_URL}/{artist_slug}/"
    print(f"🔍 Fetching songs for artist: {artist_slug}")
    
    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        print(f"❌ Error {response.status_code} accessing artist page")
        return []
    
    soup = BeautifulSoup(response.text, 'html.parser')
    songs = []
    
    # CifraClub uses links like /artist/song-name/
    for link in soup.find_all('a', href=True):
        href = link['href']
        if href.startswith(f'/{artist_slug}/') and href.count('/') >= 3 and not href.endswith(f'/{artist_slug}/'):
            full_url = urljoin(BASE_URL, href)
            title = link.get_text().strip()
            if title and len(title) > 2 and not any(x in title.lower() for x in ["ver todas", "todas as músicas", "voltar"]):
                songs.append({"title": title, "url": full_url})
    
    # Remove duplicates
    seen = {}
    unique_songs = []
    for song in songs:
        if song["url"] not in seen:
            seen[song["url"]] = True
            unique_songs.append(song)
    
    print(f"   Found {len(unique_songs)} songs")
    return unique_songs


def scrape_song(song_url):
    """Extract chords and lyrics from song page"""
    print(f"   → Scraping: {song_url}")
    response = requests.get(song_url, headers=HEADERS)
    if response.status_code != 200:
        print(f"     Failed (status {response.status_code})")
        return None
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Song title
    title_tag = soup.find('h1') or soup.find('title')
    title = title_tag.get_text().strip() if title_tag else "Unknown"
    #title = re.sub(r'\s*-\s*.*Cifra Club.*$', '', title).strip()
    
    # Main chord/lyrics content (CifraClub puts it in pre or specific divs)
    content_block = (
        soup.find('pre', class_=re.compile('cifra', re.I)) or
        soup.find('pre') or
        soup.find('div', class_=re.compile('tablatura|cifra|letra|chord', re.I))
    )
    
    if content_block:
        raw_content = content_block.get_text()
    else:
        # Fallback: get body text and clean
        raw_content = soup.get_text()
    
    # Clean content
    lines = [line.strip() for line in raw_content.split('\n') if line.strip()]
    clean_content = '\n'.join(lines)
    
    # Extract key and capo
    key_match = re.search(r'(?:Tom|Key|Tono|Tonality)[:\s]*([A-G][#b]?m?)\b', clean_content, re.I)
    capo_match = re.search(r'Capo[:\s]*(\d+)', clean_content, re.I)
    
    return {
        "title": title,
        "url": song_url,
        "chords_lyrics": clean_content,
        "key": key_match.group(1) if key_match else None,
        "capo": capo_match.group(1) if capo_match else None,
        "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }


# ================== MAIN ==================
if len(sys.argv) < 2:
    print("Usage: python scraper.py <artist_slug>")
    print("Example: python scraper.py los-huayra")
    print("Example: python scraper.py mana")
    sys.exit(1)

artist_slug = sys.argv[1].strip().lower().replace(" ", "-")
print(f"🎸 Cifra Club Scraper started for: {artist_slug}\n")

songs_list = get_artist_songs(artist_slug)

all_data = {
    "artist": artist_slug.replace('-', ' ').title(),
    "artist_slug": artist_slug,
    "total_songs": len(songs_list),
    "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    "songs": []
}

for i, song in enumerate(songs_list, 1):
    data = scrape_song(song["url"])
    if data:
        all_data["songs"].append(data)
        print(f"     [{i:2d}/{len(songs_list)}] ✓ {data['title']}")
    else:
        print(f"     [{i:2d}/{len(songs_list)}] ✗ Failed")
    
    time.sleep(DELAY)   # Slow and safe

# Save to JSON
output_file = f"{artist_slug}.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(all_data, f, ensure_ascii=False, indent=2)

print(f"\n✅ Finished! {len(all_data['songs'])} songs saved to → {output_file}")



# ===========================================

def get_artist_songs(artist_slug):
    url = f"{BASE_URL}/{artist_slug}/"
    print(f"🔍 Fetching songs for: {artist_slug}")
    
    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        print(f"❌ Error {response.status_code}")
        return []
    
    soup = BeautifulSoup(response.text, 'html.parser')
    songs = []
    
    for link in soup.find_all('a', href=True):
        href = link['href']
        if href.startswith(f'/{artist_slug}/') and href.count('/') >= 3 and not href.endswith(f'/{artist_slug}/'):
            full_url = urljoin(BASE_URL, href)
            title = link.get_text().strip()
            if title and len(title) > 2 and not any(x in title.lower() for x in ["ver todas", "todas as", "voltar"]):
                songs.append({"title": title, "url": full_url})
    
    # Remove duplicates
    seen = {}
    unique = [s for s in songs if not (s["url"] in seen or seen.setdefault(s["url"], True))]
    print(f"   Found {len(unique)} songs")
    return unique


def scrape_song(song_url):
    print(f"   → Scraping: {song_url}")
    response = requests.get(song_url, headers=HEADERS)
    if response.status_code != 200:
        return None
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    title_tag = soup.find('h1') or soup.find('title')
    title = title_tag.get_text().strip() if title_tag else "Unknown"
    #title = re.sub(r'\s*-\s*Cifra Club.*$', '', title).strip()
    
    # Get main content (chords + lyrics)
    content_block = (
        soup.find('pre', class_=re.compile('cifra', re.I)) or
        soup.find('pre') or
        soup.find('div', class_=re.compile('tablatura|cifra|letra', re.I))
    )
    
    raw_content = content_block.get_text() if content_block else ""
    if not raw_content.strip():
        return None  # Skip if empty
    
    # Clean content
    lines = [line.strip() for line in raw_content.split('\n') if line.strip()]
    clean_content = '\n'.join(lines)
    
    # Extract tone (key)
    tone_match = re.search(r'(?:Tom|Key|Tono|Tonality)[:\s]*([A-G][#b]?m?)\b', clean_content, re.I)
    
    return {
        "name": title,
        "content": clean_content,
        "tone": tone_match.group(1) if tone_match else "",
        "urltutorial": song_url,
        "chords": "",           # Can be improved later
        "tab": "",
        "tempo": "",
        "folder": "",
        "harmony": "",
        "melody": "",
        "rhythm": "",
        "structure": "",
        "urlgpt": "",
        "urlmidi": "",
        "urlpartiture": "",
        "urlsong": "",
    }


# ================== MAIN ==================
if len(sys.argv) < 2:
    print("Usage: python scraper.py <artist_slug>")
    print("Example: python scraper.py los-huayra")
    sys.exit(1)

artist_slug = sys.argv[1].strip().lower().replace(" ", "-")
print(f"🎸 Starting Cifra Club scraper for: {artist_slug}\n")

songs_list = get_artist_songs(artist_slug)

songs_data = []

for i, song in enumerate(songs_list, 1):
    data = scrape_song(song["url"])
    if data and data["content"].strip():
        song_entry = {
            "id": i,
            "name": data["name"],
            "author": artist_slug.replace('-', ' ').title(),
            "chords": data["chords"],
            "content": data["content"],
            "tab": data["tab"],
            "tone": data["tone"],
            "tempo": data["tempo"],
            "folder": data["folder"],
            "harmony": data["harmony"],
            "melody": data["melody"],
            "rhythm": data["rhythm"],
            "structure": data["structure"],
            "urlgpt": data["urlgpt"],
            "urlmidi": data["urlmidi"],
            "urlpartiture": data["urlpartiture"],
            "urlsong": data["urlsong"],
            "urltutorial": data["urltutorial"],
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        songs_data.append(song_entry)
        print(f"     [{i:2d}/{len(songs_list)}] ✓ {data['name']}")
    else:
        print(f"     [{i:2d}/{len(songs_list)}] ✗ Skipped (empty content)")
    
    time.sleep(DELAY)

# Final JSON structure
final_data = {
    "songs": songs_data
}

output_file = f"{artist_slug}.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(final_data, f, ensure_ascii=False, indent=2)

print(f"\n✅ Finished! {len(songs_data)} songs saved to → {output_file}")