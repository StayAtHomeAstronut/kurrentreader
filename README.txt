KurrentReader - installer build kit (only for whoever BUILDS the installer; end users just get KurrentReader-Setup.exe)

Option A - no local setup (GitHub builds it for you):
  1. Create a GitHub repo, upload everything in this zip (keep the folder structure, including .github and models).
  2. Repo > Actions > "Build Windows installer" > Run workflow.
  3. When it finishes (~15-25 min), download KurrentReader-Setup from the run's Artifacts.
     (Push a tag like v1.0 instead and it is published as a Release with a public download link.)

Option B - on any Windows PC: install Python 3.12 + Inno Setup 6, double-click build.bat.
The output installer\KurrentReader-Setup.exe is the only file other machines need.
