import logging
import time
from flask import Flask, jsonify, render_template, request
import feedparser
from bs4 import BeautifulSoup

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Simple in-memory cache
cache = {
    'data': None,
    'expiry': 0
}
CACHE_TIMEOUT = 600  # Cache duration in seconds (10 minutes)

def parse_release_notes():
    """Fetches and parses the BigQuery release notes Atom feed."""
    feed_url = 'https://docs.cloud.google.com/feeds/bigquery-release-notes.xml'
    logging.info(f"Fetching feed from: {feed_url}")
    feed = feedparser.parse(feed_url)
    
    updates = []
    if not feed.entries:
        logging.warning("No entries found in the parsed feed.")
        return updates
        
    for entry in feed.entries:
        date_str = entry.get('title', 'Unknown Date')
        summary_html = entry.get('summary', '')
        link = entry.get('link', 'https://cloud.google.com/bigquery/docs/release-notes')
        updated_raw = entry.get('updated', '')
        entry_id = entry.get('id', date_str)
        
        soup = BeautifulSoup(summary_html, 'html.parser')
        h3s = soup.find_all('h3')
        
        # If there are no h3 tags inside the summary, treat the entire summary as a single update
        if not h3s:
            text_content = soup.get_text().strip()
            updates.append({
                'id': f"{entry_id}-0",
                'date': date_str,
                'updated_raw': updated_raw,
                'category': 'Update',
                'html_content': summary_html,
                'text_content': text_content,
                'link': link
            })
            continue
            
        for i, h3 in enumerate(h3s):
            category = h3.get_text().strip()
            
            # Extract content until the next h3 tag
            content_nodes = []
            sibling = h3.next_sibling
            while sibling and sibling.name != 'h3':
                content_nodes.append(str(sibling))
                sibling = sibling.next_sibling
            
            html_content = "".join(content_nodes).strip()
            sibling_soup = BeautifulSoup(html_content, 'html.parser')
            text_content = sibling_soup.get_text().strip()
            
            updates.append({
                'id': f"{entry_id}-{i}",
                'date': date_str,
                'updated_raw': updated_raw,
                'category': category,
                'html_content': html_content,
                'text_content': text_content,
                'link': link
            })
            
    logging.info(f"Successfully parsed {len(updates)} individual release updates.")
    return updates

@app.route('/')
def index():
    """Serves the main application dashboard."""
    return render_template('index.html')

@app.route('/api/release-notes')
def get_release_notes():
    """API endpoint to get parsed release notes. Supports ?refresh=true."""
    force_refresh = request.args.get('refresh', 'false').lower() == 'true'
    current_time = time.time()
    
    if force_refresh or not cache['data'] or current_time > cache['expiry']:
        try:
            updates = parse_release_notes()
            if updates:
                cache['data'] = updates
                cache['expiry'] = current_time + CACHE_TIMEOUT
                logging.info("Cache updated successfully.")
            elif cache['data']:
                logging.warning("Feed parse returned empty, serving stale cache.")
                updates = cache['data']
            else:
                return jsonify({'error': 'Failed to fetch release notes and no cache available.'}), 500
        except Exception as e:
            logging.error(f"Error fetching/parsing feed: {str(e)}")
            if cache['data']:
                logging.info("Serving stale cache after error.")
                updates = cache['data']
            else:
                return jsonify({'error': f"Failed to fetch release notes: {str(e)}"}), 500
    else:
        logging.info("Serving release notes from cache.")
        updates = cache['data']
        
    return jsonify({
        'updates': updates,
        'cached_at': cache['expiry'] - CACHE_TIMEOUT,
        'expires_at': cache['expiry']
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
