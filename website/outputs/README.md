# Recorded SUMO results for Categories 1–5

**[Download the archive of Categories 1–4 from Google Drive](https://drive.google.com/drive/folders/1lcx9uZGRGfoAZlzso9htaSYAHnhKGu3b?usp=drive_link)**

Choose `SUMO_tum_ciktilar_hafta1-4_2026-12-21.zip` (about 26.9 GB). Extract it with a ZIP64-compatible tool.
The extracted data uses about 36.9 GB. Allow about 75 GB of free space if you keep the ZIP and build all vehicle replays.

Copy the four folders `hafta1` to `hafta4` (one per category) and the optional `ekler` folder from inside `SUMO_tum_ciktilar_hafta1-4`
into this directory. Keep this README. The installed layout should look like this.

```text
website/outputs/
├── README.md
├── hafta1/outputs/1.7/uncontrolled_s4/manifest.json
├── hafta2/outputs/2.4_M/uncontrolled_s1/manifest.json
├── hafta3/outputs/3.3/uncontrolled_s1/manifest.json
├── hafta4/outputs/4.6_pred/predictive_s1/manifest.json
├── hafta5/outputs/5.1/uncontrolled_s1/manifest.json      (optional, not in the ZIP)
└── ekler/
```

You can also extract the ZIP directly here and leave the original `SUMO_tum_ciktilar_hafta1-4` folder in place.
On Windows, a short path such as `C:\traffic` helps avoid long file names. If the archive is already
extracted elsewhere, set `ESKISEHIR_ARCHIVE_ROOT` to the folder containing the `haftaN` folders.

From [the website directory](../README.md), run `setup.bat` once, then `start-site.bat`.
The [dashboard](http://localhost:5173/simulation/) should display **747 runs across 113 scenarios**, or 983 runs across 145 scenarios with Category 5.

Category 5 can be simulated again on a computer with SUMO 1.28 (about 5 hours, 40 GB). From `simulation/sumo-eskisehir-road/`:

```text
python src/run_batch.py "5.*" --seeds 1-10 --output-dir ../../website/outputs/hafta5/outputs
python src/run_batch.py "sweep5/*" --seeds 1-3 --output-dir ../../website/outputs/hafta5/outputs
```


The data folders and generated animation files stay out of Git.
