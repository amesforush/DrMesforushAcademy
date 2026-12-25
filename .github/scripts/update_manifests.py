#!/usr/bin/env python3
"""Regenerate the two public manifests used by the academy website."""
import json
import os
import urllib.request

API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

def api_get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "DrMesforushAcademy-manifest-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)

def get_tree(repository, branch):
    branch_info = api_get(f"{API}/repos/{repository}/branches/{branch}")
    tree_sha = branch_info["commit"]["commit"]["tree"]["sha"]
    return api_get(f"{API}/repos/{repository}/git/trees/{tree_sha}?recursive=1")

def write_json(path, payload):
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
        file.write("\n")

# Full educational repository tree: category.html reads the "tree" array.
education = get_tree("amesforush/DrMesforushAcademy", "main")
if education.get("truncated"):
    raise RuntimeError("GitHub returned a truncated educational repository tree.")
resource_tree = [
    {"path": item["path"], "type": item["type"]}
    for item in education.get("tree", [])
    if item.get("type") in ("blob", "tree")
]
write_json("resources-tree.json", {
    "tree": resource_tree,
    "truncated": False
})

# Only the two publication folders are exposed on the publications page.
publications = get_tree("amesforush/My-Publications", "main")
if publications.get("truncated"):
    raise RuntimeError("GitHub returned a truncated publications repository tree.")
publication_entries = [
    {"path": item["path"], "type": item["type"], "size": item.get("size")}
    for item in publications.get("tree", [])
    if item.get("path") == "My-Books"
    or item.get("path", "").startswith("My-Books/")
    or item.get("path") == "My-Papers"
    or item.get("path", "").startswith("My-Papers/")
]
write_json("publications-tree.json", {
    "repository": "amesforush/My-Publications",
    "branch": "main",
    "tree_sha": publications["sha"],
    "entries": publication_entries
})

print(f"Updated resources-tree.json ({len(resource_tree)} entries)")
print(f"Updated publications-tree.json ({len(publication_entries)} entries)")
