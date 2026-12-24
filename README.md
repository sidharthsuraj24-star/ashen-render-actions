# Ashen Render Actions

Runs Ashen Engine Core v0.1.0rc6 (nkieswetter/ashen-engine, Apache-2.0) on a
GitHub-hosted Windows runner and uploads the rendered PNG as a workflow artifact.

Trigger: Actions tab → "Ashen render" → Run workflow → pick a scene.

The workflow downloads the named release ZIP, verifies its exact size
(2,677,544 bytes) and SHA-256 against the official fingerprints at
ashenengine.com before extraction, installs pinned dependencies on Python 3.14,
runs the Ashen doctor OpenGL check, renders, and uploads the artifact.

Note: GitHub-hosted Windows runners have no real GPU; OpenGL may fall back to
software rendering or fail the doctor step. Local rendering is faster and reliable.
