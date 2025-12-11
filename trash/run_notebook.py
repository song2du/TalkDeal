import os
import subprocess


# Set Kanana credentials from user-provided details
os.environ["KANANA_API"] = "***REMOVED***"
os.environ["KANANA_BASE_URL"] = "***REMOVED***"

# Load dot env if present
try:
    from dotenv import load_dotenv
    load_dotenv()
    # Ensure they are set if dotenv didn't overwrite them or if they were missing
    if not os.environ.get("KANANA_API"):
        os.environ["KANANA_API"] = "***REMOVED***"
except ImportError:
    pass

# Paths relative to project root (cwd is the TalkDeal directory)
notebook_path = os.path.join("data", "TalkDeal_experiment.ipynb")
output_filename = "executed_fixed3.ipynb"
output_dir = os.path.join("data")

print(f"Running notebook with KANANA_API={'*' * 5}")
print(f"Running notebook with KANANA_BASE_URL={os.environ.get('KANANA_BASE_URL')}")

# Execute the notebook with nbconvert, specifying output directory to avoid duplicate paths
subprocess.run([
    "jupyter",
    "nbconvert",
    "--to",
    "notebook",
    "--execute",
    notebook_path,
    "--output",
    output_filename,
    "--output-dir",
    output_dir,
    "--allow-errors",
], check=True, env=os.environ)
