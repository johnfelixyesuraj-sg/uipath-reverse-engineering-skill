# How to upload this package to GitHub

Two ways to do it. Use Option A if you do not work with Git on the command line.

## Before you start

- A GitHub account, and permission to create a repository (personal or in your organisation).
- This folder, unzipped: `uipath-reverse-engineering-skill`.
- Decide **private or public**. Start private. Make it public only after you have added a licence file and
  confirmed nothing in the package is confidential.
- The package contains no client files. Keep it that way: never add real process packages, generated
  deliverables or the `fixtures/` folder (the `.gitignore` already excludes `fixtures/` and `_RE_TOOLS/`).

## Option A: GitHub website (no Git needed)

1. Sign in at github.com and click **New repository** (the **+** menu, top right).
2. Repository name: `uipath-reverse-engineering-skill`. Add a short description. Choose **Private**.
   Leave "Add a README", ".gitignore" and "licence" unticked; the package already has its own.
3. Click **Create repository**.
4. On the new repository's page, click **uploading an existing file**.
5. Open the unzipped `uipath-reverse-engineering-skill` folder on your computer, select everything
   **inside** it (the folders `dist`, `docs`, `tests`, `uipath-reverse-engineering` and the files
   `README.md`, `CHANGELOG.md`, `UPLOAD_TO_GITHUB.md`, `.gitignore`) and drag it into the browser window.
   Drag the contents, not the outer folder, so `README.md` ends up at the top level of the repository.
6. Wait until all files are listed. Check that the folder structure was kept
   (for example `uipath-reverse-engineering/scripts/re_intake.py`).
7. Commit message: `Add UiPath reverse-engineering skill v1.2.0`. Click **Commit changes**.

Note: files whose names start with a dot (`.gitignore`) may be hidden in your file explorer. Turn on
"show hidden files" before selecting, or add `.gitignore` afterwards with **Add file > Create new file**.

## Option B: Git command line

1. Create an empty repository on github.com as in steps 1 to 3 above. Copy its URL.
2. In a terminal, go into the unzipped folder and run:

```
cd uipath-reverse-engineering-skill
git init
git add .
git commit -m "Add UiPath reverse-engineering skill v1.2.0"
git branch -M main
git remote add origin https://github.com/<your-account>/uipath-reverse-engineering-skill.git
git push -u origin main
```

Git will ask you to sign in the first time. Use your browser sign-in or a personal access token; GitHub no
longer accepts an account password on the command line.

## After the upload

1. **Check the result.** The repository page should show `README.md` rendered, and these folders:
   `dist`, `docs`, `tests`, `uipath-reverse-engineering`.
2. **Add a licence** if the repository will be shared outside your team: **Add file > Create new file**,
   name it `LICENSE`, and pick a template.
3. **Tag the version** (optional): **Releases > Create a new release**, tag `v1.2.0`, and attach
   `dist/uipath-reverse-engineering.zip` so people can download the installable skill directly.
4. **Give access:** **Settings > Collaborators** (or your organisation's team settings).

## Updating later

When the skill changes:

1. Replace `uipath-reverse-engineering/SKILL.md` and the three files in `uipath-reverse-engineering/scripts/`.
   They must stay identical in code: `SKILL.md` embeds the same scripts.
2. Rebuild the installable ZIP so it contains the skill folder at its top level:

```
zip -r dist/uipath-reverse-engineering.zip uipath-reverse-engineering -x '*__pycache__*'
```

3. Add an entry to `CHANGELOG.md`, then commit and push (Option B) or upload the changed files (Option A,
   **Add file > Upload files**; uploading a file with the same name replaces it).

## Installing the skill from the repository

Download `dist/uipath-reverse-engineering.zip`, then in the Claude app: **Customize > Skills > + > Create
skill > Upload a skill**. Full instructions are in `docs/UiPath_Reverse_Engineering_Skill_Guide.pdf`.
