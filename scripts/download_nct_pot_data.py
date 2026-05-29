#!/usr/bin/env python3
"""
NCT-POT Drugs Data Downloader
=============================
Automatically downloads the latest NCT-POT Drugs dataset from GitHub.

Usage:
    python download_nct_pot_data.py --output-dir ./data
    python download_nct_pot_data.py --check-latest

License Note:
    The data is CC-BY-NC 4.0 International. You must email TMO Heidelberg
    before using the content. This script only facilitates the download.
"""

import requests
import json
import argparse
import sys
from pathlib import Path

# GitHub API and raw content URLs
GITHUB_API = "https://api.github.com/repos/TMO-HD/NCT-POT"
GITHUB_RAW = "https://raw.githubusercontent.com/TMO-HD/NCT-POT/main/drugs/"
GITHUB_REPO = "https://github.com/TMO-HD/NCT-POT"

# Expected TSV files (from the paper/documentation)
REQUIRED_FILES = [
    "drug.tsv",
    "drugClass.tsv",
    "drugTarget.tsv",
    "drugProduct.tsv",
    "approval.tsv",
    "approvalBiomarker.tsv",
    "manufacturer.tsv",
    "drug_drugClass.tsv",
    "drug_drugTarget.tsv",
    "drug_drugProduct.tsv",
    "drugClass_drugTarget.tsv",
    "approval_oncotree.tsv",
    "approval_approvalBiomarker.tsv",
    "drugProduct_manufacturer.tsv"
]


def check_releases():
    """Check if there are any releases with downloadable assets."""
    try:
        response = requests.get(f"{GITHUB_API}/releases", timeout=10)
        if response.status_code == 200:
            releases = response.json()
            if releases:
                latest = releases[0]
                print(f"Latest release: {latest['tag_name']} ({latest['published_at']})")
                print(f"Assets: {len(latest.get('assets', []))}")
                for asset in latest.get('assets', []):
                    print(f"  - {asset['name']}: {asset['browser_download_url']}")
                return latest
            else:
                print("No releases found.")
                return None
        else:
            print(f"GitHub API error: {response.status_code}")
            return None
    except Exception as e:
        print(f"Error checking releases: {e}")
        return None


def download_from_raw(output_dir: Path):
    """Try to download individual TSV files from raw GitHub content."""
    print(f"\nAttempting to download from raw GitHub content...")
    print(f"Base URL: {GITHUB_RAW}")

    output_dir.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    failed = []

    for filename in REQUIRED_FILES:
        url = f"{GITHUB_RAW}{filename}"
        filepath = output_dir / filename

        try:
            response = requests.get(url, timeout=15)
            if response.status_code == 200 and len(response.text) > 100:
                filepath.write_text(response.text, encoding='utf-8')
                downloaded += 1
                print(f"  ✓ {filename} ({len(response.text)} chars)")
            else:
                failed.append((filename, f"HTTP {response.status_code} or empty"))
                print(f"  ✗ {filename} (HTTP {response.status_code}, {len(response.text)} chars)")
        except Exception as e:
            failed.append((filename, str(e)))
            print(f"  ✗ {filename} ({e})")

    return downloaded, failed


def download_from_repo_tree(output_dir: Path):
    """Try to discover files via GitHub API tree listing."""
    print(f"\nAttempting to discover files via GitHub API...")

    try:
        response = requests.get(
            f"{GITHUB_API}/git/trees/main?recursive=1",
            timeout=10
        )
        if response.status_code == 200:
            tree_data = response.json()
            files = [item for item in tree_data.get('tree', []) 
                     if item['path'].startswith('drugs/') and item['path'].endswith('.tsv')]

            print(f"Found {len(files)} TSV files in repository tree:")
            for f in files:
                print(f"  - {f['path']}")

            output_dir.mkdir(parents=True, exist_ok=True)
            downloaded = 0

            for file_info in files:
                filename = Path(file_info['path']).name
                url = f"https://raw.githubusercontent.com/TMO-HD/NCT-POT/main/{file_info['path']}"
                filepath = output_dir / filename

                try:
                    response = requests.get(url, timeout=15)
                    if response.status_code == 200:
                        filepath.write_text(response.text, encoding='utf-8')
                        downloaded += 1
                        print(f"  ✓ {filename}")
                except Exception as e:
                    print(f"  ✗ {filename}: {e}")

            return downloaded
        else:
            print(f"GitHub API error: {response.status_code}")
            return 0
    except Exception as e:
        print(f"Error: {e}")
        return 0


