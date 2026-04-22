# 🤖 IXL Auto-Solver — Chromebook-Friendly

> **Note (Ethics & Policies):** This project is experimental and automates answering IXL math problems. **Do not use it to cheat** or violate your school’s acceptable-use policy, IXL’s Terms of Service, or any other rules. Use it for research, learning, or personal experimentation only, and always get explicit permission from your school or organization before running automation on managed devices or accounts.  
> (But honestly, I don't care that much. 😂)

---

## Overview
The **IXL Auto-Solver** is a Python script that automates solving text-based IXL math problems using **Selenium** for browser automation and the **Google Gemini API** for interpreting and solving problems.  
It currently supports text/number fill-in inputs. Future updates will add support for graphing, drag-and-drop, and multi-part forms.

---

## 📂 Repository Structure

```
ixl-auto-solver/
├── LICENSE
├── README.md
├── requirements.txt
├── ixl_solver_local.py
├── ixl_solver_colab.py
├── .gitignore
├── /assets/
│   ├── icon.png
│   ├── demo_screenshot.png
├── /notebooks/
│   └── setup_test.ipynb
└── /docs/
    └── troubleshooting.md
```

This layout ensures a clean, easy-to-maintain, and GitHub-friendly project.

---

## 🌟 Features & Compatibility

| Feature | Description |
|---|---|
| **Problem Solving** | Uses Gemini AI to parse the HTML of each question, interpret it, and compute the correct answer. |
| **Automation** | Logs in, navigates, submits answers, handles feedback, and stops when SmartScore = 100. |
| **Input Focus** | Currently supports fill-in-the-blank inputs; more coming in v2.0. |
| **Compatibility** | Works on Windows/PCs and Google Colab. **Chromebooks:** Best through **Google Colab** (recommended) or via ChromeOS Linux (Crostini) if allowed. Managed Chromebooks often restrict installs — check with IT first. |

---

## ⚠️ Chromebook-Specific Notes

### ✅ Recommended: Google Colab (Perfect for School Chromebooks)
- Runs entirely in the cloud, no local installs.
- The `ixl_solver_colab.py` script includes automatic Chrome/Driver setup.
- Advantages: works in browser, no Linux or Developer Mode needed.
- Limitation: Colab sessions time out if left inactive.

### 🧠 Alternative: ChromeOS Linux (Crostini)
If your Chromebook allows Linux apps and you have permission:
1. Enable Linux (Settings → Developers → Turn on Linux (Beta)).
2. Install Python 3.8+ and Chrome/Chromium.
3. Install dependencies:
   ```bash
   pip install selenium webdriver-manager google-generativeai beautifulsoup4 requests psutil
   ```
4. Run `ixl_solver_local.py` in the Linux terminal.  
*(Do not attempt without admin permission.)*

### 🌐 Other Options
- Use a cloud VM or personal PC via remote desktop.  
- Use cloud IDEs like GitHub Codespaces or Replit (if allowed).

---

## ⚙️ How the Script Works
1. **Web Scraping** – Selenium grabs the question’s HTML.  
2. **AI Processing** – Gemini AI decodes and solves it.  
3. **Submission & Check** – The answer is entered, submitted, and verified.

---

## 💾 Installing Dependencies

You can install dependencies **individually** or from `requirements.txt`:

### Option A — Manual Install
```bash
pip install selenium webdriver-manager google-generativeai beautifulsoup4 requests psutil
```

### Option B — Using requirements.txt
```bash
pip install -r requirements.txt
```

This ensures Colab or your local environment has everything needed for both the local and Colab versions.

---

## 🚀 Setup & Installation

### Prerequisites
- **Python 3.8+** (Colab already has it)  
- **Google Chrome / Chromium** (required for Selenium)  
- **Gemini API Key** (from Google AI Studio)

---

### 🧩 Step 0 — Install Browser Dependencies (**Colab Only**)
> Run this cell **before everything else** in your Colab notebook:
```python
# Install necessary packages for Selenium and Headless Chrome
!pip install -q selenium webdriver-manager
!apt-get update  # Update package list
!apt-get install -y chromium-browser  # Install the Chrome binary

# Check the path where the system installed Chrome
CHROME_PATH = '/usr/bin/chromium-browser'
print(f"Set Chrome binary path to: {CHROME_PATH}")
```

---

### Step 1 — Get Your Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/).  
2. Sign in and create an API key.  
3. Copy and save it for later.

---

### Step 2 — Clone or Download the Repository
- Download ZIP (Code → Download ZIP) → Unzip.  
  Files:
  - `ixl_solver_colab.py` – for Colab.  
  - `ixl_solver_local.py` – for PC/Linux.

Command-line (for local use):
```bash
git clone https://github.com/mumbojum2/ixl-auto-solver.git
cd ixl-auto-solver
```

---

### Step 3 — Choose Your Environment

#### 🖥️ Option A — Local Windows/PC
You can install using either the manual command or `requirements.txt`:
```bash
pip install -r requirements.txt
```
Edit credentials in `ixl_solver_local.py`:
```python
GEMINI_API_KEY = 'YOUR_GEMINI_API_KEY_HERE'
IXL_USERNAME = 'YOUR_IXL_USERNAME'
IXL_PASSWORD = 'YOUR_IXL_PASSWORD'
```
Then run:
```bash
python ixl_solver_local.py
```

#### ☁️ Option B — Google Colab (Recommended for Chromebooks)
1. Open Colab and create a new notebook.  
2. Run **Step 0** above.  
3. Copy `ixl_solver_colab.py` from GitHub (**Raw** view) and paste it into a new cell.  
4. Set credentials:
   ```python
   GEMINI_API_KEY = 'YOUR_GEMINI_API_KEY_HERE'
   IXL_USERNAME = 'YOUR_IXL_USERNAME'
   IXL_PASSWORD = 'YOUR_IXL_PASSWORD'
   ```
5. Run the cell. Chrome and Selenium will auto-install.  
6. Paste your IXL lesson URL when prompted.  
7. Keep the browser tab open while it runs.

---

## 🧰 Troubleshooting (Colab)
- If install fails: `Runtime → Restart runtime` → rerun cells.  
- Colab sessions timeout (~90 min).  
- Keep tab open to avoid disconnects.

---


## 📸 Demo
![IXL Auto-Solver Demo](assets/demo_screenshot.png)
---

## 🐍 Dedicated Scripts

| Script | Description |
|---|---|
| `ixl_solver_local.py` | For Windows/Linux (Crostini). |
| `ixl_solver_colab.py` | For Colab — includes Chrome install code. |

---

## 📜 License
Licensed under the **MIT License** (see LICENSE file).

---

## 👤 Authorship & Credits

| Role | Author | GitHub |
|---|---:|---|
| Primary Author | mumbojum2 | [github.com/mumbojum2](https://github.com/mumbojum2) |
