import os
import re
import json
import requests
from conan_utils import xor_encrypt
import argparse

# --- CONFIGURATION ---
DOOD_API_KEY = os.getenv("DOOD_API_KEY")
HTML_FILE = "index_final.html"
XOR_KEY_URL = "DetectiveConan2024"

# --- UTILS ---


def parse_title(title):
    """
    Parses the title to extract episode number and version type.
    Example: "Detective Conan Episode 1193 HS" -> (1193, "HS")
    """
    # Look for episode number
    ep_match = re.search(r'Episode\s*(\d+)', title, re.IGNORECASE)
    if not ep_match:
        # Try just finding a number
        ep_match = re.search(r'(\d+)', title)
    
    episode = ep_match.group(1) if ep_match else None
    
    # Determine version type
    version = "SS" # Default
    if "HS" in title.upper() or "HARD SUB" in title.upper() or "REMASTERED" in title.upper():
        version = "HS"
    elif "DUB" in title.upper():
        version = "DUB"
    elif "SS" in title.upper() or "SOFT SUB" in title.upper():
        version = "SS"
        
    return episode, version

# --- HTML SYNC ---
def update_html(episode, version, embed_url):
    if not episode:
        print("Error: Could not determine episode number.")
        return False
    
    if not os.path.exists(HTML_FILE):
        print(f"Error: {HTML_FILE} not found.")
        return False

    with open(HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    if version == "HS":
        # Encrypt URL
        encrypted_url = xor_encrypt(embed_url, XOR_KEY_URL)
        
        # Find ENCRYPTED_REMASTERED_HARD object
        # Pattern to find the object content
        pattern = r'(const\s+ENCRYPTED_REMASTERED_HARD\s*=\s*\{)([\s\S]*?)(\};)'
        match = re.search(pattern, content)
        if match:
            prefix, obj_content, suffix = match.groups()
            # Check if episode already exists
            ep_pattern = rf'^\s*{episode}:\s*".*?",?\s*$'
            if re.search(ep_pattern, obj_content, re.MULTILINE):
                # Update existing
                new_obj_content = re.sub(ep_pattern, f'    {episode}: "{encrypted_url}",', obj_content, flags=re.MULTILINE)
            else:
                # Append new
                new_obj_content = obj_content.rstrip()
                if new_obj_content and not new_obj_content.endswith(','):
                    new_obj_content += ','
                new_obj_content += f'\n    {episode}: "{encrypted_url}",\n'
            
            content = content.replace(match.group(0), f"{prefix}{new_obj_content}{suffix}")
            print(f"Updated Hard Sub for Episode {episode}")
        else:
            print("Error: ENCRYPTED_REMASTERED_HARD object not found in HTML.")
            return False

    elif version in ["SS", "DUB"]:
        # Find EP_DB section
        # We look for the block of EP_DB assignments
        # EP_DB[1193] = { original: { soft: "...", dub: "..." } };
        
        ep_key = "soft" if version == "SS" else "dub"
        
        # Check if entry for this episode exists
        ep_db_pattern = rf'EP_DB\[{episode}\]\s*=\s*\{{.*?original:\s*\{{(.*?)\}}.*?\}};'
        match = re.search(ep_db_pattern, content, re.DOTALL)
        
        if match:
            # Entry exists, update the specific sub-field
            inner_content = match.group(1)
            field_pattern = rf'{ep_key}:\s*".*?"'
            if re.search(field_pattern, inner_content):
                new_inner = re.sub(field_pattern, f'{ep_key}: "{embed_url}"', inner_content)
            else:
                # Field doesn't exist in the original object, add it
                new_inner = inner_content.strip()
                if new_inner and not new_inner.endswith(','):
                    new_inner += ','
                new_inner += f' {ep_key}: "{embed_url}"'
            
            new_entry = match.group(0).replace(inner_content, new_inner)
            content = content.replace(match.group(0), new_entry)
            print(f"Updated {version} for Episode {episode}")
        else:
            # Entry doesn't exist, create new one
            # Find a good place to insert - usually after the last EP_DB entry or at the end of the script
            # Let's find the last EP_DB entry
            all_ep_db = list(re.finditer(r'EP_DB\[\d+\]\s*=\s*\{.*?\};', content, re.DOTALL))
            if all_ep_db:
                last_match = all_ep_db[-1]
                soft_val = f'"{embed_url}"' if version == "SS" else '""'
                dub_val = f'"{embed_url}"' if version == "DUB" else '""'
                new_entry = f'\nEP_DB[{episode}] = {{ original: {{ soft: {soft_val}, dub: {dub_val} }} }};'
                content = content[:last_match.end()] + new_entry + content[last_match.end():]
                print(f"Added new EP_DB entry for Episode {episode} ({version})")
            else:
                print("Error: EP_DB structure not found in HTML.")
                return False

    with open(HTML_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return True

# --- MAIN ---
def main():
    parser = argparse.ArgumentParser(description="Conan Website Automation")
    parser.add_argument("--file", help="Path to the file to upload")
    parser.add_argument("--title", help="Title for the upload")
    args = parser.parse_args()

    if not DOOD_API_KEY:
        print("Error: DOOD_API_KEY environment variable not set.")
        return

    if args.file:
        # 1. Get upload server
        print(f"Getting upload server for {args.file}...")
        resp = requests.get(f"https://doodapi.co/api/upload/server?key={DOOD_API_KEY}")
        server_url = resp.json().get("result")
        
        if not server_url:
            print("Error: Could not get upload server.")
            return

        # 2. Upload file
        print(f"Uploading {args.file}...")
        files = {'file': open(args.file, 'rb')}
        data = {'api_key': DOOD_API_KEY}
        upload_resp = requests.post(f"{server_url}?{DOOD_API_KEY}", files=files, data=data)
        upload_data = upload_resp.json()
        
        if upload_data.get("status") == 200:
            file_info = upload_data["result"][0]
            file_code = file_info["filecode"]
            title = args.title or file_info["title"]
            embed_url = f"https://doodstream.com/e/{file_code}"
            
            print(f"Upload successful: {title} ({file_code})")
            
            # 3. Parse and Update HTML
            episode, version = parse_title(title)
            update_html(episode, version, embed_url)
        else:
            print(f"Upload failed: {upload_data.get('msg')}")

if __name__ == "__main__":
    main()