def download_from_medrxiv(output_dir: Path):
    """
    The paper mentions data is available on GitHub.
    If direct download fails, provide instructions for manual download.
    """
    print(f"\n{'='*60}")
    print("MANUAL DOWNLOAD REQUIRED")
    print(f"{'='*60}")
    print(f"""
The NCT-POT Drugs data is hosted as archived TSV files on GitHub.
The automated download could not locate the files automatically.

Please download manually from:
  {GITHUB_REPO}/tree/main/drugs

Steps:
  1. Visit: {GITHUB_REPO}/tree/main/drugs
  2. Look for downloadable files (usually .zip or .tar.gz archives)
  3. Or check the Releases page: {GITHUB_REPO}/releases
  4. Extract TSV files to: {output_dir.absolute()}

Expected files:
""")
    for f in REQUIRED_FILES:
        print(f"    - {f}")

    print(f"""
License Reminder:
  - CC-BY-NC 4.0 International (Non-commercial use only)
  - Email TMO Heidelberg before using the data
  - Citation: Kreutzfeldt et al., medRxiv 2022.09.11.22279783
""")
    return 0


def verify_data(output_dir: Path):
    """Verify downloaded data files."""
    print(f"\n{'='*60}")
    print("DATA VERIFICATION")
    print(f"{'='*60}")

    found = []
    missing = []

    for filename in REQUIRED_FILES:
        filepath = output_dir / filename
        if filepath.exists() and filepath.stat().st_size > 100:
            size_kb = filepath.stat().st_size / 1024
            found.append((filename, size_kb))
        else:
            missing.append(filename)

    print(f"\nFound: {len(found)}/{len(REQUIRED_FILES)} files")
    for f, size in found:
        print(f"  ✓ {f:30s} ({size:6.1f} KB)")

    if missing:
        print(f"\nMissing: {len(missing)} files")
        for f in missing:
            print(f"  ✗ {f}")

    return len(missing) == 0


def main():
    parser = argparse.ArgumentParser(
        description="Download NCT-POT Drugs dataset",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --output-dir ./data
  %(prog)s --check-latest
  %(prog)s --verify-only ./data
        """
    )
    parser.add_argument("--output-dir", default="./data", help="Output directory for TSV files")
    parser.add_argument("--check-latest", action="store_true", help="Check for latest release only")
    parser.add_argument("--verify-only", metavar="DIR", help="Verify existing data directory")
    parser.add_argument("--force", action="store_true", help="Force re-download even if files exist")

    args = parser.parse_args()

    output_dir = Path(args.output_dir)

    if args.verify_only:
        verify_data(Path(args.verify_only))
        return

    if args.check_latest:
        check_releases()
        return

    if not args.force and (output_dir / "drug.tsv").exists():
        print(f"Data already exists in {output_dir}. Use --force to re-download.")
        if verify_data(output_dir):
            print("\n✅ All required files are present. Ready to use!")
        return

    print(f"{'='*60}")
    print("NCT-POT Drugs Data Downloader")
    print(f"{'='*60}")
    print(f"Target directory: {output_dir.absolute()}")
    print(f"Repository: {GITHUB_REPO}")

    print(f"\n{'='*60}")
    print("ATTEMPT 1: GitHub Releases")
    print(f"{'='*60}")
    release = check_releases()

    if release and release.get('assets'):
        print(f"\nDownloading from release assets...")

    print(f"\n{'='*60}")
    print("ATTEMPT 2: Raw GitHub Content")
    print(f"{'='*60}")
    downloaded, failed = download_from_raw(output_dir)

    if downloaded < 5:
        print(f"\n{'='*60}")
        print("ATTEMPT 3: GitHub API Tree Discovery")
        print(f"{'='*60}")
        downloaded = download_from_repo_tree(output_dir)

    if downloaded >= 5:
        print(f"\n{'='*60}")
        print("DOWNLOAD COMPLETE")
        print(f"{'='*60}")
        verify_data(output_dir)
    else:
        download_from_medrxiv(output_dir)

    print(f"\n{'='*60}")
    print("NEXT STEPS")
    print(f"{'='*60}")
    print(f"""
1. If download succeeded:
   - Start the API: python nct_pot_api.py --server
   - Or open the notebook: jupyter notebook NCT_POT_Drugs_Analysis.ipynb

2. If download failed:
   - Download manually from: {GITHUB_REPO}/tree/main/drugs
   - Extract to: {output_dir.absolute()}
   - Re-run: python download_nct_pot_data.py --verify-only {output_dir}

3. License compliance:
   - Email TMO Heidelberg before using the data
   - Use only for non-commercial purposes (CC-BY-NC 4.0)
   - Cite: Kreutzfeldt et al., medRxiv 2022.09.11.22279783
""")


if __name__ == "__main__":
    main()
