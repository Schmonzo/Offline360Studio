# Changelog

## 1.0.6 (2026-12-16)

- Enforce CSP on the portable server by default, with the same explicit diagnostic override as the main application.
- Close migration test database connections explicitly to eliminate SQLite resource warnings.
- Manual raster/vector map and GPX compatibility verification deferred to the next release.

- Correct mirrored Tiny Planet projection by adjusting horizontal handedness for the opposite stereographic pole; Rabbit Hole remains unchanged.

- Enforce CSP on the main application by default, with an explicit diagnostic report-only environment override.
- Normalize the runtime root for Windows media removal and deny HTTP access to removed files.

- Add single and bulk media removal with confirmation, recoverable file quarantine and database relationship cleanup.

- Correct panorama viewer lifecycle by destroying the owning Marzipano viewer and disabling unnecessary scene fade when creating a fresh viewer.

- Add local 360 favicons and names for dynamically generated form controls.

- Introduce report-only Content Security Policy on both local HTTP servers and move portable viewer startup into an external local script for compatibility validation.

- Harden portable server host and origin checks, restrict media responses to permitted file types within the media root, reject encoded GPX DTD declarations, and update the application brand mark.

- Add an accessible application information dialog with live version display, MIT license, local changelog and third-party notices, and an optional GitHub link.

- Add a manually dispatched cloud release workflow with separate read-only build and environment-gated publication jobs, draft uploads and downloaded asset hash verification.

- Modernize CI actions to native Node.js 24 and pin each action to its verified upstream release commit.

- Add Windows CI for pushes, pull requests and manual runs, with dependency audits, verified standalone builds and downloadable artifacts.

- Add a guarded release publication script with dry-run support, fresh standalone builds, checksum validation and draft-first uploads.

- Add a repeatable Windows development setup with explicit opt-in installation, hash-verified dependencies and regression tests.

- Require a reviewed SHA-256 wheel lock and successful dependency audit for standalone builds.

- Address dependency audit findings by pinning Pillow 13.0.0 and Werkzeug 3.1.9 and requiring Go 1.27.5 (GO-2026-7052, GO-2026-7038); repeat audit and build verification passed.

- Update MarkupSafe to 3.0.4 for Python development environment compatibility.
- Add a guarded development synchronization script.
- Add an opt-in dependency vulnerability audit for pinned Python requirements and Go source, with local reports and fail-closed checks.
- Upgrade the Windows embedded runtime to CPython 3.15.3 and use a pinned, SHA-256-verified pip 26.3.1 wheel for build-time dependency installation.

## 1.0.5 (2026-12-15)

- Unique thumbnail names derived from relative media paths.
- Restore rollback files reside beside their targets and survive incomplete rollback.
- Local API host and browser origin checks; response security headers.
- Serialize media uploads with restore operations.
- Validate media update JSON types.
- Add regression tests.

- Process-scoped API token for mutating requests; browser and smoke-test integration.
- Endpoint-specific HTTP request size limits.

- License original project code under MIT; preserve third-party licenses.

Windows standalone release build and package verification completed.

- Pin pip bootstrap to the upstream pip 25.1.1 commit and its SHA-256.
