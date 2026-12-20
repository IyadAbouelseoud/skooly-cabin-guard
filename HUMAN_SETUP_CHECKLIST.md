# Human Setup Checklist — Before Claude Builds on Hardware

This checklist separates what the agent can prepare from what a human must authenticate, install, inspect or physically connect.

## A. Windows laptop and coding environment

- [ ] Install the current Arduino App Lab build for your OS. The live KAUST page explicitly asks participants to pre-install it.
- [ ] Open App Lab and sign in to your Arduino account.
- [ ] Install Git for Windows and verify `git --version`.
- [ ] Install Claude Code using Anthropic's official native Windows PowerShell installer. Open a new PowerShell window and verify `claude --version` and `claude doctor`.
- [ ] Verify the account has Claude Code access. If the interface/plan does not expose Code, resolve account entitlement before relying on it for the project.
- [ ] Install GitHub CLI and run `gh auth status` after authenticating. Keep the repo private during development.
- [ ] Install Python only if needed by host-side tools/tests; prefer a supported current Python version and a project virtual environment.
- [ ] Install Node.js LTS only if you intend to use the optional Edge Impulse CLI uploader. The App Lab integration itself is the first-choice path.
- [ ] Install Blender only if the core app is already stable or you have a dedicated team member for the 3D asset.

Official Claude Code Windows install instructions: https://code.claude.com/docs/en/overview  
Official Arduino App Lab download and docs: https://docs.arduino.cc/software/app-lab

## B. Accounts and connections

- [ ] Arduino account works in App Lab.
- [ ] Edge Impulse Studio account is ready; authorize App Lab's integration when it asks. This cloud account is used for model training/management, not runtime inference.
- [ ] GitHub account works through `gh` or an approved GitHub MCP server.
- [ ] Qualcomm AI Hub is optional. Do not spend setup time here until QRB2210 target/runtime support is confirmed.
- [ ] Do not put access tokens/passwords in project files, screenshots, or chat messages.

## C. Skooly source assets

- [ ] Provide Skooly's current logo/product image.
- [ ] Provide one clean boarding/alighting or school dashboard screen with all personal/student data removed.
- [ ] Provide the original INJAZ award image/document if available.
- [ ] Provide original Skooly test logs only for metrics you can verify independently. Do not use the inconsistent 92%/89% emergency accuracy values called out in the concept PDF.

## D. Optional smoke/gas sensor — do not connect yet

- [ ] Photograph the module front and back.
- [ ] Record the manufacturer and exact model number printed on the PCB/sensor.
- [ ] Obtain the datasheet.
- [ ] Record supply voltage, heater/current draw, analog output range, digital output level/type, warm-up and calibration method.
- [ ] Have the hardware reviewer check safe connection to UNO Q/STM32 3.3V inputs before any wire is attached.
- [ ] If the signal cannot be safely conditioned using verified parts, leave it disconnected for the hackathon.

## E. Data capture

- [ ] Use consenting adult volunteers only; no children or real student data.
- [ ] Use a controlled mock-cabin setup and capture seat/aisle/floor, posture, distance, lighting and occlusion variations.
- [ ] Keep raw images/videos outside Git.
- [ ] If training through Edge Impulse cloud, approve only de-identified and consented samples.
- [ ] Document dataset source/license, capture sessions, labels, split strategy and checksums.

## F. Before leaving for KAUST

- [ ] Run the simulation end-to-end on the laptop.
- [ ] Download the selected model and Brick assets to the board if physical test hardware becomes available.
- [ ] Run the app once online so its first-run container/model assets are cached.
- [ ] Verify startup after a reboot and offline run with no WAN but local access retained.
- [ ] Save a local backup of the repo, app release `.ard`, model metadata, slides, demo video and Project Hub text.
- [ ] Prepare a quick-start sheet for board power, hub, camera, Qwiic chain and restart steps.
- [ ] Pack laptop, charger, USB-C cable, any approved mounting/test materials, and a backup local demo video.

## G. Safe order when the kit arrives

1. Inspect kit and compare all 12 official items against the BOM.
2. Power UNO Q with the official supply and verify OS/App Lab.
3. Connect camera through the hub and verify UVC detection.
4. Connect and test each Modulino one at a time.
5. Chain sensors and verify unique I2C responses.
6. Test Buzzer, Pixels and Vibro.
7. Verify Bridge with a tiny ping/sensor snapshot.
8. Run local vision inference.
9. Connect policy engine and local UI.
10. Run failure tests and offline mode.
11. Only then consider optional smoke sensor after electrical approval.
