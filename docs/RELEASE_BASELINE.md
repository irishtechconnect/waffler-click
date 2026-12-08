# Initial public source baseline

This repository snapshot was assembled from the Waffler Clean v3 application package that was deployed to the cPanel production app and passed the deployment script's Python 3.12 syntax and Waffler integrity checks. The snapshot includes the app source files from that verified release, the WSGI adapter, pinned runtime dependencies, Waffler brand assets, and deployment documentation.

Historical patch scripts and older pre-Waffler files are intentionally not included: they are superseded implementation artifacts, not part of the current application runtime. Production environment variables, API keys, database contents, logs, backups, and hosting-account private data are not included.

The repository's GitHub Actions smoke workflow is new repository scaffolding; it should be run on GitHub after publication. Local Python compilation and Bash syntax checks were performed during packaging. The test suite itself could not be executed in this packaging environment because Flask dependencies were not installed there.
