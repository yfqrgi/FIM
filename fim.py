import hashlib
import os
import json
import time
import argparse

BASELINE_FILE = 'baseline.json'

def get_file_hash(filepath):
    hasher = hashlib.sha256()
    try:
        with open(filepath, 'rb') as f:
            while chunk := f.read(8192):
                hasher.update(chunk)
        return hasher.hexdigest()
    except (FileNotFoundError, PermissionError, IsADirectoryError, OSError) as e:
        print(f"[!] Cannot hash {filepath}: {e}")
        return None

def scan_directory(target_dir, baseline_path):
    snapshot = {}
    for root, _, files in os.walk(target_dir):
        for file in files:
            filepath = os.path.join(root, file)
            if os.path.abspath(filepath) == baseline_path:
                continue

            rel_path = os.path.relpath(filepath, target_dir)
            file_hash = get_file_hash(  filepath)
            if file_hash:
                snapshot[rel_path] = file_hash
    return snapshot

def create_baseline(target_dir):
    abs_target = os.path.abspath(target_dir)
    baseline_path = os.path.join(abs_target, BASELINE_FILE)
    baseline = {}

    print(f"[+] Creating Baseline for folder '{abs_target}'...")

    for root, _, files in os.walk(abs_target):
        for file in files:
            filepath = os.path.join(root, file)
            if os.path.abspath(filepath) == baseline_path:
                continue

            rel_path = os.path.relpath(filepath, abs_target)
            file_hash = get_file_hash(filepath)
            if file_hash:
                baseline[rel_path] = file_hash

    with open(baseline_path, "w", encoding="utf-8") as f:
        json.dump(baseline, f, indent=4)

    print(f"Baseline saved: {len(baseline)} files written to {baseline_path}")

def monitor_integrity(target_dir, interval=3):
    abs_target = os.path.abspath(target_dir)
    baseline_path = os.path.join(abs_target, BASELINE_FILE)

    if not os.path.exists(baseline_path):
        print(f"[!] {baseline_path} not found! First run --setup mode")
        return

    with open(baseline_path, 'r', encoding="utf-8") as f:
        baseline = json.load(f)

    reported = set()
    print(f"[=] Monitoring started (with interval {interval}s). To stop: Ctrl+C\n" + "-"*60)

    try:
        while True:
            current = scan_directory(abs_target, baseline_path)
            
            for path, old_hash in baseline.items():
                if path not in current:
                    key = ("DELETED", path, old_hash)
                    if key not in reported:
                        print(f"[DELETED] {path}")
                        reported.add(key)
                elif current[path] != old_hash:
                    key = ("MODIFIED", path, current[path])
                    if key not in reported:
                        print(f"[MODIFIED] {path}")
                        reported.add(key)
            
            for path, new_hash in current.items():
                if path not in baseline:
                    key = ("NEW", path, new_hash)
                    if key not in reported:
                        print(f"[NEW FILE] {path}")
                        reported.add(key)

            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n[=] Tracking stopped")

def main():
    parser = argparse.ArgumentParser(description="JSON-based File Integrity Monitor (FIM)")
    parser.add_argument("-d", "--dir", default=".", help="Folder to watch (Default: current folder)")  
    parser.add_argument("--setup", action="store_true", help="Create a new baseline (hash database)")  
    parser.add_argument("--monitor", action="store_true", help="Start file integrity monitoring")
    parser.add_argument("-i", "--interval", type=int, default=3, help="Tracking interval in seconds (Default: 3s)")

    args = parser.parse_args()

    if args.setup:
        create_baseline(args.dir)
    elif args.monitor:
        monitor_integrity(args.dir, args.interval)
    else:
        print("Please select a mode: --setup (create a database) or --monitor (monitor)")
        print("Example: python fim.py --setup")


if __name__ == "__main__":
    main()