#!/usr/bin/env python3
"""Setup helper for the internship autopilot. Python 3.9+, standard library only.

  python scripts/autopilot.py init   <private-folder>   create your private files
  python scripts/autopilot.py prompt <private-folder>   write your filled-in Muse prompt
  python scripts/autopilot.py check  <private-folder>   what is still missing, and privacy checks

<private-folder> holds YOUR personal files. It must be outside this public repository.
"""
import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent

DEFAULT_PROFILE = {
    "github_username": "",
    "terms": ["Winter 2027", "Summer 2027"],
    "countries": ["Canada", "US"],
    "locations": "",
    "graduation": "",
    "school": "",
    "program": "",
    "cannot": "",
    "authorization": [{"country": "", "authorized": "", "needs_sponsorship": ""}],
    "daily_limit": 10,
}
REQUIRED = ("github_username", "locations", "graduation", "school", "program")
SHARED_LIST = "https://github.com/Arhum2/armcodes-internship-autopilot"


def private_dir(path):
    """The user's private folder, refused if it is the public repository or inside it."""
    folder = Path(path).expanduser().resolve()
    if folder == REPO or REPO in folder.parents:
        raise SystemExit(f"Refusing: {folder} is inside the PUBLIC repository. Choose a folder outside it, "
                         f"for example {Path.home() / 'my-job-pack'}")
    return folder


def load_profile(folder):
    path = folder / "profile.json"
    if not path.exists():
        raise SystemExit("No profile.json yet. Run: python scripts/autopilot.py init <private-folder>")
    return {**DEFAULT_PROFILE, **json.loads(path.read_text(encoding="utf-8"))}


def init(folder):
    folder.mkdir(parents=True, exist_ok=True)
    made = []
    files = {"profile.json": json.dumps(DEFAULT_PROFILE, indent=2) + "\n",
             "experience-bank.md": (REPO / "templates/experience-bank.md").read_text(encoding="utf-8"),
             "results.txt": "# One line per job: date | company | role | status | link | reason\n",
             ".gitignore": "*.log\n.DS_Store\n"}
    for name, content in files.items():
        if not (folder / name).exists():                       # never overwrite what the user already wrote
            (folder / name).write_text(content, encoding="utf-8")
            made.append(name)
    print(f"Private folder: {folder}\nCreated: {', '.join(made) or 'nothing (everything already there)'}\n"
          "Now put your resume there as resume.pdf.")


def build_prompt(profile, template):
    auth = []
    for a in profile["authorization"]:
        if a.get("country") and a.get("authorized") and a.get("needs_sponsorship"):
            auth += [f"- Legally authorized to work in {a['country']}: {a['authorized']}",
                     f"- Need visa sponsorship now or in the future in {a['country']}: {a['needs_sponsorship']}"]
    missing = [k for k in REQUIRED if not str(profile.get(k, "")).strip()] + ([] if auth else ["authorization"])
    if missing:
        raise SystemExit("profile.json is missing: " + ", ".join(missing))
    source = f"- Job list (public, read only):\n  {SHARED_LIST}"
    values = {"[TERMS]": ", ".join(profile["terms"]) or "any", "[LOCATIONS]": profile["locations"],
              "[GRADUATION]": f"{profile['graduation']}, {profile['school']}, {profile['program']}",
              "[CANNOT]": profile["cannot"] or "nothing in particular", "[USERNAME]": profile["github_username"],
              "[AUTHORIZATION]": "\n".join(auth), "[DAILY]": str(profile["daily_limit"]), "[JOB_SOURCE]": source}
    body = template.split("\n---\n", 1)[-1].strip()
    for token, value in values.items():
        body = body.replace(token, value)
    return body + "\n"


def prompt(folder):
    text = build_prompt(load_profile(folder), (REPO / "MUSE-PROMPT.md").read_text(encoding="utf-8"))
    (folder / "muse-prompt.md").write_text(text, encoding="utf-8")
    print(f"Wrote {folder / 'muse-prompt.md'}. Read it, then paste all of it into Muse.")


def repo_visibility(folder, opener=urllib.request.urlopen):
    """'public', 'not public' or 'unknown' for the folder's GitHub remote, as an anonymous visitor sees it."""
    git = shutil.which("git")
    if not git or not (folder / ".git").exists():
        return "unknown"
    remote = subprocess.run([git, "-C", str(folder), "remote", "get-url", "origin"], capture_output=True, text=True).stdout
    match = re.search(r"github\.com[:/]([^/]+/[^/\s]+?)(?:\.git)?\s*$", remote)
    if not match:
        return "unknown"
    try:
        with opener(f"https://github.com/{match.group(1)}", timeout=15):
            return "public"
    except urllib.error.HTTPError as exc:
        return "not public" if exc.code == 404 else "unknown"
    except Exception:
        return "unknown"


def problems(folder, visibility=repo_visibility):
    found = []
    if visibility(folder) == "public":
        found.append("STOP: your private repo is PUBLIC. Make it private (or delete it) before doing anything else.")
    if not (folder / "resume.pdf").exists():
        found.append("resume.pdf is missing")
    bank = folder / "experience-bank.md"
    template = (REPO / "templates/experience-bank.md").read_text(encoding="utf-8")
    if not bank.exists() or len(bank.read_text(encoding="utf-8")) < len(template) + 200:
        found.append("experience-bank.md is not filled in yet")
    try:
        build_prompt(load_profile(folder), (REPO / "MUSE-PROMPT.md").read_text(encoding="utf-8"))
    except SystemExit as exc:
        found.append(str(exc))
    if not (folder / "muse-prompt.md").exists():
        found.append("muse-prompt.md not written yet (run: prompt)")
    return found


def check(folder):
    found = problems(folder)
    for item in found:
        print(" -", item)
    if not found:
        print("Ready. Make sure the repo is private, connect only that repo in Muse, and paste muse-prompt.md.")
    return 1 if found else 0


def main(argv):
    if len(argv) < 3 or argv[1] not in ("init", "prompt", "check"):
        raise SystemExit(__doc__)
    folder = private_dir(argv[2])
    if argv[1] == "init":
        return init(folder)
    if argv[1] == "prompt":
        return prompt(folder)
    return check(folder)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
