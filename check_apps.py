# check_apps.py
import os
import re

# Load settings file
with open('blockbuy/settings.py') as f:
    content = f.read()

# Extract INSTALLED_APPS
match = re.search(r'INSTALLED_APPS\s*=\s*\[(.*?)\]', content, re.DOTALL)
apps = re.findall(r"'([^']+)'", match.group(1))

print("INSTALLED_APPS entries:")
for a in apps:
    print(f"  {a}")

print("\nChecking AppConfig imports:")
configs = [a for a in apps if a.startswith("apps.")]
for cfg_path in configs:
    parts = cfg_path.rsplit(".", 1)
    module_path, class_name = parts[0], parts[1]
    file_path = module_path.replace(".", os.sep) + ".py"
    exists = os.path.exists(file_path)
    print(f"  {cfg_path} -> {file_path}: {'✅ found' if exists else '❌ MISSING'}")