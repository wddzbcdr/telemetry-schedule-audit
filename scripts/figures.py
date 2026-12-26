"""Redraw manuscript Figures 2–6 from saved inputs in a fresh directory."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1] / "Online_Resource_1"
a, c, e, f = [next(root.glob(k + "_*")) for k in "ACEF"]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("destination", type=Path)
out = parser.parse_args().destination.resolve()
out.mkdir(parents=True, exist_ok=False)

with tempfile.TemporaryDirectory() as td:
    tmp = Path(td)
    def run(script, *args):
        env = dict(os.environ, MPLCONFIGDIR=str(tmp/"cache"), MPLBACKEND="Agg")
        subprocess.run([sys.executable,"-B",script,*args], cwd=tmp, env=env, check=True)

    run(e/"code/plot_protocol.py",out/"Figure_2")
    src = a/"plot_sources"
    for n in ["imputation90_summary.csv","imputation72_summary.csv","burn16_summary.csv","plot_preprocessing.py"]:
        shutil.copyfile(src/n, tmp/n)
    run(tmp/"plot_preprocessing.py")
    for ext in (".png",".pdf"):
        shutil.copyfile(tmp/("figure4-preprocessing-sensitivity"+ext),out/("Figure_3"+ext))
    for sub, original, name in [
        ("rca_calibration_oracle162_v1","S22_calibration_between_masks.csv","between_masks.csv"),
        ("rca_warm_state162_v1","S39_paired_policy_summary.csv","paired_policy_summary.csv")]:
        (tmp/sub).mkdir()
        shutil.copyfile(c/original,tmp/sub/name)
    run(src/"plot_core_mechanism.py",tmp,out/"Figure_4")
    run(e/"code/plot_geometry_with_full.py",e/"results/input_geometry.csv",out/"Figure_5")
    run(f/"plot_phases.py",out)
for i in range(2,7):
    for suffix in (".png",".pdf"):
        if (out/f"Figure_{i}{suffix}").stat().st_size < 100:
            raise ValueError(f"Missing output for Figure {i}")
print("PASS  five figures, each as PDF and PNG")
