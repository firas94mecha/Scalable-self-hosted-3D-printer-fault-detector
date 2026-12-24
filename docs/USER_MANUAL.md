# 3D Printer Fault Detector — User Manual

[English](USER_MANUAL.md) | [Русский](USER_MANUAL.ru.md)

**Community Edition · v1.0.0 · First-time installation and everyday use**

Welcome! This guide takes you from an empty workbench to your first monitored print. You do not need to write code, learn ROS or edit configuration files.

> **Release preparation:** this is the manual for the planned v1.0.0 release. The maintainer validated the combined candidate archive on a fresh Ubuntu 24.04.5 LTS Desktop VM in VirtualBox, including installation and detector commissioning, followed by same-version reinstallation and local backup/recovery. The reference hardware has passed maintainer testing; independent reproduction remains unverified. The final archive and redistribution remain subject to release clearance. See the [acceptance record](release-acceptance-v1.0.0.md).

## Your first setup at a glance

**Start here:** get the files → build the detector → install the computer app → upload the ESP32 program → run the five-step wizard → mount and test → start monitoring → start your print.

Already have an assembled detector and Ubuntu? Start at Chapter 4, then skip the mechanical assembly in Chapter 5. Check the wiring in Chapter 6 before applying power. For a first installation, leave optional printer control and Telegram off until basic monitoring works. Chapters 11 and 18 are optional, and Chapter 15 contains settings you can leave unchanged.

## Contents

