# Detective Conan Website Automation

This repository contains a comprehensive automation system for syncing Detective Conan episodes uploaded to DoodStream with your HTML website. It includes scripts for DoodStream API integration, XOR encryption for embed URLs, automated HTML updates, and a GitHub Actions workflow for continuous deployment.

## Table of Contents
- [Features](#features)
- [Setup Instructions](#setup-instructions)
  - [DoodStream API Key](#doodstream-api-key)
  - [GitHub Pages Deployment](#github-pages-deployment)
- [Usage](#usage)
  - [Bulk Sync Tool](#bulk-sync-tool)
  - [Individual Episode Sync](#individual-episode-sync)
- [Encryption Details](#encryption-details)
- [File Structure](#file-structure)

## Features
- **DoodStream API Integration**: Fetches file information (file_code, title) from your DoodStream account.
- **Episode Parsing**: Automatically extracts episode numbers, version types (Hard Sub, Soft Sub, Dub) from DoodStream file titles.
- **XOR Encryption**: Encrypts Hard Sub embed URLs using XOR with the key "DetectiveConan2024" for enhanced security.
- **HTML Website Update**: Automatically updates `index_final.html` with new or updated episode links in the correct JavaScript objects (`ENCRYPTED_REMASTERED_HARD` and `EP_DB`).
- **Password Security**: Maintains the existing SHA-256 + XOR encryption for the website login password.
- **Bulk Synchronization**: A dedicated script to sync all existing DoodStream files to your HTML in one go.
- **GitHub Actions Workflow**: Automates the bulk synchronization and deployment of your updated HTML website to GitHub Pages.

## Setup Instructions

### DoodStream API Key
1. Obtain your DoodStream API key from your DoodStream account settings.
2. In your GitHub repository, go to `Settings` > `Secrets` > `Actions`.
3. Click `New repository secret`.
4. Name the secret `DOOD_API_KEY` and paste your DoodStream API key as the value.

### GitHub Pages Deployment
1. Ensure your GitHub repository is configured for GitHub Pages. Typically, this involves setting the source to `main` branch (or your chosen branch) and the root directory.
2. The provided `conan_workflow_v4.yml` will automatically deploy the `index_final.html` and other root files to GitHub Pages on every push to the `main` branch or manual trigger.

## Usage

### Bulk Sync Tool
The `update_html.py` script is designed to fetch all files from your DoodStream account and update your `index_final.html` file accordingly. This is ideal for initial setup or periodic full synchronization.

**To run manually (local or in CI/CD):**
```bash
export DOOD_API_KEY="YOUR_DOODSTREAM_API_KEY"
python update_html.py
```

**Using GitHub Actions:**
The `conan_workflow_v4.yml` workflow automatically runs this script on every push to the `main` branch or when manually triggered via `workflow_dispatch`.

### Individual Episode Sync
The `conan_automation_github_v4.py` script is intended to be used when you upload a single new episode to DoodStream and want to update your HTML immediately. This script would typically be integrated with your upload process (e.g., triggered by a webhook from DoodStream or run after a manual upload).

**Example usage (after uploading a file to DoodStream):**
```bash
export DOOD_API_KEY="YOUR_DOODSTREAM_API_KEY"
python conan_automation_github_v4.py --file "/path/to/your/episode.mp4" --title "Detective Conan Episode 1194 HS"
```
*Note: The `--file` argument is for the local file path that was uploaded, and `--title` is the title you gave it on DoodStream. The script will then fetch the file_code from DoodStream's upload response and update the HTML.* 

## Encryption Details

### Embed URL Encryption
- **Method**: XOR encryption followed by Base64 encoding.
- **Key**: `"DetectiveConan2024"`
- **Function (Python)**:
  ```python
  import base64

  def xor_encrypt(data, key):
      res = bytearray()
      for i in range(len(data)):
          res.append(ord(data[i]) ^ ord(key[i % len(key)]))
      return base64.b64encode(res).decode("utf-8")
  ```
- **Function (JavaScript)**:
  ```javascript
  function xor_decrypt(encoded_data, key) {
      let data = atob(encoded_data);
      let result = "";
      for (let i = 0; i < data.length; i++) {
          result += String.fromCharCode(data.charCodeAt(i) ^ key.charCodeAt(i % key.length));
      }
      return result;
  }
  ```

### Password Hash Encryption
- **Method**: SHA-256 hashing followed by XOR encryption and Base64 encoding.
- **Key**: `"ConanEncryptKey2024"`
- **Function (Python)**:
  ```python
  import hashlib

  def hash_password(password, key="ConanEncryptKey2024"):
      sha256_hash = hashlib.sha256(password.encode()).hexdigest()
      return xor_encrypt(sha256_hash, key) # Uses the same xor_encrypt as above
  ```

## File Structure

```
.
├── conan_automation_github_v4.py
├── update_html.py
├── index_final.html
├── conan_workflow_v4.yml
├── README.md
└── conan_utils.py (utility functions for encryption)
```
