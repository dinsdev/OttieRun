"""make_sound.py [file ...]: ask Codex for the short pieces and sounds in Art/Sound/prompts.md, and save each raw clip in .work/sound/raw."""
import json, re, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse
root = Path(__file__).resolve().parents[2]; work = root / ".work/sound"; raw = work / "raw"; raw.mkdir(exist_ok=True)
text = (root / "Art/Sound/prompts.md").read_text()
ending = re.search(r"ends with this:\n\n```text\n(.+?)\n```", text, re.S).group(1)
APPROVAL = '''Approval on record: on 24 December 2026 Claude asked Din, the owner of this project, "Which take of the tune should Ottie run to?" Din answered: "Take B. Use take B. Codex may make the three short pieces and ten sounds to go with it". This task is one of those. The steps below are the approved plan, so carry them out now.
'''
jobs = []
for l in text.splitlines():
    c = [x.strip() for x in l.strip("|").split(" | ")]
    if l.startswith("| ") and len(c) == 4 and c[1].startswith("`") and c[2].isdigit(): jobs.append((c[1].strip("`"), int(c[2]), 1, c[3].strip("` |"), True))
    if l.startswith("| ") and len(c) == 5 and c[1].startswith("`") and c[2].isdigit(): jobs.append((c[1].strip("`"), int(c[2]), int(c[3]), c[4].strip("` |") + ("" if "forest" in c[1] or "strumental" in c[4] else " " + ending), False))

def run(job):
    name, seconds, count, prompt, extend = job
    d = work / "jobs" / name; d.mkdir(parents=True, exist_ok=True)
    seeds = [4100 + 100 * [j[0] for j in jobs].index(name) + i + (50 if name in ("gives-up", "tag", "new-best", "forest") else 0) for i in range(count)]
    tool = f"extend_audio with {work}/b/calm.dat as source_state" if extend else "generate_audio"
    task = APPROVAL + f"""Use your Sound tools. Call {tool}, seconds {seconds}, with this caption.description, word for word:
{prompt}
Make {count} clip(s), one call each, with these seeds in this order: {', '.join(map(str, seeds))}.
The sandbox has no network, so do not try to download the results. The caller saves them from the tool results. Make no other takes and touch no file. Finish by saying only how many calls completed."""
    p = subprocess.run(["codex", "exec", "-s", "read-only", "-C", str(d), "--skip-git-repo-check", "--json", "-"], input=task, capture_output=True, text=True, timeout=560)
    (d / "log.jsonl").write_text(p.stdout)
    saved = []
    for l in p.stdout.splitlines():
        try: i = json.loads(l).get("item", {})
        except ValueError: continue
        if i.get("type") != "mcp_tool_call" or i.get("status") != "completed" or not i["tool"].endswith(("generate_audio", "extend_audio")): continue
        seed = i["arguments"].get("seed")
        for c in (i.get("result") or {}).get("content", []):
            if c.get("type") != "resource_link" or not c["name"].endswith(".wav") or seed not in seeds: continue
            url = c["_meta"]["openai/downloadUrl"]
            if not (url.startswith("https://") and urlparse(url).hostname.endswith(".oaiusercontent.com")): continue
            try: data = urllib.request.urlopen(url, timeout=60).read()
            except Exception as e: print(name, seed, "download failed", type(e).__name__); continue
            if data[:4] == b"RIFF" and len(data) == c.get("size", len(data)):
                (raw / f"{name}-{seeds.index(seed) + 1}.wav").write_bytes(data); saved.append(seed)
    return f"{name}: {len(set(saved))} of {count}" + ("" if len(set(saved)) == count else " | " + p.stdout[-600:])

if __name__ == "__main__":
    todo = [j for j in jobs if not sys.argv[1:] or j[0] in sys.argv[1:]]
    if sys.argv[1:] == ["list"]: [print(j[0], j[1], j[2], j[3][:60], j[4]) for j in jobs]; sys.exit()
    with ThreadPoolExecutor(5) as pool:
        for r in pool.map(run, todo): print(r, flush=True)