1. [What does it do?](#1-what-does-it-do)
2. [What you need](#2-what-you-need)
3. [Prepare your computer](#3-prepare-your-computer)
4. [Download the files](#4-download-the-files)
5. [Build the detector](#5-build-the-detector)
6. [Connect the wires safely](#6-connect-the-wires-safely)
7. [Install the application](#7-install-the-application)
8. [Program the ESP32-CAM](#8-program-the-esp32-cam)
9. [Open the application](#9-open-the-application)
10. [Set up your first detector](#10-set-up-your-first-detector)
11. [Set up Telegram (optional)](#11-set-up-telegram-optional)
12. [Mount the detector and check it](#12-mount-the-detector-and-check-it)
13. [Monitor your first print](#13-monitor-your-first-print)
14. [What to do when something goes wrong](#14-what-to-do-when-something-goes-wrong)
15. [Everyday use and more detectors](#15-everyday-use-and-more-detectors)
16. [Fix common problems](#16-fix-common-problems)
17. [Back up, update or remove the application](#17-back-up-update-or-remove-the-application)
18. [Optional: use a computer without a desktop](#18-optional-use-a-computer-without-a-desktop)
19. [Important limits](#19-important-limits)

---

## 1. What does it do?

A small camera watches your 3D print. Three filament checks help find problems with the plastic thread that enters the printer. Your computer looks for faults and warns you when something is wrong.

The system can detect:

| Problem | What it means |
| --- | --- |
| Spaghetti | Loose, tangled plastic appears instead of the expected printed object. |
| Runout | The filament end has passed the sensor block. Approximately the filament path length between the sensor block and print head remains. |
| Stuck | Filament stops moving when the system has reason to expect movement. |
| Tangle | The filament pulls on the tangle sensor. |

You can receive a warning on your computer, on Telegram or from the detector's buzzer. With a supported, correctly connected Marlin printer, the system can also try to pause a faulty print. **You must decide when it is safe to resume.**

Here is how the equipment works together:

```text
          YOUR 3D PRINTER
                 |
          Camera + sensors
                 |
            ESP32-CAM
                 |
              Wi-Fi
                 |
       YOUR UBUNTU COMPUTER
        Fault Detector app
          |       |      |
       Screen  Telegram  Optional USB control
                         to the 3D printer
```

The detector also contains a light strip and a buzzer. The light turns on when monitoring is active. The app can work without a USB connection to the printer; this is called **monitor-only mode**.

> **Important:** this is an extra monitoring tool, not a safety device. It cannot catch every fault or guarantee that a printer stops. Keep your printer supervised. Never use this system as a reason to ignore a hot, moving or faulty printer. Electrical assembly, testing and printer servicing require appropriate tools and experience.

## 2. What you need

### Your computer and network

- A 64-bit Intel or AMD computer running Ubuntu 24.04 LTS. Windows users can use an Ubuntu virtual machine; see Chapter 3. Native Ubuntu is the tested baseline.
- Internet access for installation. Telegram also needs internet access while in use.
- A trusted, password-protected 2.4 GHz Wi-Fi network that the detector and computer can communicate through. The computer may use a wired connection to the same network. Alternatively, a compatible USB Wi-Fi adapter can provide a hotspot.
- Free storage for the operating system, installation packages and application. A minimum CPU, memory or storage requirement has not yet been established. A dedicated GPU is not needed for the standard CPU installation.
- If you want automatic pause: a compatible Marlin printer and a USB data cable. This guide's tested printer is a Creality Ender 3 V2 with MRiscoC Marlin 2.1.3, `Ender3V2-422-MM`, using printer-managed SD-card jobs at 250000 baud. Do not assume other printers behave identically. Choose monitor-only mode if unsure.

### Shopping list for one detector

Use the camera and sensor block component tables in [Chapter 5](#5-build-the-detector) to prepare the required parts and fasteners. The combined release includes `hardware/BOM/BOM.xlsx` with procurement references. Check part dimensions, ratings and pin arrangements before ordering. In addition to the assembly tables, prepare the 12 V DC supply (reference: 3 A), 12 V LED strip, two lengths of PTFE tubing (3 mm inner / 4 mm outer diameter), 2N2222 transistor, one 330 Ω resistor, one 100 Ω resistor, one 100 kΩ resistor, 28 AWG signal wire, 20 AWG power wire and heat-shrink insulation.

The LED strip length, wire and tube cut lengths, actual component ratings and fit must be checked for your build. The converter's advertised rating is not a measured continuous-current rating. The MOSFET must be checked at the actual 3.3 V gate voltage and LED load. Do not buy an incompatible substitute merely because it looks the same.

### Tools

You need a 3D printer or print service, a slicer, screwdrivers, wire cutters/strippers, soldering tools, a multimeter, a compatible ESP32-CAM USB programmer or USB-to-serial adapter with **3.3 V signal levels**, and a suitable power source. Use KiCad to inspect the wiring drawing and a CAD viewer for the mechanical parts. You do not need to design a circuit board: the reference detector is hand-wired.

## 3. Prepare your computer

Choose **A** if you already have Ubuntu 24.04, **B** for a dedicated computer without Ubuntu, or **C** to keep using Windows.

### A. Ubuntu 24.04 is already installed

1. Sign in to your normal Ubuntu account. You need permission to install software, but you should not sign in as root.
2. Open **Terminal** from the application menu or press **Ctrl+Alt+T**.
3. Copy the following commands into Terminal and press Enter:

```bash
cat /etc/os-release
uname -m
python3 --version
```

Look for Ubuntu 24.04, `x86_64` and Python 3.12. If these do not match, do not attempt to force the installer to work on another operating system.

### B. Install Ubuntu on a dedicated computer

If you do not already know how to install an operating system, use the Windows virtual machine route below or ask an experienced person for help. Installing onto the wrong disk can erase all your files.

1. Back up the computer first. Download the Ubuntu **24.04 LTS Desktop AMD64 ISO** and its checksum files from [the official Ubuntu release page](https://releases.ubuntu.com/releases/24.04/).
2. Verify the ISO against its official SHA-256 checksum. For publisher verification, use Ubuntu's official [signed checksum instructions](https://ubuntu.com/tutorials/how-to-verify-ubuntu).
3. Create a bootable USB installation drive with a trusted USB image writer. Use an empty USB drive; the writer erases its contents. Boot the dedicated computer from this USB drive using its boot menu.
4. Run Ubuntu's graphical installer. Select only the intended installation disk. **Do not choose Erase disk on a computer containing data or Windows you need to keep.** This guide does not cover dual-boot partitioning.
5. Create a normal account, install updates, restart, and remove the installation USB when prompted. Check Ubuntu, CPU architecture and Python using section A.

### C. Windows: run Ubuntu inside a window (virtual machine)

A virtual machine, or VM, is a separate virtual computer running inside Windows. It allows you to keep Windows and run Ubuntu without replacing your operating system. **The combined candidate archive installation and setup were tested successfully by the maintainer using a fresh Ubuntu 24.04.5 LTS Desktop guest.** Native Ubuntu remains the reference baseline; VM compatibility is limited to the tested workflow.

#### Create the virtual machine

1. In Windows, open **Task Manager → Performance → CPU**. Look for **Virtualization: Enabled**. If disabled, follow the computer manufacturer's BIOS/UEFI instructions to enable Intel VT-x or AMD-V.
2. Download and install [Oracle VirtualBox for Windows](https://www.virtualbox.org/wiki/Downloads). Accept only the expected vendor-signed networking and USB drivers. Open VirtualBox Manager and select **New**.

![VirtualBox Manager with New button](assets/vm/virtualbox-manager.png)

3. Download the Ubuntu 24.04 Desktop **AMD64** ISO and `SHA256SUMS` from [Ubuntu](https://releases.ubuntu.com/releases/24.04/). In Windows PowerShell, open Downloads and run `Get-FileHash -Algorithm SHA256 .\YOUR-UBUNTU-ISO.iso`, replacing the example name with the actual ISO filename. Compare the complete hash to the matching official entry; stop if they differ. Verify the signed checksum as described in section B.
4. Name the VM `Fault Detector Ubuntu`, select the ISO, and choose Linux / Ubuntu (64-bit). Disable **Proceed with Unattended Installation** (or select **Skip Unattended Installation**, depending on the VirtualBox version) to follow the graphical Ubuntu installer.

![New Virtual Machine ISO selection](assets/vm/new-vm-iso.png)

*The test screenshot shows VirtualBox auto-detecting Ubuntu 24.10 and unattended installation initially selected. Use the actual Ubuntu 24.04 LTS ISO, select the appropriate Ubuntu 64-bit guest type, and disable unattended installation before continuing.*

5. As a starting point, allocate 4 virtual CPUs, 8 GiB RAM and a 60 GiB dynamically allocated virtual disk, only if your Windows computer has enough spare resources. These are recommended starting values, not measured minimum requirements. Do not attach a physical disk to the VM.

![VM hardware settings](assets/vm/vm-hardware.png)

*The screenshot records an initial 25 GB disk selection; use the recommended 60 GiB rather than treating 25 GB as a validated minimum.*

6. Review the summary and select **Finish**. The new VM appears in VirtualBox Manager.

![VM creation summary](assets/vm/vm-summary.png)

*Example from the test. Check the actual ISO, disable unattended installation and use the recommended disk capacity.*

![Created virtual machine before network and USB configuration](assets/vm/vm-created.png)

*The initial NAT and USB settings shown here are changed below.*

#### Install Ubuntu

1. Start the VM. Choose **Try or Install Ubuntu** in the boot menu.

![Ubuntu boot menu in VirtualBox](assets/vm/ubuntu-boot-menu.png)

2. Follow the Ubuntu graphical installer. The guest normally sees its virtual network adapter as a wired connection, even if Windows connects using Wi-Fi. Select the available wired connection. Install to the VM’s virtual disk, create your account and restart. Remove the ISO when prompted.

![Ubuntu installer wired internet connection](assets/vm/ubuntu-network-install.png)

3. Run the checks in section A. Install normal Ubuntu updates before beginning the Fault Detector installation:

```bash
sudo apt update
sudo apt upgrade
sudo reboot
```

Stay on Ubuntu 24.04 LTS. Do not manually install ROS, PyTorch or other Fault Detector dependencies; the application installer handles those.

#### Configure network and USB access

1. Shut down Ubuntu. In VirtualBox Manager, open **Settings → Network → Adapter 1**. Enable the adapter, select **Bridged Adapter** and choose the Windows network interface connected to your trusted detector network. Prefer a wired interface when possible. Keep **Virtual Cable Connected** enabled and promiscuous mode at its default (**Deny**).

![Bridged Adapter settings in VirtualBox](assets/vm/bridged-network.png)

*Select your own Windows network interface. The example MAC address is hidden.*

2. In **Settings → USB**, enable the USB controller. The test screenshot shows USB 2.0 (OHCI + EHCI). USB 3.0 (xHCI) may also be used if supported by your VirtualBox version and hardware. If additional USB support is required, consult the VirtualBox documentation and applicable licensing. Do not configure filters for unidentified devices.

![VirtualBox USB controller settings](assets/vm/usb-controller.png)

3. Start Ubuntu. Verify internet access in the browser. The Ubuntu guest must be reachable by the ESP32 on the trusted local network. The exact guest IP address will be identified when the wizard requests it.

![Ubuntu desktop running in VirtualBox](assets/vm/ubuntu-desktop.png)

4. Disable automatic sleep in Windows and automatic suspension in Ubuntu (**Settings → Power**) during installation and monitoring. USB programmer attachment is explained in Chapters 7 and 8; optional printer attachment is covered in Chapter 10. Close Windows serial applications before transferring an adapter to Ubuntu.

#### Transfer files from Windows if needed

Downloading the release archive directly inside Ubuntu is simplest. If you have already downloaded it on Windows, use a shared folder instead of depending on drag and drop.

- Install VirtualBox Guest Additions if needed: in Ubuntu run the commands below, then choose **Devices → Insert Guest Additions CD Image** in the running VM. Open the mounted disc and run its Linux installer, or run the second block if it is mounted at the usual path. Reboot after successful installation.

```bash
sudo apt update
sudo apt install build-essential dkms linux-headers-$(uname -r)
```

```bash
cd "/media/$USER"/VBox_GAs_* && sudo sh VBoxLinuxAdditions.run
```

After the installer succeeds, reboot:

```bash
sudo reboot
```

- In **Devices → Shared Folders → Shared Folder Settings**, add your Windows Downloads folder with name `Downloads`, enable Auto-mount, and use Read-only if you only need to copy files into Ubuntu. Enable Make Permanent if you want to keep this share. If access is denied, add your Ubuntu account to `vboxsf`, then log out and back in:

```bash
sudo usermod -aG vboxsf "$USER"
```

Open `/media/sf_Downloads/` in Ubuntu's file manager (the mount path can differ if you chose another name) and copy the archive into Ubuntu's own `~/Downloads/`. Do not extract or install into the Windows shared folder.

If drag and drop reports `VBOX_E_DND_ERROR`, check Guest Additions and **Devices → Drag and Drop → Bidirectional**. Drag and drop may not work in a Wayland session. If necessary, log out and select **Ubuntu on Xorg** from the login screen if available, or use shared folders instead. Do not change security settings to make file transfer work.

The detector must reach the Ubuntu guest's IP address, not the Windows computer's IP or a NAT-only guest address. Bridging may not work on some wireless or managed networks. If you cannot establish a trusted reachable network, use native Ubuntu instead; do not expose ports on the internet. Use the normal CPU installation, not the host's NVIDIA GPU. Keep Windows and the VM awake, and do not pause, restore a snapshot or disconnect USB while monitoring. Verify all features before relying on VM-based monitoring.

## 4. Download the files

Open the project's [GitHub Releases page](https://github.com/firas94mecha/Scalable-self-hosted-3D-printer-fault-detector/releases) in Ubuntu. When the approved v1.0.0 release is available, download **`fault-detector-v1.0.0.tar.gz`** to your Downloads folder.

This single archive contains everything supplied by the project for building, installing and using the detector. You do not need separate server, firmware or hardware downloads, or a clone of the repository. Internet access is still required to install external software dependencies and Arduino tools.

| Included files | Purpose |
| --- | --- |
| `install.sh` and `software/server_ros/` | Computer application, required model and installation tools |
| `software/sensor-client/` | ESP32-CAM firmware |
| `hardware/` | Printable parts, CAD files, wiring drawing and bill of materials (BOM) |
| `docs/USER_MANUAL.md` and `docs/assets/` | This illustrated user manual and its images |

If the final release uses a different filename, use the actual filename from its verified release page and adjust the commands accordingly. Do not use packages or model files from an unknown source.

### Verify the download

Open Ubuntu Terminal and run:

```bash
cd "$HOME/Downloads"
sha256sum fault-detector-v1.0.0.tar.gz
```

Compare the complete SHA-256 hash displayed in Terminal with the hash published on the official release page. They must match exactly. If you copied the archive from Windows, perform this check after copying it to Ubuntu. If the hash does not match or no official checksum is available, stop and obtain the verified release. A checksum checks that your download matches the published value; it does not by itself prove who published it. No separate checksum-file download is necessary when the hash is published on the release page.

Check the archive format, integrity and contents:

```bash
file fault-detector-v1.0.0.tar.gz
gzip -t fault-detector-v1.0.0.tar.gz
tar -tzf fault-detector-v1.0.0.tar.gz
```

The `file` output should include `gzip compressed data`. The `gzip -t` command should succeed silently. If either check fails, or TAR reports `not in gzip format`, stop and obtain the correct archive. Renaming a ZIP or uncompressed TAR to `.tar.gz` does not convert it.

### Extract the release once

The archive should contain a single top-level folder named `fault-detector-v1.0.0/`. Extract it into Ubuntu's own filesystem, not into a Windows shared folder. The following commands refuse to unpack over an existing directory:

```bash
mkdir -p "$HOME/Applications" && cd "$HOME/Downloads" &&
if [ ! -e "$HOME/Applications/fault-detector-v1.0.0" ] &&
   [ ! -L "$HOME/Applications/fault-detector-v1.0.0" ]; then
    tar -xzf fault-detector-v1.0.0.tar.gz -C "$HOME/Applications"
else
    echo 'This folder already exists. Stop and choose a new location.'
fi
```

Open the extracted `fault-detector-v1.0.0` folder in the file manager, inside your home directory's `Applications` folder. Its main contents are organized as follows (other release documentation and legal notices may also be present):

```text
fault-detector-v1.0.0/
├── install.sh
├── software/
│   ├── server_ros/
│   └── sensor-client/
├── hardware/
│   ├── BOM/
│   ├── Electrical-scheme/
│   └── enclosure/
└── docs/
    ├── USER_MANUAL.md
    └── assets/
```

Keep this folder and its internal structure together so the installer and illustrated manual can find their files. All project files are now ready: use `hardware/` in Chapters 5 and 6, run the application installer from the release root in Chapter 7, and use `software/sensor-client/` in Chapter 8. There is no need to extract another project archive.

## 5. Build the detector

Skip this chapter if you already have an assembled reference detector. You still need to check its electrical connections before powering it.

There are three groups of printed parts:

| Group | Purpose |
| --- | --- |
| Camera block | Holds the ESP32-CAM, cooling fan, buzzer and alarm acknowledgment button. |
| Light frame | Holds the 12 V LED strip that lights the print. |
| Sensor block | Holds the filament motion, runout and tangle sensors. |

Navigate to `hardware/enclosure/stl/` in the extracted release folder. The STL files are organized into three folders corresponding to the detector's main assemblies.

Import the following files into your preferred slicer and prepare them for printing:

| Folder | Files to prepare |
| --- | --- |
| `camera-block/` | `Base.STL`, `Pad Fix.STL`, `button.STL` |
| `light-frame/` | `light frame.STL` |
| `sensor-block/` | `Base.STL`, `Connector PTFE to Spring.STL`, `Filament Road 1.STL`, `Filament Road.STL`, `Power Jack Holder.STL`, `TPU.STL`, `Tachometer Wall 1.STL`, `Tachometer Wall 2.STL` |

### Print preparation

The reference BOM specifies PETG and TPU. Use TPU for the flexible roller (`TPU.STL`) and check the material, dimensions, orientation and supports for the remaining parts before printing. Exact slicer settings are not specified. Print and clean the required components, then check their fit. The camera block cover (A2) and sensor block cover (A6) are included in their respective Base.STL files together with the corresponding bases. Separate cover STL files are therefore not required.

### Assembly sequence

Keep the power supply disconnected throughout assembly. Read [Chapter 6 — Connect the wires safely](#6-connect-the-wires-safely) before the electrical steps below. Prepare the inter-block harness before closing either enclosure; use the reference schematic and actual component pinouts, not wire colors alone. Complete the electrical inspection before energizing the finished detector.

- [Camera block](#camera-block)
- [Sensor block](#sensor-block)
- [Light frame](#light-frame)

### Camera block

#### Exploded view

![Camera block exploded view with component identifiers](assets/assembly/camera-block/exploded-view.png)

Use the component IDs in the exploded view together with the table below. The parts listed in each step are those required for that operation.

#### Component identification

| ID | Component | Quantity |
| --- | --- | ---: |
| A1 | Camera block base | 1 |
| A2 | Camera block cover | 1 |
| A3 | Pad Fix | 2 |
| A4 | Acknowledgment button | 1 |
| B1 | Cooling fan | 1 |
| B2 | Active buzzer | 1 |
| B3 | ESP32-CAM | 1 |
| B4 | Antenna assembly | 1 |
| B5 | Microswitch | 1 |
| B6 | Suction cup | 2 |
| F1 | M3 × 8 mm bolt | 4 |
| F2 | M3 Nut | 6 |
| F3 | M3 × 16 mm bolt | 2 |
| F4 | M2 × 8 mm screw | 2 |
| F5 | M2 × 6 mm washer-collar screw | 3 |
| F6 | M3.5 × 6 mm bolt | 4 |
| F7 | M2 × 6 mm screw | 4 |

#### Step 1 — Install the Pad Fix brackets

**Parts:** A1 × 1 · A3 × 2 · F1 × 4 · F2 × 4

Position one Pad Fix bracket (A3) on each side of the camera block base (A1). Secure each bracket using two M3 × 8 mm bolts (F1) and two M3 nuts (F2), as shown. Check that both brackets are positioned at the same distance from the front surface of A1.

![Camera block step 1: Install the Pad Fix brackets](assets/assembly/camera-block/step-01-cad.png)

**Assembly result**

![Camera block step 1: assembled result](assets/assembly/camera-block/step-01-result.jpg)

#### Step 2 — Fit the acknowledgment button and microswitch

**Parts:** A4 × 1 · B5 × 1 · F4 × 2

Follow the numbered sequence: (1) Insert the acknowledgment button (A4) into its opening in the base. (2) Position the microswitch (B5) on the mounting posts behind the button and secure it with two M2 × 8 mm screws (F4). Press the button to confirm that it actuates the switch and returns freely.

![Camera block step 2: Fit the acknowledgment button and microswitch](assets/assembly/camera-block/step-02-cad.png)

**Assembly result**

<img src="assets/assembly/camera-block/step-02-result.jpg" alt="Camera block step 2: assembled result" width="440">

#### Step 3 — Install the antenna connector

**Parts:** B4 antenna assembly (connector and retaining hardware)

Insert the threaded antenna connector (B4.1) through the side opening from inside the camera block. Fit the ring (B4.2) on the inside and the toothed washer (B4.3) and retaining nut (B4.4) on the outside, as shown, then tighten the nut while preventing the connector from turning. Leave the external antenna off until Step 9; avoid twisting its internal cable.

![Camera block step 3: Install the antenna connector](assets/assembly/camera-block/step-03-cad.png)

**Assembly result**

<img src="assets/assembly/camera-block/step-03-result.jpg" alt="Camera block step 3: assembled result" width="440">

#### Step 4 — Fit the fan and buzzer to the cover

**Parts:** A2 × 1 · B1 × 1 · B2 × 1 · F6 × 4

Align the cooling fan (B1) with the large opening and secure it using four M3.5 × 6 mm bolts (F6). Place the active buzzer (B2) at the small opening in the camera block cover (A2), as shown.

![Camera block step 4: Fit the fan and buzzer to the cover](assets/assembly/camera-block/step-04-cad.png)

**Assembly result**

![Camera block step 4: assembled result, view 1](assets/assembly/camera-block/step-04-result-01.jpg)

![Camera block step 4: assembled result, view 2](assets/assembly/camera-block/step-04-result-02.jpg)

#### Step 5 — Make the electrical connections

**Parts:** Camera block components and connecting wires

With power disconnected, follow the wiring instructions in [Chapter 6](#6-connect-the-wires-safely) and the electrical schematic to connect the ESP32-CAM, fan, buzzer, acknowledgment microswitch and antenna cable. Leave at least 60 cm of wiring between the camera and sensor blocks, allowing additional length for your mounting arrangement. Route the harness through the enclosure opening as shown. Verify the converter output before attaching the ESP32-CAM; do not rely on wire colors. The buzzer uses the specified transistor driver, not a direct GPIO power connection.

**Wiring reference photograph**

![Camera block step 5: wiring reference](assets/assembly/camera-block/step-05-wiring.jpg)

#### Step 6 — Mount the ESP32-CAM

**Parts:** B3 × 1 · F5 × 3

Place the ESP32-CAM (B3) inside the base with the lens aligned with the camera opening. Secure the board with three M2 × 6 mm washer-collar screws (F5) at the positions shown. Arrange the wires so they do not obstruct the lens, strain the connectors or interfere with the cover.

![Camera block step 6: Mount the ESP32-CAM](assets/assembly/camera-block/step-06-cad.png)

**Assembly result**

![Camera block step 6: assembled result](assets/assembly/camera-block/step-06-result.jpg)

#### Step 7 — Close the camera block

**Parts:** F7 × 4

Bring the assembled cover against the base, taking care not to trap wires between the two halves. Align the four corner holes and secure the cover using four M2 × 6 mm screws (F7). Check that the fan opening and acknowledgment button remain unobstructed.

![Camera block step 7: Close the camera block](assets/assembly/camera-block/step-07-cad.png)

**Assembly result**

<img src="assets/assembly/camera-block/step-07-result.jpg" alt="Camera block step 7: assembled result" width="440">

#### Step 8 — Attach the suction cups

**Parts:** B6 × 2 · F3 × 2 · F2 × 2

Follow the numbered sequence in the drawing. Insert the stem of each suction cup (B6) into the corresponding Pad Fix bracket (A3), then secure it using an M3 × 16 mm bolt (F3) and an M3 nut (F2), as shown. Repeat for the second cup. Check that the cups are held securely and can contact the mounting surface evenly.

![Camera block step 8: Attach the suction cups](assets/assembly/camera-block/step-08-cad.png)

**Assembly result**

![Camera block step 8: assembled result](assets/assembly/camera-block/step-08-result.jpg)

#### Step 9 — Attach the external antenna

**Parts:** B4 external antenna

Screw the external antenna (B4.5) onto the connector installed in Step 3. Position the antenna as shown in the completed assembly photographs. Check that the connector does not rotate, the suction cups are secure and the cable exits the enclosure without being pinched.

![Camera block step 9: Attach the external antenna](assets/assembly/camera-block/step-09-cad.png)

**Assembly result**

<img src="assets/assembly/camera-block/step-09-result-01.jpg" alt="Camera block step 9: assembled result, view 1" width="440">

<img src="assets/assembly/camera-block/step-09-result-02.jpg" alt="Camera block step 9: assembled result, view 2" width="440">

### Sensor block

#### Exploded view

![Sensor block exploded view with component identifiers](assets/assembly/sensor-block/exploded-view.png)

Use the component IDs in the exploded view together with the table below. The parts listed in each step are those required for that operation.

#### Component identification

| ID | Component | Quantity |
| --- | --- | ---: |
| A5 | Sensor block base | 1 |
| A6 | Sensor block cover | 1 |
| A7 | Filament road 1 | 1 |
| A8 | Filament road 2 | 1 |
| A9 | Tachometer wall 2 | 1 |
| A10 | Tachometer wall 1 | 1 |
| A11 | PTFE connector | 1 |
| A12 | Power jack fix | 1 |
| A13 | TPU | 1 |
| B5 | Microswitch | 2 |
| B7 | Mini560 converter | 1 |
| B8 | IRLZ44N MOSFET | 1 |
| B9 | Power jack (female) | 1 |
| B10 | Tachometer disc | 1 |
| B11 | Tachometer body | 1 |
| B12 | Compression spring | 1 (55 mm) |
| F2 | M3 Nut | 2 |
| F4 | M2 × 8 mm screw | 4 |
| F7 | M2 × 6 mm screw | 9 |
| F8 | M2 × 10 mm screw | 2 |
| F9 | M2 × 8 mm washer-collar screw | 2 |
| F10 | M2 × 4 mm washer-collar screw | 1 |
| F11 | M1 × 4 mm screw | 1 |
| F12 | Bearings, 3 × 6 × 2.5 mm | 2 |
| F13 | M3 × 20 mm bolt | 1 |
| F14 | M3 × 5 mm washer, 0.5 mm thick | 4 |
| F15 | M1.5 × 4 mm screw | 4 |

#### Step 1 — Fit the tachometer bearings

**Parts:** A9 × 1 · A10 × 1 · F12 × 2

Seat one 3 × 6 × 2.5 mm bearing (F12) in each tachometer wall (A9 and A10), using the orientation shown. Press them into their seats evenly without forcing or deforming the printed parts. Check that both bearings are fully seated.

<img src="assets/assembly/sensor-block/step-01-cad.png" alt="Sensor block step 1: Fit the tachometer bearings" width="393">

**Assembly result**

<img src="assets/assembly/sensor-block/step-01-result.jpg" alt="Sensor block step 1: assembled result" width="440">

#### Step 2 — Assemble the tachometer roller

**Parts:** A13 × 1 · F13 × 1 · F14 × 4 · F2 × 1

Assemble the parts onto the M3 × 20 mm bolt (F13) in the numbered order: (1) washer, (2) lower tachometer wall, (3) washer, (4) TPU roller (A13), (5) washer, (6) upper tachometer wall, (7) washer, (8) M3 nut (F2). Use the four F14 washers in the positions shown. Check that the roller turns freely.

<img src="assets/assembly/sensor-block/step-02-cad.png" alt="Sensor block step 2: Assemble the tachometer roller" width="448">

**Assembly result**

<img src="assets/assembly/sensor-block/step-02-result.jpg" alt="Sensor block step 2: assembled result" width="440">

#### Step 3 — Install the tachometer disc

**Parts:** B10 × 1 · F2 × 1

Place the tachometer disc (B10) on the exposed bolt above the first M3 nut. Fit the second M3 nut (F2) to secure the disc. Hold nut 1 stationary while tightening nut 2 so that the roller assembly is not inadvertently tightened or loosened. Check that the disc is centered and rotates freely.

<img src="assets/assembly/sensor-block/step-03-cad.png" alt="Sensor block step 3: Install the tachometer disc" width="490">

**Assembly result**

<img src="assets/assembly/sensor-block/step-03-result.jpg" alt="Sensor block step 3: assembled result" width="440">

#### Step 4 — Install the tachometer body

**Parts:** B11 × 1 · F9 × 2

Position the tachometer body (B11) over the edge of the disc so that the slotted disc passes through the sensor opening. Align the mounting holes and secure the body using two M2 × 8 mm washer-collar screws (F9). Rotate the roller by hand and check that the disc does not rub against the sensor body.

<img src="assets/assembly/sensor-block/step-04-cad.png" alt="Sensor block step 4: Install the tachometer body" width="478">

**Assembly result**

<img src="assets/assembly/sensor-block/step-04-result.jpg" alt="Sensor block step 4: assembled result" width="440">

#### Step 5 — Fit the power jack and MOSFET to the cover

**Parts:** A6 × 1 · A12 × 1 · B8 × 1 · B9 × 1 · F7 × 2 · F10 × 1

Place the female power jack (B9) in the sensor block cover (A6). Fit the power jack fix (A12) over the jack and secure it with two M2 × 6 mm screws (F7). Mount the IRLZ44N MOSFET (B8) at the position shown using one M2 × 4 mm washer-collar screw (F10). Keep power disconnected and leave the leads accessible for wiring.

![Sensor block step 5: Fit the power jack and MOSFET to the cover](assets/assembly/sensor-block/step-05-cad.png)

**Assembly result**

![Sensor block step 5: assembled result](assets/assembly/sensor-block/step-05-result.jpg)

#### Step 6 — Mount the Mini560 converter

**Parts:** A5 × 1 · B7 × 1 · F15 × 4

Connect the Mini560 converter (B7) according to [Chapter 6](#6-connect-the-wires-safely). Verify its 5 V output before connecting the ESP32-CAM, then disconnect power before continuing. Place the converter on the mounting posts inside the sensor block base (A5) and secure it with four M1.5 × 4 mm screws (F15), avoiding contact between the fasteners and electronic components.

![Sensor block step 6: Mount the Mini560 converter](assets/assembly/sensor-block/step-06-cad.png)

**Assembly result**

![Sensor block step 6: assembled result](assets/assembly/sensor-block/step-06-result.jpg)

#### Step 7 — Assemble the filament road and spring

**Parts:** A7 × 1 · A8 × 1 · A11 × 1 · B12 × 1 · F11 × 1

Follow the two numbered operations. (1) Fit filament road 2 (A8) into filament road 1 (A7) and position the M1 × 4 mm screw (F11) as shown. (2) Insert the 55 mm (5.5 cm) compression spring (B12) and fit the PTFE connector (A11) at the opposite end. Keep the filament passage clear and leave the road alignment adjustable for Step 8.

![Sensor block step 7: Assemble the filament road and spring](assets/assembly/sensor-block/step-07-cad.png)

**Assembly result**

![Sensor block step 7: assembled result](assets/assembly/sensor-block/step-07-result.jpg)

#### Step 8 — Install and align the filament road

**Parts:** F7 × 3

(1) Place the assembled filament road inside the sensor block base and secure it at the two internal mounting points with M2 × 6 mm screws (F7). Feed a length of filament from the input to the output through the complete filament road to check hole alignment. (2) Fit the third F7 screw through the end mounting point. Hold filament road 2 with pliers while tightening so it does not rotate out of alignment. Confirm that filament passes freely.

<img src="assets/assembly/sensor-block/step-08-cad.png" alt="Sensor block step 8: Install and align the filament road" width="500">

**Assembly result**

<img src="assets/assembly/sensor-block/step-08-result.jpg" alt="Sensor block step 8: assembled result" width="440">

#### Step 9 — Install the two filament microswitches

**Parts:** B5 × 2 · F4 × 4

Prepare the arms of microswitches 1 and 2 to match the completed-assembly photograph; the two arm shapes must follow the actual mechanism. Position the switches at the two mounting locations shown and secure each with two M2 × 8 mm screws (F4). Check that the switches actuate and release correctly without obstructing the filament path. Use the photograph as a reference and verify both switch transitions; no fixed bend dimensions are specified.

![Sensor block step 9: Install the two filament microswitches](assets/assembly/sensor-block/step-09-cad.png)

**Assembly result**

![Sensor block step 9: assembled result](assets/assembly/sensor-block/step-09-result.jpg)

#### Step 10 — Install the tachometer assembly

**Parts:** F8 × 2

Place the completed tachometer assembly from Steps 1–4 at its mounting position in the sensor block base. Secure it with two M2 × 10 mm screws (F8). Check that filament engages the TPU roller, the disc rotates freely, and all leads are routed clear of the disc and moving parts. Complete the sensor wiring according to [Chapter 6](#6-connect-the-wires-safely) and the electrical schematic before closing the enclosure.

<img src="assets/assembly/sensor-block/step-10-cad.png" alt="Sensor block step 10: Install the tachometer assembly" width="434">

**Assembly result**

<img src="assets/assembly/sensor-block/step-10-result.jpg" alt="Sensor block step 10: assembled result" width="440">

#### Step 11 — Close the sensor block

**Parts:** F7 × 4

With power disconnected, complete the connection and inspection checks in [Chapter 6](#6-connect-the-wires-safely). Check wire routing, polarity, insulation and the filament path. Position the cover (A6) on the base (A5) in the orientation shown and fasten it using four M2 × 6 mm screws (F7). Ensure no wires are trapped and the harness exits cleanly. Feed filament through the completed block to confirm unobstructed movement before commissioning.

![Sensor block step 11: Close the sensor block](assets/assembly/sensor-block/step-11-cad.png)

**Assembly result**

![Sensor block step 11: assembled result](assets/assembly/sensor-block/step-11-result.jpg)

### Light frame

Fit the 12 V LED strip to the printed light frame (`light-frame/light frame.STL`). Select a strip length suitable for the frame, secure it without exposed conductors, and allow for heat. Connect the strip through the MOSFET switching circuit described in Chapter 6; do not connect it directly to an ESP32 GPIO. Keep its power disconnected until the complete circuit has been checked.

### Final assembly inspection

Check that the acknowledgment button operates freely, the camera lens and fan are unobstructed, the filament passes through the sensor block smoothly, and the tachometer roller and disc rotate freely. Confirm that the sensor switches actuate and release correctly. Insulate exposed connections and provide strain relief; keep wiring away from moving and heated parts. Finish the electrical checks in Chapter 6 before proceeding to installation and commissioning.

**Completed reference detector:** camera block (left), LED light frame (top) and filament sensor block (right).

![Completed reference detector](assets/mounting/assembled-detector.webp)

## 6. Connect the wires safely

> **Keep the power supply disconnected during assembly.** Use only the specified external low-voltage supply and do not modify the printer's mains wiring. If you are unfamiliar with electrical assembly, seek assistance from someone with relevant experience. Verify all connections, supply voltages and polarity before applying power. The provided schematic is a reference design, not a certified electrical circuit.

The connection drawing is located at `hardware/Electrical-scheme/Connection.PNG` in the extracted release folder. It is also shown below when the manual is viewed with the corresponding repository or release files.

![Reference detector connection drawing](assets/assembly/reference-detector-connection.png)

You can also open `hardware/Electrical-scheme/Electrical-scheme.kicad_sch` using KiCad (saved with KiCad 10.0) to inspect connections. The following tables explain the same circuit in plain language; use the actual drawing and part pinouts during assembly.

### Step A — Understand the three voltages
```text
12 V DC supply
   |
   +--> 12 V LED strip (through MOSFET switching circuit)
   |
   +--> Mini560 converter set to 5 V
              |
              +--> ESP32-CAM power input (VCC in schematic)
              +--> 5 V fan
              +--> 5 V buzzer (through transistor switching circuit)
              |
         ESP32-CAM 3V3 output --> tachometer power

All circuit ground connections share the reference ground.
```

The converter makes a lower voltage from the 12 V input. Confirm its output is **5 V** with a meter before attaching the ESP32-CAM. Do not assume its reused KiCad library symbol shows the real module's pin order. Check the actual board markings and documentation.

**Never connect 12 V directly to the ESP32-CAM. Never feed 5 V or 12 V into an ESP32 signal pin.** The schematic labels `VCC`, `5V` and `3V3` separately. Verify how these terminals correspond to the actual ESP32-CAM board and do not treat them as interchangeable.

### Step B — Connect the sensors and controls

Refer to the GPIO pin labels on the ESP32-CAM when making connections, rather than relying on their physical positions in the schematic.

| Function | ESP32 pin | Required behavior |
| --- | --- | --- |
| Runout microswitch (SW2) | GPIO14 | Connect through switch to GND; LOW when filament is present, HIGH when absent. |
| Filament motion tachometer | GPIO13 | Signal output to GPIO13, supply from ESP32 `3V3`, common GND. Rising pulses; no internal pull-up in firmware. |
| Tangle microswitch (SW3) | GPIO15 | Connect through switch to GND; LOW when tangled, HIGH when normal. |
| Alarm acknowledgment switch (SW1) | GPIO2 | Pressing the button gives a falling edge to GND. |
| LED strip control | GPIO12 | Controls the MOSFET driver, not the strip directly. |
| Buzzer control | GPIO4 | Controls the transistor driver, not the buzzer directly. |

**Microswitch terminals (SW1, SW2 and SW3):** each switch has three terminals: COM (common), NO (normally open) and NC (normally closed). Use **COM and NO**, the two terminals that become electrically connected when the switch lever/button is pressed. Connect one to the assigned GPIO and the other to GND according to the schematic; leave NC unconnected and insulated. Do not select terminals by their physical position, because layouts can differ.

Before wiring, disconnect all power and isolate the switch from the circuit. Use a multimeter in continuity mode to identify the correct pair: there must be no continuity with the lever released and continuity (a beep or near-zero resistance) with the lever pressed. Check all three switches individually. After assembly, verify that the mechanism actuates the runout switch when filament is present, the tangle switch when tangled, and the acknowledgment switch when the button is pressed, matching the required states in the table.

Verify the switch contacts against the listed states. GPIO2, GPIO12 and GPIO15 affect ESP32 startup on some configurations; verify normal boot behavior with the reference circuit. Do not add a different pull-up arrangement blindly. Confirm the motion sensor works at 3.3 V, that its signal never exceeds the board's input rating and that the board's 3.3 V regulator can supply its current. If additional signal conditioning is needed, obtain qualified help.

Mount the sensor block near the filament feed. The current camera block mounts with suction cups on the transparent door of an enclosed printer. Mounting on open-frame printers has not been implemented. See [Chapter 12](#12-mount-the-detector-and-check-it). Prepare an inter-block wiring harness at least 60 cm long; allow additional length for routing, strain relief and the printer’s movement.

### Step C — Connect the fan, buzzer and light

Use the component terminals shown in the schematic and the actual component datasheets. The reference uses these driver circuits:

| Load | Reference connection |
| --- | --- |
| 5 V fan | Across the converter's 5 V output and GND, correct polarity. |
| 5 V active buzzer | Positive terminal to converter-fed `VCC`; switching circuit Q1 PN2222A and R1 330 Ω from GPIO4. |
| 12 V LED strip | Positive terminal to +12 V; switched by Q2 IRLZ44N, with R2 100 Ω in the gate drive and R3 100 kΩ gate pull-down. GPIO12 controls this circuit. |

The reference uses low-side transistor/MOSFET switching as shown in the schematic. Verify emitter/base/collector or source/gate/drain positions from the actual parts; different 2N2222 packages can have different pinouts. Do not use the ESP32's pins to directly power these loads. The buzzer is powered from the converter's 5 V rail, not the separate ESP32 schematic pin labeled `5V`. Check the IRLZ44N's conduction and temperature at 3.3 V gate drive and your actual load; its threshold voltage alone does not establish that it is suitable.

### Step D — Check before switching on

- [ ] All power disconnected during assembly; all connections compared with the current drawing.
- [ ] No shorts, exposed wires or reversed polarity; all common grounds and pin mappings verified.
- [ ] Converter output measured at 5 V before connecting the board; sensor power and signal levels verified at 3.3 V.
- [ ] Power supply, wiring, drivers and fan/light/buzzer ratings suitable for their actual current and temperature.
- [ ] All three microswitches use COM and NO; continuity is open when released and closed when pressed. The unused NC terminals are insulated.
- [ ] Alarm button is for acknowledging alarms, not resetting the ESP32. No separate wired EN reset switch is shown in this design.

Use a suitable current-limited bench supply for first power checks where practical. Do not combine unverified programmer and normal power supplies. If anything becomes unusually hot, smells burnt or behaves unexpectedly, switch off immediately and investigate. The reference design is hand-wired. The empty KiCad PCB file is excluded from the combined archive; no verified routed board or Gerbers are supplied. Do not order a PCB from the empty repository board.

## 7. Install the application

Do this inside Ubuntu, with no active print depending on monitoring. The installer will prepare the required software automatically. You do not need to install ROS or Python packages by hand.

Use the combined release folder already extracted in Chapter 4. If you have not extracted it yet, complete Chapter 4 first.

Open Terminal and run:

```bash
cd "$HOME/Applications/fault-detector-v1.0.0"
ls -l install.sh
```

You should see `install.sh` with executable permissions (for example `-rwxr-xr-x`). If it is missing or not executable, stop and check the archive and current folder. A correctly packaged release preserves Linux executable modes and LF line endings. Keep this release folder in the same place after installation. Do not move it to a new location after installing.

### Windows-prepared archive — check Linux line endings

A correctly generated release archive already contains LF (Linux) line endings. This step is only needed if files prepared on Windows contain CRLF (Windows) line endings; running Ubuntu in VirtualBox alone does not require conversion.

Before running the installer, check the extracted files from the application root:

```bash
file install.sh software/server_ros/launcher/fault-detector.desktop
```

If either file reports `CRLF line terminators`, or other shell scripts in your trusted candidate are known to contain CRLF, run the following from the application root, before installation:

```bash
find . -type f -name '*.sh' -exec sed -i 's/\r$//' {} +
sed -i 's/\r$//' software/server_ros/launcher/fault-detector.desktop
```

These commands were needed during the Windows/VirtualBox instruction-following test. They remove carriage returns at the ends of shell-script and desktop-template lines. Do not apply them to an existing built workspace or an untrusted download. If an official release contains CRLF, report the packaging defect and obtain a corrected archive where possible; these local repairs do not change the original archive or its checksum. Do not modify the published checksum to hide the defect.

Check the installer again:

```bash
file install.sh software/server_ros/launcher/fault-detector.desktop
bash -n install.sh
```

The CRLF indication should be gone and the Bash syntax check should succeed silently. If `install.sh` is not executable, obtain a corrected release; for a trusted internal candidate only, restore its executable bit with `chmod +x install.sh` and verify the other required entry-point permissions against the reviewed repository before continuing.

### Run the installer

Check the prerequisites without installing anything:

```bash
./install.sh --check --desktop
```

Missing dependencies on a fresh machine are expected: `FAIL: Prerequisites incomplete. No packages or settings changed.` is the normal check-only result when required prerequisites are incomplete. The full installer handles packages and repository setup; the `dialout` permission step below is manual. Missing required application files or the supplied `best.pt` model are not normal; obtain the complete approved release instead of substituting random weights.

Now run the full installer:

```bash
./install.sh --desktop --configure-ros-repo
```

This allows the installer to configure official ROS software sources if needed and installs the desktop launcher. Read and approve the expected Ubuntu software-installation prompts. If your ROS software sources are already configured, `./install.sh --desktop` is sufficient. Run as your normal account, not `sudo ./install.sh`.

If APT reports that `/var/lib/dpkg/lock-frontend` is held by `unattended-upgr` or another package-management process, Ubuntu may be applying automatic updates. Do not delete the lock or kill the process. Check the lock as explained in Chapter 16 and retry the same installer command after the package manager is free.

**Expected final message:**

```text
PASS: application installation completed. No application or monitoring session started.
```

If it fails, do not start monitoring. Read the first error and see Chapter 16. The normal installer uses CPU inference. It does not start the application, create a Wi-Fi hotspot, change routing or program the ESP32.

### Allow Ubuntu to use USB serial adapters

Plug in the physically identified ESP32-CAM programmer. If using VirtualBox, first check that Windows detects it in **Device Manager → Ports (COM & LPT)**. Close Windows serial applications, then open the running VM's **Devices → USB** menu and select the programmer. The reference adapter is a **QinHeng Electronics CH340 USB serial adapter** (often shown as QinHeng or USB Serial); other compatible adapters may have different names. A checkmark means it is attached to the guest.

Verify detection inside Ubuntu:

```bash
lsusb
ls -l /dev/ttyUSB* /dev/ttyACM* 2>/dev/null
ls -l /dev/serial/by-id/ /dev/serial/by-path/ 2>/dev/null
id -nG
```

For the tested QinHeng adapter, `lsusb` should show a QinHeng Electronics USB serial device, typically `1a86:7523`, and Ubuntu should expose a port such as `/dev/ttyUSB0`. Exact IDs and port numbers may vary. A VirtualBox USB Tablet alone is not the programmer. If the USB adapter is absent, recheck Windows Device Manager, **Devices → USB**, and the VM's enabled USB controller; see Chapter 3. A missing `/dev/serial/` directory can be normal when no serial adapter is attached. Some adapters have no `by-id` link.

If your Ubuntu user is not in the `dialout` group (the usual group for USB serial ports), run:

```bash
sudo usermod -aG dialout "$USER"
```

Log out of Ubuntu completely and log back in, or restart Ubuntu (`sudo reboot`). Close any previously running Arduino IDE session before using the new group membership. Check `id -nG` again and verify the adapter is still attached to the VM. Do this before starting monitoring. Do not run Arduino IDE or the application as root or change USB permissions to allow everyone access.

## 8. Program the ESP32-CAM

Firmware is the little program that runs on the detector itself. You need to upload it once, or again when updating it. You do not need to put your Wi-Fi password into its code.

### Step A — Install Arduino IDE

1. Download Arduino IDE 2 from [Arduino Software](https://www.arduino.cc/en/software). Choose the Linux 64-bit AppImage. Arduino IDE **2.3.11** was used successfully during the VM test (the earlier native reference used 2.3.10). Save it in Ubuntu's Downloads folder. Open Terminal and run the following, adjusting the filename if you downloaded a different version:

```bash
cd "$HOME/Downloads"
chmod +x arduino-ide_2.3.11_Linux_64bit.AppImage
./arduino-ide_2.3.11_Linux_64bit.AppImage
```

   If Ubuntu reports missing `libfuse.so.2` or that AppImages require FUSE, install the Ubuntu 24.04 compatibility package and relaunch the AppImage:

```bash
sudo apt install libfuse2t64
./arduino-ide_2.3.11_Linux_64bit.AppImage
```

   If Arduino IDE still closes immediately or reports a Chromium/Electron sandbox error, use the following fallback from the Downloads folder. This was required during the successful Ubuntu/VirtualBox test:

```bash
cd "$HOME/Downloads"
./arduino-ide_2.3.11_Linux_64bit.AppImage --no-sandbox
```

   The `--no-sandbox` flag disables Chromium/Electron's sandbox for this IDE process and reduces security isolation. Use it only when the normal launch fails with a sandbox error, with the official Arduino download and trusted sketches, libraries and board packages, preferably in a dedicated VM. Do not disable AppArmor or sandbox restrictions system-wide. See the [official Arduino IDE installation instructions](https://docs.arduino.cc/software/ide-v2/tutorials/getting-started/ide-v2-downloading-and-installing) for launch troubleshooting. Close the IDE when you finish programming.

   Do not run Arduino IDE with `sudo`. If you downloaded a ZIP instead, extract it and open the Arduino IDE executable inside the extracted folder. Windows-native flashing is also possible, but the tested VM workflow uses the IDE inside Ubuntu.

2. In Arduino IDE, open **File → Preferences** and put this address in **Additional boards manager URLs**:

```text
https://espressif.github.io/arduino-esp32/package_esp32_index.json
```

3. Open **Boards Manager**, search for `esp32` by Espressif Systems, choose version **3.2.0**, and install it.
4. Open **Library Manager**, search for `ArduinoJson`, choose version **7.4.3**, and install it.

### Step B — Open the project firmware

In the release folder extracted in Chapter 4 (`~/Applications/fault-detector-v1.0.0/`), find and open this file with Arduino IDE:

```text
software/sensor-client/esp32-sensor-client/esp32-sensor-client.ino
```

Keep all the other files in the same `esp32-sensor-client` folder. Do not copy just the `.ino` file somewhere else. The folder includes a `sketch.yaml` pinned build profile.

Under **Tools**, select the following options (names may vary slightly by IDE version):

| Option | Value |
| --- | --- |
| Board | AI Thinker ESP32-CAM |
| Partition scheme | Huge APP (3 MB application, no OTA) |
| CPU frequency | 240 MHz |
| Flash mode | QIO |
| Flash frequency | 80 MHz |
| Core debug level | None |
| Erase All Flash Before Sketch Upload | Disabled |
| Serial Monitor speed (used later) | 115200 baud |

![Arduino IDE Tools menu with AI Thinker ESP32-CAM and firmware settings](assets/firmware/arduino-board-settings.png)

Click **Verify** (the checkmark) to compile the firmware. Expect a successful build, with a maximum application storage size of 3,145,728 bytes. Exact used storage can differ from previous builds. Do not proceed if compilation fails.

### Step C — Connect and upload

Disconnect the detector from normal power before connecting a programmer. Use a compatible ESP32-CAM programmer/base or a USB-to-serial adapter with 3.3 V logic signals. With a separate adapter, the verified signal connections are:

| Programmer | ESP32-CAM |
| --- | --- |
| TX | U0R / RX |
| RX | U0T / TX |
| GND | GND |

Provide the proper board power according to your programmer and board's instructions. Do not confuse a 3.3 V logic setting with the correct power supply. Never connect two unverified power sources together. If using a programmer base, follow its own connection and boot instructions instead of adding duplicate wires.

1. Connect the programmer to the computer. Do not select your printer's USB connection. If using VirtualBox, attach the QinHeng (or other physically identified) programmer using **Devices → USB**, as described in Chapter 7. Check `lsusb` and the actual `/dev/ttyUSB*` or `/dev/ttyACM*` port before uploading.
2. In Arduino IDE, select the correct **Tools → Port**, for example `/dev/ttyUSB0`. If unsure, unplug and reconnect only the programmer to identify the port. Do not select `/dev/ttyS3` or another conventional/virtual serial port merely because it appears in the list. An upload reporting `Failed to connect to ESP32: No serial data received` on `/dev/ttyS3` during VM testing was resolved by attaching the actual USB programmer and selecting its port.
3. If manual bootloader entry is required, connect GPIO0 to GND before resetting the ESP32 using the board/programmer's reset procedure. A programmer with automatic boot control may handle this for you.
4. Click **Upload**. Wait until it reports success. If manual bootloader entry was used, remove the GPIO0-to-GND connection safely and reset into normal operation.
5. Open **Serial Monitor**, select 115200 baud and Newline, type `PING`, then send it. Expect `PONG`. Send `STATUS` to check the stored configuration. A new board reporting no valid configuration is normal.
6. Close Serial Monitor completely. Leave the safely connected programmer available for the Quick Wizard.

If you cannot identify the device or upload fails, check Chapter 16 before trying another port. Do not erase all flash as a troubleshooting shortcut. Keeping full erase disabled with the same partition layout helps preserve settings on an existing board.

## 9. Open the application

1. Open the Ubuntu application menu and search for **3D Printer Fault Detector**. Click it.

![Ubuntu application menu showing 3D Printer Fault Detector](assets/web-ui/desktop-launcher.png)

Alternatively, in Terminal run:

```bash
cd "$HOME/Applications/fault-detector-v1.0.0"
./software/server_ros/launcher/launch_web_ui.sh
```

2. The browser should open the local management page. If it does not, enter this exact address in the browser **inside Ubuntu**:

```text
http://127.0.0.1:5000/login
```

3. On the first launch, the **Set up access** page appears. Keep **Password protected** selected. Choose a long, unique password and type it again in the confirmation box. The accepted length is 1–128 characters.

![First launch Set up access page](assets/web-ui/first-access.png)

4. Click **Verify Linux account and complete setup**. Approve the Ubuntu authorization prompt and enter your Ubuntu account password when requested. This is separate from the new Fault Detector password.
5. Log in using the Fault Detector password if asked. There is only one administrator account; no username is needed.

![Administrator login page](assets/web-ui/login.png)

No-password mode is intended only for a trusted single-user computer. Anyone with local access could otherwise use the controls. If the graphical authorization fails, use the setup-code method in Chapter 18.

There are three main pages:

| Page | Use it to… |
| --- | --- |
| **Dashboard** | Start and stop the monitoring service, see cameras and faults, and control monitoring sessions. |
| **Configuration** | Add detectors and printers, change settings and set up notifications. |
| **Account** | Change your password or log out. |

The browser is the control panel. The **monitoring backend** is the part of the application that actually watches the printer. Opening the browser does not automatically start monitoring.

![Initial Dashboard with backend stopped and no registered devices](assets/web-ui/initial-dashboard.png)

## 10. Set up your first detector

Open **Configuration → Run Quick Wizard**. The wizard has five steps. Before starting, make sure there is no active print relying on the application. The setup may stop or restart monitoring. Do not approve interruptions while they are unsafe.

![Configuration page and Run Quick Wizard button](assets/web-ui/configuration.png)

### Step 1 of 5 — Register device

1. In **New device ID**, enter a short unique name, for example `printer-client-01`.
2. Click **Register and continue**.

Use 1–64 letters A–Z/a–z, numbers, underscores or hyphens. No spaces. This name identifies your detector, not the physical printer. The app automatically creates the internal monitor for it.

![Quick Wizard Step 1 Register device](assets/web-ui/wizard-register.png)

**Expected:** the wizard opens Step 2. If a device already exists, manage it in Configuration instead of registering it again.

### Step 2 of 5 — Provision ESP32-CAM

Provisioning saves the network settings and device credentials onto your detector.

#### Identify the ESP32-CAM

If an adapter is shown as reserved for a printer, stop the backend and verify it is **Stopped**. Physically disconnect the listed printers, identify the ESP32 adapter again, and confirm the special reserved-port checkbox only when those conditions are met. Some USB adapters have identical names. Never use a printer cable for provisioning. Unplug the programmer before the backend starts and reconnect only the correct printer adapter.

1. Connect the already-flashed ESP32-CAM to its USB programmer; Arduino Serial Monitor must be closed. If you use VirtualBox, confirm that the QinHeng or other identified adapter is still attached to Ubuntu. Select **Refresh USB adapters**.
2. Select the adapter that physically belongs to the ESP32-CAM. Confirm **I physically verified this is the ESP32-CAM, not a printer.**
![Quick Wizard Step 2 Provision ESP32-CAM](assets/web-ui/wizard-provision.png)

3. Click **Check firmware and read status**. Wait for successful firmware identification.

![Successful firmware identification and USB serial adapter selection](assets/web-ui/wizard-firmware-status.png)

*The reference board already has saved settings and a different pending identity. For a new board, no stored configuration is normal. Replace an existing identity or token only deliberately; the SSID is hidden here.*

#### Find the server IP address and fill in the connection details

At this point the wizard needs the Wi-Fi network name, password and address of the Ubuntu computer.

1. Connect Ubuntu to the trusted local network the ESP32-CAM will use. A router-based network is simplest. The ESP32 needs 2.4 GHz Wi-Fi; Ubuntu may use Ethernet or Wi-Fi if both can reach each other. A VM uses the guest's bridged network adapter, not Windows' own IP address. Avoid guest networks with client isolation.
2. If you use an Ubuntu hotspot instead, create a secured 2.4 GHz hotspot in the desktop network settings on a compatible Wi-Fi adapter. In VirtualBox, a USB Wi-Fi adapter used by Ubuntu must be attached to the guest. Internet access may require a separate connection. Do not assume a hotspot always uses the same address.
3. Open Ubuntu Terminal and run:

```bash
ip -4 -br addr
```

Find the address of the interface connected to the detector network. For example, `192.168.1.25/24` means enter `192.168.1.25`, without `/24`. You may also see candidate local addresses in the wizard. Choose the address of the actual detector network. Do not use `127.0.0.1`, `localhost`, `0.0.0.0`, or the Windows host address.

The browser uses port **5000** for local management. The ESP32-CAM connects to the receiver on port **8080** by default. These are different services.

4. Return to the wizard and enter:

| Field | What you enter |
| --- | --- |
| Wi-Fi SSID | Your 2.4 GHz Wi-Fi network name, exactly as shown in your network list. |
| Wi-Fi password | Your network password. Use a password-protected network. |
| Server LAN IPv4 address or hostname | Ubuntu's guest or native LAN address identified above, e.g. `192.168.1.25`. |
| Receiver port | `8080`, unless intentionally changed. |

![Wizard Configure and save fields](assets/web-ui/wizard-connection-settings.png)

*The screenshot shows an example hotspot address, 10.42.0.1. Use your actual Ubuntu address, not the screenshot value.*

> Use a trusted isolated network. Device authentication does not encrypt HTTP traffic. Never expose ports 5000 or 8080 to the public internet. If a VPN or firewall blocks local traffic, use limited trusted-LAN access rules, not a disabled firewall. See the VPN subsection in Chapter 15.

5. For a new unused board, leave the replacement checkboxes unchecked. If a board already has an identity or token, approve replacement only when you intend to change that board or its stored credential.
6. Click **Generate token and save configuration**. The app creates a private device token (a digital key); you do not need to type or copy one.
7. When saving succeeds, turn off the ESP32-CAM, disconnect its USB programming adapter, then turn it on using the detector's verified normal supply. The settings are stored on the board. The Arduino IDE is no longer needed.
8. Click **Continue**. This verifies backend shutdown before printer setup. The connection to the detector will be verified at Step 5, not here.

### Step 3 of 5 — Optional printer control

Choose one route:

**Monitor-only (recommended for the first setup):** leave printer registration empty. Under **Associate printer**, select **No printer — monitoring only** and click **Save association and continue**. The system can detect faults and notify you, but cannot pause or resume your printer.

![Quick Wizard Step 3 monitor-only printer association](assets/web-ui/wizard-printer.png)

**Marlin printer (optional):** use only a supported printer connection after making the printer idle and safe. The tested printer and job type are listed in Chapter 2.

1. Connect the actual printer to Ubuntu using its USB data cable. In a VM, attach the physically identified printer adapter via **Devices → USB** and check its port. Keep the detector programmer disconnected. Verify the monitoring backend is stopped.
2. Under **Register a new printer**, enter a unique Printer ID, for example `ender3-01`, and choose **Marlin — serial**.
3. Click **Refresh USB ports** and identify the correct printer. If unsure, use **Detect printer port**, unplug only the idle printer's USB cable when prompted and reconnect it. Confirm the newly detected adapter. Do not guess if the list is ambiguous.
4. Enter the printer's real serial speed (baud rate). The tested printer uses `250000`; other firmware may use a different rate. This is not the ESP32's 115200 baud setup speed.
5. If desired, click **Verify Marlin connection** while the printer is idle and the backend is stopped. This only asks the printer to identify its firmware (`M115`), but opening USB serial can reset some printer boards. Never use this check while printing.
6. Click **Register printer**, then select that printer under **Associated printer** and click **Save association and continue**.

If the printer already exists, select it instead of registering it again. A printer can belong to only one detector at a time. Use a stable physical USB path such as `/dev/serial/by-path/...` for identical adapters and keep the cable in the same socket. Do not select an occupied or reserved adapter belonging to another printer.

The **Mock — testing** option simulates a printer. It does not control any physical hardware. Use it only for tests.

### Step 4 of 5 — Notifications

Pick how you want the system to warn you:

- **Desktop notifications:** a message on the Ubuntu computer. Click **Send desktop test notification** to check it. Look for the actual message, not just a success response.
- **ESP32 buzzer:** the alarm sound from the detector. This is enabled by default on a new detector. It needs the correct buzzer circuit. The wizard does not provide an arbitrary buzzer test; verify it during a supervised monitoring/fault test.
- **Telegram:** messages to your phone or other Telegram device. For the first setup, leave it off unless you have already made a bot and saved/tested its credentials using Chapter 11.

Click **Save notification settings and continue**. You can also choose **Keep current notification settings** if no changes are needed. Do not rely on any one notification method for safety.

![Quick Wizard Step 4 with desktop notification test popup](assets/web-ui/wizard-notification-test.png)

*The desktop popup confirms delivery of the test message. Select only your desired notification channels; Telegram is optional and needs configured credentials.*

### Step 5 of 5 — Review and finish

1. Read the summary: device name, printer association and notifications.
2. Make sure the detector is powered normally, its programmer is disconnected, and the correct optional printer cable is attached.
3. Click **Finish**. The app applies saved settings, starts the monitoring backend if needed, waits for it to be ready and checks for a fresh authenticated message from your detector.
4. Wait for the Dashboard. Confirm the backend is Running and the device is Connected. If a check fails, retry after correcting the problem, or return to Configuration.

**Expected:** your detector has been registered, configured and connected. No monitoring session has started yet. The wizard does not pause, resume or cancel the printer. If setup is interrupted, saved changes stay; manage the existing device instead of making a duplicate.

![Dashboard after successful setup showing connected device with monitoring stopped](assets/web-ui/dashboard-connected.png)

*Expected after Finish: backend Running, device connected, monitoring stopped. The example is monitor-only. Start monitoring separately when ready.*

## 11. Set up Telegram (optional)

Skip this chapter if you do not want phone notifications. You can add them later.

1. Open Telegram and find the official **@BotFather**. Send `/newbot`, choose a name and a unique bot username. Telegram will give you a bot token. Keep it secret; it is the password for your bot.
2. Open the new bot and send `/start` or a message from the private chat you want to receive alerts in. Do not use a bot that another program is already using.
3. Before the Fault Detector or another polling process starts using this bot, open Ubuntu Terminal and paste this entire block. The command prompts for your token without displaying it, then prints the chat ID.

```bash
python3 - <<'PYCODE'
import getpass, json, urllib.request
from urllib.error import URLError

token = getpass.getpass('Bot token: ').strip()
try:
    with urllib.request.urlopen('https://api.telegram.org/bot' + token + '/getUpdates', timeout=15) as response:
        data = json.load(response)
    if not data.get('ok'):
        raise ValueError('Telegram API rejected the request')
    ids = {item['message']['chat']['id'] for item in data.get('result', []) if 'message' in item}
    print('Chat IDs:', ', '.join(map(str, sorted(ids))) or 'No message updates; send your bot a message and retry.')
except (URLError, ValueError, TimeoutError, KeyError):
    print('Could not read updates. Check token, connectivity and competing bot clients privately.')
PYCODE
```

4. Paste the token when prompted and press Enter. It will not be displayed. Copy the numeric chat ID that appears. If no ID appears, send the bot a message and retry. If several appear, use a dedicated bot/private chat rather than guessing. Do not run this in a recorded or shared terminal.
5. In **Configuration → Telegram configuration**, enter **Bot token** and **Chat ID** and click **Save Credentials**, then **Send Test Notification**. In the wizard's Step 4, use **Optional Telegram bot credentials and test**, **Save credentials**, then **Send Telegram test**.
6. Check that the actual message arrived in your intended Telegram chat. Enable **Telegram** in the desired detector's Notifications settings, save the notifications, and apply the configuration safely on Dashboard (Chapter 15). In the wizard, save the notification settings and finish setup instead.

One bot and chat are shared by all your detectors; each detector's Telegram setting can be enabled separately. The Telegram desktop application does not need to be running on the server. Delivery can fail when internet access is lost. If a token is exposed, revoke it using BotFather, replace the saved token and apply the settings safely. Never share tokens in screenshots, URLs or issue reports.

## 12. Mount the detector and check it

The current physical mounting arrangement is designed for **enclosed printers with a suitable transparent front door and top panel**. Mounting on open-frame printers has not yet been implemented and is planned for future work.

The photographs below show an example installation on a Bambu Lab P1S. They illustrate physical mounting only; they do not establish support for automatic printer control on this model.

Before mounting, stop the printer, let it cool and disconnect the detector's power. Use the assembled parts from Chapter 5.

### Step 1 — Mount the camera block

1. Clean a smooth area on the outside of the transparent printer door.
2. Press both suction cups of the camera block firmly against the door. The lens should face into the enclosure through the transparent panel, with a clear view of the print area.
3. Check that both cups hold securely and that the antenna, fan and acknowledgment button remain accessible. Allow enough cable slack for opening and closing the door without pulling on the camera block.

<img src="assets/mounting/camera-door.webp" alt="Camera block attached to the transparent printer door with two suction cups" width="460">

*Camera block mounted on the outside of the printer door.*

### Step 2 — Position the lighting frame

Position the LED frame on the transparent top panel with the LEDs facing down towards the print area, as shown. Secure the frame so it cannot shift, obstruct ventilation or interfere with the printer. Place the sensor block on a stable surface near the filament feed; keep its connections clear.

![Camera block, lighting frame and filament sensor block installed on an enclosed printer](assets/mounting/mounted-overview.webp)

*Example physical mounting: camera on the front door, lighting frame on top and sensor block near the filament feed.*

### Step 3 — Route filament through the sensor block

Use two lengths of PTFE tubing, each with a **4 mm outer diameter and 3 mm inner diameter**. The arrow on the sensor block indicates the required filament travel direction.

**Filament path:** spool → first PTFE tube → sensor block (follow the arrow) → second PTFE tube → print head / printer's normal filament inlet.

> **Important:** On the side of the sensor block containing the internal PTFE connector (A11, Chapter 5), insert the PTFE tube into the housing until the end of the tube touches the connector. Do not leave a gap between the tube and the connector, and do not force the tube further once contact is made.

1. Insert the filament from the spool into the first PTFE tube and connect the tube to the inlet of the sensor block.
2. Feed the filament through the block in the direction indicated by its arrow, from the spool side towards the printer.
3. Connect the second PTFE tube to the outlet of the sensor block and feed the filament through it towards the print head using the printer's normal loading procedure.
4. Route both tubes in gentle curves, without tight bends or pinching. Check that they are fully seated, the filament travels freely and the tubes do not pull on the block or restrict printer movement.

![Filament sensor block on the printer with a PTFE tube connected at each end](assets/mounting/filament-path.webp)

*Sensor block with the inlet and outlet PTFE tubes connected.*

### Step 4 — Verify installation and operation

1. Check that all parts are secure and all wiring and tubes remain clear of heated and moving components. Do not rely on suction cups on an unsuitable surface or where detachment could cause a collision.
2. Check mounting and clearance throughout the printer's full movement range according to the manufacturer's safe procedures. Check that the door can open and close without snagging or stretching cables.
3. Check the filament switches, smooth filament motion and stable power. Do not deliberately jam a moving printer to test the system.
4. On Dashboard, check that the backend is Running and the correct detector is Connected. Start a supervised monitoring session with the printer idle. Check that the LED turns on, camera frames update, filament data appears and the view is clear.
5. End monitoring. Check that the LED turns off. The light follows the most recently received monitoring state, not the physical printer motion. The normal polling interval is two seconds, but uploads and network delays can make changes slower.
6. Verify the buzzer/acknowledgment and sensor behavior in an isolated, supervised bench test. Do not provoke a dangerous fault. Verify detection and notification behavior on your own build before relying on it. If using Marlin control, confirm a safe pause and explicit resume using a suitable supervised test print and the printer's normal procedures.

**Expected:** the detector is securely mounted, the display receives fresh camera and filament information, and your selected alerts and optional printer controls behave correctly. If any result is wrong, stop and correct it before starting a normal print.

## 13. Monitor your first print

1. Open the Fault Detector and go to **Dashboard**.
2. If the monitoring backend is stopped, click **Start backend**. Wait for **Running**. If you see a readiness error, use Chapter 16; do not bypass it.
3. Find the card for your detector. Confirm the correct name, a recent **Connected** state and the intended printer association. If you use Marlin, verify that printer control is available. If a warning says automatic control is unavailable, you cannot rely on the app to pause the printer. Only continue in a supervised monitor-only situation if you understand that limitation.
4. Click **Start monitoring** on that detector's card **before** starting your print. Check that the LED turns on and fresh camera frames and filament information appear. Start other detectors separately if needed.
5. Start your print using your printer's normal controls. The Fault Detector does not upload G-code or start a print job.
6. During the preparation stage, stuck detection may show **Waiting**. This is normal: the printer may be heating up or preparing without moving filament. Once fresh extrusion movement is seen in this monitoring session, stuck protection should become armed. Do not manually move filament just to bypass this waiting period.
7. Keep watching the physical printer. A missing image, unavailable data or unverified control means some protection may be missing.
8. When the print is finished and monitoring is no longer needed, click **End monitoring** on the correct card. Check the result; the LED should turn off after the state reaches the detector. Remove the finished object safely using the printer's normal procedure.

### What the screen is telling you

| Status | Simple meaning |
| --- | --- |
| Backend Running | The monitoring service is ready; this does not prove every detector or printer is ready. |
| Device Connected | The detector has recently sent an authenticated message. |
| Monitoring active | You have started watching this detector. Check that data is also fresh. |
| Camera preview | The latest decoded camera picture, not a continuous video stream. No image while inactive is normal. |
| Stuck protection waiting | The initial filament movement has not yet been observed. |
| Stuck protection armed | Movement has been observed; check that the required inputs remain available. |
| Limited protection / unavailable / unknown | The app cannot verify some conditions. Do not assume no fault exists. |
| Active fault | A problem has been recorded. Check the physical printer now. |
| Printer Idle / Printing / Paused | The printer controller's reported state, not a guarantee of physical condition. |

A printer reported as Idle might still have an object on its bed. A Paused report does not mean every control is currently available. Mock printer states are only simulated. Always confirm the actual printer.

## 14. What to do when something goes wrong

When the app detects a fault, it records the problem and sends the configured alarms. If supported printer control is available, it also tries to pause the associated printer. **A message saying a fault was detected is not proof that the printer successfully paused.**

![Runout fault desktop notification and dashboard with stale camera and disconnected device](assets/web-ui/runout-disconnected.png)

*Fault-response example from VM testing: a runout alarm has been recorded, but the device is disconnected and the camera and filament data are stale. Monitoring active does not mean protection is available. The example is monitor-only; no automatic pause is configured. Check the physical printer immediately.*

Follow this order:

1. **Check the physical printer immediately.** If the printer is not safe, pause or stop it using its own controls.
2. Click **Acknowledge alarm** to silence/acknowledge the current alarm. You may also acknowledge through the current Telegram alarm or press the physical acknowledgment button on the ESP32 detector. Dismissing a desktop popup is not acknowledgment.
3. Find the physical problem. Safely fix it, or decide to cancel the print using the printer's own controls. The Fault Detector does not cancel print jobs.
4. If the physical problem is resolved, click **Reset faults** on the affected device and confirm. Telegram can also offer a reset action for the current alarm. Use the current alarm's buttons, not an old message from a previous fault.
5. If it is safe to continue a paused print, explicitly choose **Resume printer** on a supported, connected printer or use the printer's proper resume controls. Follow any physical printer prompts and check that motion actually resumes correctly. Never resume repeatedly while a fault remains.

These buttons have different jobs:

| Button | Does | Does NOT do |
| --- | --- | --- |
| Acknowledge alarm | Acknowledge the alarm | Fix the fault or resume printing |
| Reset faults | Clear the recorded fault state | Fix the physical problem or resume printing |
| Resume printer | Request explicit resume on a supported printer | Guarantee that the physical print resumed successfully |
| End monitoring | End monitoring and request a fault reset | Cancel, pause or resume the physical print |

A persistent problem may be detected again after reset or resume. Reconnecting a printer, clearing a fault or acknowledging an alarm never automatically resumes a print. The LED stays on during an active monitoring session even when a fault occurs or an alarm is acknowledged.

## 15. Everyday use and more detectors

### Your daily routine

Before a print: check power and mounting, open Dashboard, start the backend if needed, check the device, start monitoring, verify fresh data, then start the print normally. During a print: supervise it and respond to faults. After a print: end monitoring when it is no longer required. To shut the application down, end all sessions safely, click **Stop backend**, verify Stopped, then close the application as appropriate.

Closing a browser tab or logging out of the web account does not necessarily stop the independent monitoring service. Stopping or restarting the backend interrupts monitoring for all its devices, not the physical printer's print job. After restart or computer reboot, start the required monitoring sessions explicitly. There is no automatic monitoring start on reboot. Keep Ubuntu awake while monitoring; an OS logout may also stop its user service depending on host configuration.

### Change settings

Open **Configuration** and find the correct device card. Change one group of settings and click its own Save button, such as **Save notifications**, **Save association** or **Save detection**.

A save stores your changes; it may not make them active immediately. Return to Dashboard. If settings are pending and the backend is running, click **Apply saved settings / Restart** when it is safe to interrupt all affected sessions. If stopped, **Start backend** applies saved settings. Afterward, explicitly start the sessions you need again. Do not assume unsaved edits in other forms were saved.

### Detection settings (optional)

Keep the default settings for your first print. Under **Advanced detection**, the current defaults are:

| Setting | Default | What it changes |
| --- | ---: | --- |
| Spaghetti confidence | 0.8 | How high the model score must be for a positive image observation. |
| Frame buffer size | 5 | How many recent processed image observations are remembered. |
| Critical spaghetti count | 3 | How many positive observations within that buffer trigger detection; they need not be consecutive. |
| Filament motion timeout (s) | 15 | How long without a pulse is considered a possible stall after arming. |
| Preparation warning timeout (s) | 600 | How long to wait before warning that initial movement has not been seen. It does not arm detection. |

A confidence value must be greater than zero and at most one. Counts must be positive whole numbers, and the critical count cannot be larger than the buffer size. The preparation warning timeout cannot exceed 24 hours. Stuck detection also checks camera-based printer motion. These settings are per device; they do not establish guaranteed fault-detection times or accuracy. Test changes safely; do not create dangerous failures.

### Add a second detector

Build and flash the second detector using the same firmware. Safely finish any affected sessions first. Open **Configuration → Run Quick Wizard** and repeat Chapter 10 with a different device ID, such as `printer-client-02`. If using a physical printer connection, choose a different, unassigned printer. Each detector has its own card, monitoring state and notification settings. Start and stop each session separately. The global bot/chat settings are shared. Do not confuse the two devices when acknowledging, resetting or resuming.

### Replace, move or remove a detector

If your Wi-Fi password or server address changes, or you replace the ESP32, use **Reprovision over USB** on the existing device's Configuration card. Follow Step 2 of Chapter 10, including safe backend shutdown if necessary and explicit credential/identity replacement. Power-cycle the board on its normal supply afterward. A replaced token takes effect live on the server; saved detector/printer configuration changes may still need applying. Confirm fresh authentication on Dashboard.

To remove a device, end its session and verify the backend is stopped. In **Configuration → Remove devices and printers**, choose the exact device and confirm **Remove device**. This revokes its server credential but preserves the printer definition and does not erase the ESP32's stored settings. To remove an unused printer, detach it from its detector first, then remove the printer definition. Removing equipment does not stop a physical print. For a board being given away, clear its private settings through the supported firmware serial reset command `RESET CONFIRM`, only after deliberate retirement, with the correct board safely connected and all monitoring stopped. Wait for `Stored configuration erased.`, restart the board yourself, then check `STATUS`. The board must be reprovisioned before reuse. This clears configuration, not necessarily every byte of flash; do not treat it as certified secure erasure.

### Change your password

Open **Account → Change password**, enter your current and new passwords and confirm. Account settings take effect without restarting monitoring. If you forget the password, use **Forgot your password?** on the login screen and approve Ubuntu's graphical authentication, or the terminal recovery method in Chapter 18. Do not delete the security files to reset a password.

### Using a VPN for Telegram notifications

If you use a VPN to access Telegram, it may interfere with communication between the server and your ESP32-CAM detectors. Telegram notifications require internet access, while the detectors communicate with the server through your local network.

First, check your VPN settings for an option such as **Allow LAN traffic**, **Local network access** or **Split tunneling**. Enable local network access if available.

If the problem persists and you are using an Ubuntu Wi-Fi hotspot, open Terminal and check your network configuration:

```bash
ip -4 route show table main
ip -4 rule show
```

If your detector network uses the subnet `10.42.0.0/24`, and routing priority `8999` is available, run:

```bash
sudo ip -4 rule add priority 8999 to 10.42.0.0/24 lookup main
```

This allows traffic destined for the detector's local network to use the main routing table instead of the VPN routing table, provided the VPN does not otherwise block local connections.

If your local network uses a different subnet, substitute its verified address range in both the add and remove commands below.

Return to the Dashboard and verify that:

- The detector appears as connected.
- Camera frames and filament telemetry are received during active monitoring.
- Telegram notifications work while the VPN is connected.

This routing rule is temporary and may need to be reapplied after restarting Ubuntu.

To remove the rule, run:

```bash
sudo ip -4 rule del priority 8999 to 10.42.0.0/24 lookup main
```

> **Note:** This workaround has been tested with the specified Ubuntu hotspot subnet. Compatibility with other VPN applications and network configurations may vary. Do not disable your firewall or VPN security features unnecessarily.

## 16. Fix common problems

Check the physical printer before fixing the software. If it is not safe, use its normal controls. Do not restart, unplug or modify a monitoring system while a print depends on it.

| Problem | Try this first |
| --- | --- |
| Installer fails | Read the first error. Check internet access, free disk space, correct Ubuntu version and the complete release archive. Retry the prerequisite check. Do not install random Python packages or run system pip as root. |
| `Invalid CSRF token` after reinstallation or Web UI restart | Refresh the page, then log out and log in again if needed. If the problem persists in a fresh browser session, report it. Do not delete security files or disable CSRF protection. |
| App icon missing | Confirm the full desktop installation succeeded; open from Terminal using Chapter 9. To repair desktop integration alone, run `./software/server_ros/launcher/install_launcher.sh --with-polkit` from the installed application root. |
| Browser shows 404 | Enter `http://127.0.0.1:5000/login`, not just the root address. In a VM, open it in Ubuntu. |
| USB adapter missing | Check Windows Device Manager (for a VM), the VirtualBox Devices → USB menu (QinHeng for the tested adapter), `lsusb`, actual USB port, data cable and `dialout` membership. Refresh the adapter list. |
| USB port busy or permission denied | For `Errno 13`, check `id -nG` and `ls -l /dev/ttyUSB0` (use the actual port). Add your user to `dialout` if needed and log out/in or reboot (Chapter 7). For a busy port, close Arduino Serial Monitor and other identified serial programs. Stop the backend safely if necessary. |
| Arduino upload fails | Verify the correct adapter and `/dev/ttyUSB*` or `/dev/ttyACM*` port, power, board settings and bootloader mode (GPIO0-to-GND if required). Do not select a virtual `/dev/ttyS*` port or printer adapter by mistake. |
| Arduino AppImage does not open | Make it executable; if FUSE is missing, install `libfuse2t64`. If it still fails with a sandbox error, use the conditional `--no-sandbox` workaround and security precautions in Chapter 8. |
| Drag and drop to VM fails | Check Guest Additions and drag-and-drop settings, or use a VirtualBox shared folder and copy the release archive to Ubuntu's own Downloads directory (Chapter 3). |
| Firmware check fails | Reset into normal boot, use 115200 serial speed and verify `PING` → `PONG`. Close Serial Monitor before retrying the wizard. |
| Device not Connected | Check power, 2.4 GHz Wi-Fi, network name/password, Ubuntu address, receiver port, saved settings and current device identity/token. Disconnect the programming adapter and power normally. |
| Device Connected but no picture | Start monitoring on that device, then check for fresh frames and camera initialization. Connected alone does not mean monitoring is active. |
| LED does not turn on | Check active monitoring and the recent connection, then the 12 V supply and GPIO12/MOSFET circuit with power off. The LED can be delayed by polling and network timeouts. |
| Stuck protection Waiting | Normal during preparation; check that actual fresh filament movement is detected when printing begins. Do not force it to arm. |
| Printer unavailable | Check actual printer power, USB cable, saved physical USB path and baud rate. It may reconnect automatically. Do not assume pause is available until verified. |
| Alarm did not arrive | Check enabled and applied settings, the actual fault state, desktop notification service or internet/Telegram credentials. Test each channel separately. |
| Backend fails or stops | Read readiness diagnostics on Dashboard and the logs below; make the physical printers safe first. Fix the cause and restart the backend and sessions manually. |
| Forgot your password | Use the login page's recovery option or Chapter 18, not file deletion. |

### Installation errors found during testing

These checks apply if an installation fails. The final official release should not require manual archive or installer repair.

| Error | What to do |
| --- | --- |
| `gzip: stdin: not in gzip format` | Verify `file` and `gzip -t` as in Chapter 4; obtain the correct archive. |
| `./install.sh: Permission denied` | Check `ls -l install.sh`. An official release should preserve executable permissions. Check that you extracted to Ubuntu's own filesystem. Obtain a corrected archive if needed. |
| `/usr/bin/env: 'bash\r': No such file or directory` | Windows CRLF line endings have entered the Linux script. Obtain a corrected release, or for a trusted Windows-prepared candidate follow the targeted LF repair in Chapter 7. Do not run the installer as root. |
| `FAIL: Required Universe package still unavailable.` | Check internet access and report the exact installer error if it persists. A candidate installer incorrectly checked for a ROS package before configuring its repository; this requires a release-side correction, not manually installing ROS. |
| `Could not get lock /var/lib/dpkg/lock-frontend` | Another package manager is running. Follow the lock instructions below, then retry. |
| `Unable to generate desktop entry. Check the template and its placeholders.` | Check the desktop template for CRLF (`file software/server_ros/launcher/fault-detector.desktop`). Obtain a corrected release or use the targeted template repair in Chapter 7 for a trusted candidate. If the core checks passed, retry launcher integration below. |
| `Existing venv is incomplete or unsafe` or `Existing CMake cache uses a different interpreter` | The installer preserved an incompatible environment or build. Use a fresh extraction of a clean archive without generated `.venv/`, `build/`, `install/` or `log/` directories under `software/server_ros/`. See the recovery instructions in `software/server_ros/README.md`. Do not edit the CMake cache, delete private configuration or bypass the safety checks. |

#### APT is busy with automatic updates

Check whether a process is holding the lock:

```bash
sudo fuser /var/lib/dpkg/lock-frontend
```

If a process ID appears, inspect it (replace `PID` with the actual number):

```bash
ps -p PID -o pid,etime,cmd
```

For Ubuntu's `unattended-upgrades`, you can view the log:

```bash
sudo tail -f /var/log/unattended-upgrades/unattended-upgrades.log
```

Press Ctrl+C to exit the log viewer; this does not stop updates. Once the package manager releases the lock (`fuser` produces no output), retry `./install.sh --desktop --configure-ros-repo` from the application root. Do not delete lock files, forcibly kill updates, or disable automatic updates.

#### Retry the desktop launcher after a corrected template

If the core runtime and private configuration checks passed and only launcher generation failed, obtain a corrected template or, for a trusted Windows-prepared candidate, normalize only the CRLF desktop template using the second `sed` command in Chapter 7. Do not rerun the recursive shell-script repair in a built workspace. From the installed application root, retry only desktop integration:

```bash
./software/server_ros/launcher/install_launcher.sh --with-polkit
```

Verify the launcher appears in Ubuntu's application menu and opens the local management page. Do not assume the full installation passed merely because inference smoke checks succeeded.

### If the detector loses Wi-Fi during printing

Monitoring may still appear active while the camera and sensor data become old. The LED switches off after detected Wi-Fi loss or a failed monitoring-state request; this is not guaranteed to be immediate. The detector attempts to reconnect. A network disconnection **does not automatically pause the printer**. Check your physical printer. After the connection returns, verify fresh data, protection and any existing faults. Reconnection does not clear recorded faults or replay missed pause commands.

### Check the application from Terminal

These commands are diagnostic. They do not start monitoring:

```bash
curl --noproxy '*' -fsS http://127.0.0.1:5000/health
```

If the Web UI is running, this should return a health response. If it is not, inspect its log:

```bash
tail -n 50 "$HOME/.local/state/fault-detector/web-ui.log"
```

For the default receiver, with the backend running:

```bash
curl --noproxy '*' -fsS http://127.0.0.1:8080/health
journalctl --user -u fault-detector-monitoring.service -n 100 --no-pager
```

A receiver health response is not proof that a detector is authenticated or that printer control works. Check Dashboard as well. If the port is occupied by another program, identify it before taking any action; do not kill unknown processes. For serial access, `ls -l /dev/serial/by-id/ /dev/serial/by-path/` shows detected stable paths. `sudo lsof /dev/ttyUSB0` can show the owner of a busy adapter; substitute its real path.

If your server address has changed, reprovision the affected detectors (Chapter 15). If a VPN blocks the connection, use the VPN's trusted-LAN or split-tunnel controls rather than adding guessed routes or disabling security. Keep the receiver private.

If you need to ask the maintainer for help, include your release version, Ubuntu version, the device name, a short description of what happened, and the relevant error message. Remove passwords, tokens, private configuration, personal information and sensitive network details. Do not upload the entire private configuration directory or unreviewed logs.

## 17. Back up, update or remove the application

### Back up your settings

The app stores private data outside the application folder. Normally it is in `~/.config/fault-detector/`. It includes registered devices, configuration, tokens and administrator security data. Never share this folder, and do not edit it for everyday operation. The private `web.env` file selects the real file paths; installations with customized paths may store some files elsewhere.

End all sessions safely, stop the backend and verify Stopped. Stop the Web UI and close any provisioning tools before backing up. Closing the browser alone is not enough to stop the Web UI. Identify its process using `pgrep -af web_ui_manager.py`; if it is the verified process belonging to your application and no other work depends on it, terminate that exact PID normally (for example `kill PID`, replacing PID with the actual number). Do not stop a process you cannot identify. If the UI was launched in the foreground, use Ctrl+C in that terminal.

Run the following command for the default configuration folder:

```bash
umask 077
backup=$(mktemp -d "$HOME/fd-config-backup.XXXXXXXX") &&
    cp -a -- "$HOME/.config/fault-detector" "$backup/" &&
    printf 'Private backup: %s\n' "$backup"
```

Keep the displayed backup path and the release version somewhere safe and private, preferably on encrypted storage. The command copies only the default directory. Back up any external configuration paths separately while preserving permissions. Runtime snapshots and lock files are not portable configuration backups.

### Update the application

1. Read the new release's notes and confirm that it supports your existing settings and hardware. Back up as above.
2. Stop the monitoring backend, Web UI and any manual monitoring processes. Do not update during a print.
3. Download and verify the new combined release archive as in Chapter 4, then extract it into a **new** stable folder. Do not unpack over the existing installation or copy its virtual environment or build folders into the new one.
4. Run the new release's full installer in that new folder. It normally preserves the existing private configuration and installs a launcher pointing to the new path. Do not run two installations under the same account at once.
5. Open the app and check the administrator login, saved devices, authenticated connections, fresh frames and supported controls. Start monitoring explicitly when safe. Keep the old folder and backup until the new version is accepted.

If an update fails, safely stop the new instance. Restore a compatible trusted private backup only if needed, preserving original file paths, ownership and permissions. Do not restore stale runtime snapshots as though a backend were running. Relaunch the previous application from its original folder and reinstall its desktop integration if needed. If uncertain, ask for help before overwriting private data. Same-version reinstallation and local backup/recovery passed maintainer acceptance. Upgrades from earlier development versions (including v0.13.0) and cross-version rollback have not been validated.

Updating the firmware is a separate operation, even though it is included in the same release archive: follow Chapter 8 using the new approved firmware, with the documented partition layout and full erase disabled if appropriate. Verify saved settings and reprovision if necessary. Recheck hardware and alerts before relying on the new version.

### Remove the application

1. Safely end monitoring for all devices and click **Stop backend**. Verify Stopped. Stop the Web UI as described above.
2. Back up settings if you want to keep them. From the installed application root, run:

```bash
./software/server_ros/launcher/uninstall_launcher.sh
```

This removes the desktop integration, not the installation, private settings or shared Ubuntu software packages. There is no full automatic uninstaller. After shutdown and backup, you may manually retire the selected source/build folder. Remove private data only if you deliberately want to discard it and understand that other installations under your account may use it. Do not delete system ROS or Python packages as a shortcut. Decommission detector credentials and erase stored board configuration as appropriate before giving hardware away.

## 18. Optional: use a computer without a desktop

Skip this chapter if you use the ordinary graphical desktop workflow. A headless computer has no desktop screen. Headless operation, SSH tunnel access and monitoring after the last SSH logout with lingering enabled passed on an existing Ubuntu Desktop VM with its graphical environment stopped. Fresh Ubuntu Server installation and first-time headless administrator authorization remain unvalidated. Desktop notifications need a working graphical session, so use Telegram and/or the ESP32 buzzer instead.

Follow the Ubuntu prerequisites in Chapter 3, extract the combined release in Chapter 4, and check the installer permissions and line endings in Chapter 7. From the extracted release root, install without desktop integration:

```bash
./install.sh --configure-ros-repo
```

From the installed application root, launch the control panel in a terminal:

```bash
bash software/server_ros/launcher/start_web_ui.sh
```

Leave the terminal running. If you already have SSH access to the server, open an SSH tunnel from your other computer (replace `user@server` with your actual account and server address):

```bash
ssh -N -L 127.0.0.1:5000:127.0.0.1:5000 user@server
```

Open `http://127.0.0.1:5000/login` on that other computer. Leave the tunnel running. Do not expose the Flask management port publicly. Setting up SSH itself is a separate system-administration task.

### First-time setup without the graphical authorization prompt

Start the Web UI first. Open a separate interactive Bash terminal on the Ubuntu server as the same normal application owner, in the installed application root. Run:

```bash
(
    source software/server_ros/launcher/load_environment.sh || exit 1
    cd software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management || exit 1
    python3 admin_web_security.py show-setup-token
)
```

On the first-run browser page choose **Use a terminal setup code instead**. Enter the displayed one-time setup code and choose a password. Do not share the code; it is invalidated on successful setup. Continue with the same wizard and daily-use steps as above.

For forgotten-password recovery without a desktop, run the following in a terminal on the server from the application root, using the same installation owner:

```bash
(
    source software/server_ros/launcher/load_environment.sh || exit 1
    cd software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management || exit 1
    python3 admin_web_security.py reset-password
)
```

Follow the interactive prompts. On a headless server, do not assume monitoring survives the last OS login session ending. Administrators may inspect `loginctl show-user "$(id -un)" -p Linger -p State` and, if appropriate, explicitly enable lingering with `sudo loginctl enable-linger "$(id -un)"`. This was tested on the existing Desktop VM without its GUI; the monitoring backend remained active on reconnection. The foreground Web UI may need to be relaunched, and continuous sensor delivery during the disconnected interval was not measured. Verify operation on your own host. Lingering does not enable automatic monitoring start at reboot.

## 19. Important limits

- The normal supported installation baseline is Ubuntu 24.04, x86-64, CPU inference, ROS 2 Jazzy and Python 3.12. Optional NVIDIA GPU inference has been tested manually on one workstation but is not part of this beginner installation; do not modify a working CPU environment to try it.
- Windows/VirtualBox instruction-following testing passed on 14 December 2026 after candidate corrections. The subsequent clean Desktop VM installation from the combined archive passed on 15 December, including firmware compilation/upload, USB provisioning and authenticated monitoring. Same-version reinstallation and local recovery passed. The VM evidence does not establish support for every host, network configuration or physical Marlin control through VM USB passthrough. Fresh Ubuntu Server installation, first-time headless administrator setup and cross-version upgrades remain untested.
- Two physical ESP32 clients have been tested on the reference workstation. This is not a measured maximum device count or a minimum computer specification. Two simultaneous physical printer controllers and other printer firmware/job types have not been established as supported.
- The updated reference mechanical design, wiring, sensors and session-controlled illumination passed the maintainer's targeted regression testing. Independent hardware reproduction, formal electrical qualification and verified slicer settings are not established by that result. The assembly photographs and diagrams describe the maintainer’s reference build.
- Fault detection, connection status, images, alerts and printer commands are not instantaneous or guaranteed. Loss of communication, stale data and software failures can reduce protection. A required monitoring process failure can stop the entire backend; check every affected printer.
- Never assume that a detected fault, an alarm, a successful command or a lit LED proves that the physical printer is safe. The system does not automatically resume printing and does not manage or cancel print jobs. Use the printer's normal controls when necessary.
- Before public release, the corrected combined archive must be reverified and the model and third-party assets must receive final redistribution clearance. The tested private archive is not the final published asset.

**Ready to print?** Check that your detector is securely fitted, the backend is Running, the correct device is Connected, monitoring is active, camera and sensor data are fresh, the desired alarm channels work, and optional printer control is verified. Then start your print normally and keep it supervised.
