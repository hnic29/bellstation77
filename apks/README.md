# apks

Optional folder for cloud-gaming app files that some boxes cannot get from the Play Store
(Amazon Luna, Boosteroid). `tools/sideload.py` looks here first, then in your Downloads folder,
checks each file is genuinely signed by the app's maker, and installs it on the box.

No app files are stored in this repository. Download them once from APKMirror
(the setup script prints the links) and drop them in here or in Downloads.
