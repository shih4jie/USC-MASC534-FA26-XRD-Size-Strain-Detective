"""Check pinned project assets without reading cloud-only placeholders.

Uses only Python's standard library. Content reads and metadata inventory run
in bounded child processes. File sizes are logical sizes, never downloaded-byte
counts. This is a scoped local-availability/integrity check, not an ML benchmark.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATALESS = 0x40000000  # macOS SF_DATALESS; absent on other platforms.
PINNED = {
    "third_party/LPA-NN/Spinel/CNN.hdf5": (96413984, "6efd1ed8a8e28861195c0b59de1c3986db60f808055049762682b6ddcad93edc"),
    "third_party/LPA-NN/Spinel/normL.class": (381, "2295185620e3ccbb977636af23c2fdaad8f2769f3139e7b4f8bf5c7a7bb7bb62"),
    "third_party/LPA-NN/Spinel/data.npz": (10585278, "80684b441b253fd80b7c115c8213e7084eb6c7575d3d41a7c32094e715d15d26"),
    "data/nist_srm1979/srm_1979_cifs_20201110a.zip": (9538231, "1642638f56c36d7fd77929762638b794f3d3684e9bdc69301fc09496881d9544"),
    "data/nist_srm1979/5866_15_nm_022.cif": (5466502, "f8d5bea980a8f0b8d3bf0bc6a3b1617eb4d88d50980b81f7bf731f797d1d6f4b"),
    "examples/nist_srm1979_5866_experimental.csv": (1390997, "be2a29afa3d5438d26ddeb7b9366ec59997fb74b952901315c8046396c9a65c3"),
}
TEACHING = ["synthetic_40nm_gaussian", "multi_peak_gaussian_synthetic", "multi_peak_lorentzian_synthetic"]
EXCLUDED_DIRECTORIES = {
    ".git", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".cache", ".mplconfig", "node_modules", "tmp",
}

CONTENT_WORKER = r'''
import hashlib,json,sys,zipfile
from pathlib import Path
p=Path(sys.argv[1]); s=p.stat()
if getattr(s,'st_flags',0)&0x40000000:
 print(json.dumps({'cloud_only':True})); sys.exit(0)
h=hashlib.sha256()
with p.open('rb') as f:
 for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
r={'sha256':h.hexdigest(),'cloud_only':False}
if p.suffix.lower() in ('.zip','.npz'):
 with zipfile.ZipFile(p) as z:
  r.update(zip_crc_valid=z.testzip() is None,archive_members=len(z.namelist()))
print(json.dumps(r))
'''

INVENTORY_WORKER = r'''
import json,os,stat,sys
from pathlib import Path
root=Path(sys.argv[1]); excluded=set(json.loads(sys.argv[2]))
files=[]; errors=[]; symlinks=[]
def error(exc): errors.append({'path':str(exc.filename),'reason':str(exc)})
for directory,dirs,names in os.walk(root,topdown=True,followlinks=False,onerror=error):
 kept=[]
 for name in sorted(dirs):
  p=Path(directory)/name
  if name in excluded: continue
  if p.is_symlink(): symlinks.append(str(p.relative_to(root))); continue
  kept.append(name)
 dirs[:]=kept
 for name in sorted(names):
  p=Path(directory)/name
  try:
   s=p.lstat()
   if stat.S_ISLNK(s.st_mode): symlinks.append(str(p.relative_to(root))); continue
   if stat.S_ISREG(s.st_mode):
    files.append({'path':str(p.relative_to(root)),'logical_bytes':s.st_size,'cloud_only':bool(getattr(s,'st_flags',0)&0x40000000)})
  except OSError as exc: error(exc)
cloud=[r for r in files if r['cloud_only']]
sample=[]
for name in ['numpy/__init__.py','scipy/stats/__init__.py','streamlit/__init__.py','pytest/__init__.py','tensorflow/__init__.py']:
 p=root/'.venv/lib/python3.12/site-packages'/name
 try:
  s=p.stat(); sample.append({'path':name,'exists':True,'logical_bytes':s.st_size,'cloud_only':bool(getattr(s,'st_flags',0)&0x40000000)})
 except FileNotFoundError: sample.append({'path':name,'exists':False})
 except OSError as exc: error(exc)
print(json.dumps({'status':'completed','regular_file_count':len(files),
 'total_logical_bytes':sum(r['logical_bytes'] for r in files),
 'cloud_only_file_count':len(cloud),'cloud_only_logical_bytes':sum(r['logical_bytes'] for r in cloud),
 'cloud_only_files':cloud,'symlinks_not_followed':symlinks,'metadata_errors':errors,
 'excluded_directory_names':sorted(excluded),'project_venv_sample':sample,
 'interpretation':'Logical size is not downloaded bytes. Unflagged files are not thereby content-verified. Symlinks are not followed.'}))
'''


def now_local():
    return datetime.now(ZoneInfo("America/Los_Angeles")).isoformat()


def run_worker(code, arguments, timeout):
    proc = subprocess.run([sys.executable, "-c", code, *map(str, arguments)],
                          capture_output=True, text=True, timeout=timeout)
    if proc.returncode:
        raise RuntimeError(proc.stderr.strip()[-500:] or f"Worker exited {proc.returncode}.")
    return json.loads(proc.stdout)


def prior_history(path, timeout):
    """Preserve earlier verified evidence, separately from current residency."""
    if not path.exists():
        return [], None
    if getattr(path.stat(), "st_flags", 0) & DATALESS:
        raise RuntimeError("Existing report is cloud-only; refusing to overwrite unread historical evidence.")
    previous = run_worker("import json,sys;from pathlib import Path;print(Path(sys.argv[1]).read_text())", [path], timeout)
    history = list(previous.get("verification_history", []))
    current = previous.get("current_snapshot", previous)
    if current.get("all_pinned_assets_verified"):
        snapshot = {
            "checked_at_local": current["checked_at_local"],
            "all_pinned_assets_verified": True,
            "pinned_assets": [r for r in current["critical_assets"] if r["path"] in PINNED],
            "meaning": "Historical SHA-256/ZIP-CRC verification; not a claim of current local residency or ML accuracy.",
        }
        if not any(r.get("checked_at_local") == snapshot["checked_at_local"] for r in history):
            history.append(snapshot)
    return history, current.get("checked_at_local")


def check_asset(relative, timeout, expected=None):
    path = ROOT / relative
    result = {"path": relative, "data_kind": "pinned_reference" if expected else "synthetic"}
    if expected:
        result.update(expected_bytes=expected[0], expected_sha256=expected[1])
    try:
        stat = path.stat()
        result.update(bytes=stat.st_size, cloud_only=bool(getattr(stat, "st_flags", 0) & DATALESS))
        if result["cloud_only"]:
            result.update(status="pending_download", reason="Cloud-only placeholder; no content read attempted. Logical size is not completion evidence.")
        elif expected and stat.st_size != expected[0]:
            result.update(status="failed", reason="Logical size does not match the pinned asset.")
        else:
            content = run_worker(CONTENT_WORKER, [path], timeout)
            result.update(content)
            if content.get("cloud_only"):
                result.update(status="pending_download", reason="File became cloud-only before verification; no content read attempted.")
            elif expected:
                result["status"] = "verified" if content["sha256"] == expected[1] and content.get("zip_crc_valid", True) else "failed"
                if result["status"] == "failed":
                    result["reason"] = "SHA-256 or ZIP-member CRC differs from pinned evidence."
            else:
                result["status"] = "readable_unpinned"
    except FileNotFoundError:
        result["status"] = "missing"
    except subprocess.TimeoutExpired:
        result.update(status="pending_download", reason="Bounded content read timed out; current content availability is unverified.")
    except (OSError, RuntimeError, ValueError) as exc:
        result.update(status="failed", reason=str(exc))
    result["checked_at_local"] = now_local()
    return result


def check(output=None, timeout=20, inventory_timeout=30):
    output = Path(output) if output else ROOT / "validation/results/download_integrity.json"
    history, previous_time = prior_history(output, timeout)
    started = now_local()
    assets = [check_asset(relative, timeout, expected) for relative, expected in PINNED.items()]
    teaching = [check_asset(f"examples/{name}.csv", timeout) for name in TEACHING]
    try:
        inventory = run_worker(INVENTORY_WORKER, [ROOT, json.dumps(sorted(EXCLUDED_DIRECTORIES))], inventory_timeout)
    except (subprocess.TimeoutExpired, RuntimeError, ValueError) as exc:
        inventory = {"status": "incomplete", "reason": f"Bounded metadata inventory did not complete: {exc}",
                     "excluded_directory_names": sorted(EXCLUDED_DIRECTORIES)}
    current = {"checked_at_local": started, "finished_at_local": now_local(),
               "critical_assets": assets, "teaching_examples": teaching,
               "all_pinned_assets_verified": all(r["status"] == "verified" for r in assets),
               "metadata_inventory": inventory}
    report = {"schema_version": 2, "project_root": str(ROOT), "python_executable": sys.executable,
              "scope": "Six pinned Spinel/NIST assets; three unpinned synthetic examples; recursive project metadata excluding caches, .git, .venv and generated tmp intermediates; five .venv source-file metadata samples. Not an entire filesystem audit or ML accuracy validation.",
              "content_read_timeout_s": timeout, "metadata_inventory_timeout_s": inventory_timeout,
              "previous_report_checked_at_local": previous_time, "current_snapshot": current,
              "verification_history": history,
              "interpretation": "Historical verified downloads may subsequently be evicted to cloud-only placeholders. Current pending_download means local content is not verified available, not that an active transfer or progress percentage is known. Logical sizes never represent downloaded-byte progress."}
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(report, indent=2) + "\n")
    temporary.replace(output)
    print(json.dumps({"report": str(output), "current_all_pinned_assets_verified": current["all_pinned_assets_verified"],
        "current_assets": [{"path": r["path"], "status": r["status"]} for r in assets],
        "historical_complete_checks": [h["checked_at_local"] for h in history],
        "metadata_inventory_status": inventory["status"],
        "project_regular_files": inventory.get("regular_file_count"),
        "project_total_logical_bytes": inventory.get("total_logical_bytes"),
        "project_cloud_only_files": inventory.get("cloud_only_file_count")}, indent=2), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Report path; defaults to validation/results/download_integrity.json.")
    parser.add_argument("--timeout-seconds", type=float, default=20)
    parser.add_argument("--inventory-timeout-seconds", type=float, default=30)
    args = parser.parse_args()
    if not 0 < args.timeout_seconds <= 60 or not 0 < args.inventory_timeout_seconds <= 60:
        parser.error("Timeouts must be greater than zero and at most 60 seconds.")
    try:
        check(args.output, args.timeout_seconds, args.inventory_timeout_seconds)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(2, f"Download check could not preserve/read its prior report: {exc}\nNo completeness claim was made.\n")


if __name__ == "__main__":
    main()
