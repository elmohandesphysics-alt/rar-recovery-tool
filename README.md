# 🔐 RAR Recovery Tool

A modern GUI application for RAR password recovery using smart keyword combinations. Built with Python and PySimpleGUI.

![Python](https://img.shields.io/badge/Python-3.6+-blue.svg)

## ✨ Features

- 🚀 Multi-core password testing for maximum performance
- 💡 Smart keyword combination generation
- 🎯 Intuitive and modern graphical interface
- 📊 Real-time progress tracking
- 🛠️ CPU usage optimization
- ⚡ Efficient memory management

## 🔧 Installation

1. Clone the repository
```bash
git clone https://github.com/keremaygul/rar-recovery-tool.git
cd rar-recovery-tool
```

2. Install dependencies
```bash
pip install -r requirements.txt
```

3. Place `UnRAR.exe` in the project directory
   > Note: You can typically find UnRAR.exe in `C:\Program Files\WinRAR` if you have WinRAR installed

## 💻 Usage

1. Run the application:
```bash
python rar_password_recovery.py
```

2. Select your RAR file
3. Enter potential password keywords (separated by commas)
4. Adjust CPU core usage
5. Click "Start Recovery"

## ⚙️ How it Works

The tool generates various combinations of your keywords using:
- Case variations (upper/lower/mixed)
- Different separators (none, underscore, hyphen, dot)
- Multiple keyword combinations
- Smart permutations

## ⚠️ Disclaimer

This tool is for educational and password recovery purposes only. Use it only with files you own or have permission to access.

**Important CPU Usage Warning:**
- Using all CPU cores may cause system slowdown and high temperatures
- The developer is not responsible for any hardware damage or system instability
- Always monitor your system temperature when using high CPU settings
- It's recommended to leave at least 1-2 cores free for system stability
- Use multi-core settings at your own risk! 