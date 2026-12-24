# Recorded SUMO results for Weeks 1–4

**[Download the four-week archive from Google Drive](https://drive.google.com/drive/folders/1lcx9uZGRGfoAZlzso9htaSYAHnhKGu3b?usp=drive_link)**

Choose `SUMO_tum_ciktilar_hafta1-4_2026-12-21.zip` (about 26.9 GB). Extract it with a ZIP64-compatible tool.
The extracted data uses about 36.9 GB. Allow about 75 GB of free space if you keep the ZIP and build all vehicle replays.

Copy the four week folders and the optional `ekler` folder from inside `SUMO_tum_ciktilar_hafta1-4`
into this directory. Keep this README. The installed layout should look like this.

```text
website/outputs/
├── README.md
├── hafta1/outputs/1.7/uncontrolled_s4/manifest.json
├── hafta2/outputs/2.4_M/uncontrolled_s1/manifest.json
├── hafta3/outputs/3.3/uncontrolled_s1/manifest.json
├── hafta4/outputs/4.6_pred/predictive_s1/manifest.json
└── ekler/
```

You can also extract the ZIP directly here and leave the original `SUMO_tum_ciktilar_hafta1-4` folder in place.
On Windows, a short path such as `C:\traffic` helps avoid long file names. If the archive is already
extracted elsewhere, set `ESKISEHIR_WEEKS_ROOT` to the folder containing the four weeks.

From [the website directory](../README.md), run `setup.bat` once, then `start-site.bat`.
The [dashboard](http://localhost:5173/simulation/) should display **747 runs across 113 scenarios**.
The data folders and generated animation files stay out of Git.
