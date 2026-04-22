import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, ElementNotInteractableException
import time
import logging
import sys
import re
import os
import signal
import psutil

# --- 1. CONFIGURATION & METADATA ---
__author__ = "mumbojum2"
__credits__ = "https://github.com/mumbojum2"
__version__ = "1.1.0"

# --- Gemini API Configuration ---
# NOTE: Replace with your actual key
GEMINI_API_KEY = 'YOUR_GEMINI_API_KEY_HERE'
GEMINI_MODEL = 'gemini-2.5-flash-lite'
GEMINI_CLIENT = None # Global client, initialized in __main__

# --- IXL Credentials ---
IXL_USERNAME = 'YOUR_IXL_USERNAME'
IXL_PASSWORD = 'YOUR_IXL_PASSWORD'

# --- Environment Setup (Determined at runtime) ---
COLAB_CHROME_BINARY_PATH = None


# --- 2. INITIALIZATION & UTILITIES ---

# Configure logging to print to standard output
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

from webdriver_manager.chrome import ChromeDriverManager
import google.generativeai as genai


def initialize_colab_environment():
    """
    Checks if running in Colab and installs necessary packages (Chrome/Chromium).
    Returns the path to the installed Chrome binary.
    """
    global COLAB_CHROME_BINARY_PATH
    if 'google.colab' in sys.modules:
        logger.info("[SETUP] Colab environment detected. Installing dependencies...")

        # Install the official Google Chrome binary for stability
        try:
            !apt-get update > /dev/null
            !wget -q -O - https://dl-ssl.google.com/linux/linux_signing_key.pub | apt-key add -
            !sh -c 'echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google-chrome.list'
            !apt-get update > /dev/null
            !apt-get install -y google-chrome-stable > /dev/null
            !pip install -q selenium webdriver-manager google-generativeai beautifulsoup4 requests

            COLAB_CHROME_BINARY_PATH = '/usr/bin/google-chrome'
            logger.info(f"[SETUP] Chrome binary path set to: {COLAB_CHROME_BINARY_PATH}")
        except Exception as e:
            logger.error(f"[SETUP] Colab dependency installation failed: {e}")
            COLAB_CHROME_BINARY_PATH = None
    else:
        logger.info("[SETUP] Local environment detected.")

    return COLAB_CHROME_BINARY_PATH

def kill_chromedriver_processes():
    """ kills existing chromedriver processes (mostly for local Windows/Linux runs)."""
    if os.name != 'posix':
        logger.info("Checking for and killing any existing ChromeDriver processes.")
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] == 'chromedriver.exe':
                try:
                    os.kill(proc.pid, signal.SIGTERM)
                    logger.info(f"Killed ChromeDriver process with PID {proc.pid}")
                except Exception as e:
                    logger.warning(f"Failed to kill ChromeDriver process {proc.pid}: {e}")

def create_driver():
    """
    Initializes a Selenium WebDriver instance, configured for headless
    operation in Colab/Linux environments.
    """
    chrome_options = Options()

    # CRITICAL: Colab/Linux stability arguments
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--disable-setuid-sandbox')
    chrome_options.add_argument('--window-size=1920,1080')

    # Set the binary path if running in Colab
    if COLAB_CHROME_BINARY_PATH:
        chrome_options.binary_location = COLAB_CHROME_BINARY_PATH

    # Standard options
    chrome_options.add_argument('--ignore-certificate-errors')
    chrome_options.add_argument('--log-level=3')
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)

    # Use WebDriver Manager to ensure the correct driver is downloaded
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=chrome_options)


# --- 3. DATA EXTRACTION AND API COMMUNICATION ---

def extract_raw_question_html(html_content):
    """
    Finds and returns the HTML chunk containing the question and submission fields.
    Prioritizes the most comprehensive element.
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    section = soup.find('section', class_='question-and-submission-view')
    if not section:
        section = soup.find('section', class_='question-view')

    return str(section) if section else ""

def get_gemini_answer(raw_html):
    """
    Sends the question HTML to the Gemini API for solving and extracts the answer.
    """
    global GEMINI_CLIENT

    # Define a clear, constrained prompt for reliable output parsing
    system_instruction = (
        "You are an expert math solver. Analyze the provided HTML, extract the math problem, solve it, "
        "and return a single, plain text string with **only** the format: "
        "Question: [extracted problem] Answer: [final numerical answer or expression]. "
        "Do not include any other text, greetings, or explanations."
    )

    full_prompt = (
        f"--- START QUESTION HTML ---\n{raw_html}\n--- END QUESTION HTML ---\n"
        "Solve the problem above and format your response strictly as instructed."
    )

    if GEMINI_CLIENT is None:
        logger.error("Gemini client is not initialized.")
        return None

    for attempt in range(2):
        try:
            logger.info(f"Sending prompt to Gemini (attempt {attempt + 1})")

            response = GEMINI_CLIENT.generate_content(
                contents=[system_instruction, full_prompt],
                generation_config=dict(max_output_tokens=100, temperature=0.0)
            )

            if response.text:
                response_text = response.text.strip()
                logger.info(f"Received raw response: {response_text[:75]}...")

                # Use regex to parse the required format
                match = re.search(r'Question:\s*(.+?)\s*Answer:\s*(.+)', response_text, re.DOTALL | re.IGNORECASE)
                if match:
                    return {'question': match.group(1).strip(), 'answer': match.group(2).strip()}
                else:
                    logger.warning("Could not parse Question/Answer from response format.")
                    if len(response_text.split()) < 5:
                        # Fallback for simple single-word answers that didn't follow the format
                        return {'question': 'Format Parse Error (AI fallback)', 'answer': response_text}

        except Exception as e:
            logger.error(f"Error during Gemini API call: {e}")

    return None


# --- 4. SELENIUM INTERACTION LOGIC ---

def handle_feedback(driver, wait):
    """Checks for feedback (correct/incorrect/100%) and clicks 'Got it' if necessary."""
    time.sleep(3)
    html_content = driver.page_source
    soup = BeautifulSoup(html_content, 'html.parser')

    # Check for SmartScore 100
    smartscore_span = soup.find('span', class_='smartscore-text')
    if smartscore_span and smartscore_span.get_text(strip=True) == '100':
        logger.info("SmartScore reached 100%. Script complete.")
        print("\n\n🎉 SmartScore: 100! Script complete. 🎉")
        return True

    # Check for incorrect feedback
    incorrect_header = soup.find('h2', class_='feedback-header correct')
    if incorrect_header and 'Sorry, incorrect' in incorrect_header.get_text():
        logger.info("Incorrect answer detected. Attempting to click 'Got it'.")
        print("❌ Incorrect. Moving to next question...")

        try:
            # Scroll to make button visible and click
            got_it_button = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(@class, 'crisp-button ') and contains(text(), 'Got it')]")))
            driver.execute_script("arguments[0].click();", got_it_button)
            logger.info("'Got it' button clicked via JS.")
            time.sleep(3)
            return False
        except Exception as e:
            logger.error(f"Could not find or click 'Got it' button: {e}")
            return False

    # Assume correct (IXL auto-advances)
    logger.info("Correct answer or auto-advance detected.")
    print("✅ Correct! Waiting for next question...")
    time.sleep(3)
    return False

def process_single_question(driver, wait):
    """Main loop logic for a single question: extraction, solving, and submission."""
    # Ensure the input field is ready
    try:
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".fillIn, input[type='text']")))
    except TimeoutException:
        logger.error("Timed out waiting for the question input field. IXL session may be over.")
        return True

    raw_html = extract_raw_question_html(driver.page_source)
    if not raw_html:
        logger.error("Could not extract question HTML.")
        return False

    structured_response = get_gemini_answer(raw_html)

    if structured_response and structured_response['answer'] != 'N/A':
        question = structured_response.get('question', 'N/A')
        answer = structured_response.get('answer', 'N/A')

        print(f"\n--- Question Solved ---")
        print(f"Problem: {question}")
        print(f"Answer: {answer}\n")

        # Submit answer
        try:
            input_field = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".fillIn, input[type='text']")))
            input_field.clear()
            input_field.send_keys(str(answer))

            submit_button = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Submit') and @class='crisp-button']")))
            driver.execute_script("arguments[0].click();", submit_button)
            logger.info("Answer submitted.")
        except Exception as submit_e:
            logger.error(f"Submission error: {submit_e}")

        # Handle feedback
        return handle_feedback(driver, wait)
    else:
        logger.error("Failed to get a valid answer from the AI. Skipping question.")
        return False

def fetch_and_process_ixl(course_url):
    """Orchestrates the browser navigation, login, and question loop."""
    logger.info(f"Starting IXL session for URL: {course_url}")
    kill_chromedriver_processes() # Only effective on local machines

    driver = None
    try:
        driver = create_driver()
    except Exception as e:
        logger.critical(f"Driver initialization failed. Ensure Chrome is installed and updated: {e}")
        return

    try:
        driver.get(course_url)
        wait = WebDriverWait(driver, 15)

        # Handle initial modals (e.g., "Keep exploring")
        try:
            explore_button = wait.until(EC.element_to_be_clickable((By.CLASS_NAME, 'explore-btn')))
            driver.execute_script("arguments[0].click();", explore_button)
            wait.until(EC.invisibility_of_element_located((By.CLASS_NAME, 'ixl-modal-mask')))
            logger.info("Initial modal dismissed.")
        except:
            logger.info("No initial modal found.")

        # Handle login
        try:
            username_field = wait.until(EC.presence_of_element_located((By.ID, "qlusername")))
            username_field.send_keys(IXL_USERNAME)
            driver.find_element(By.ID, "qlpassword").send_keys(IXL_PASSWORD)
            driver.find_element(By.ID, "qlsubmit").click()
            logger.info("Login credentials submitted.")

            # Wait for the question page to load after successful login
            WebDriverWait(driver, 60).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'question-view'))
            )
            logger.info("Successfully navigated to the question page.")
        except:
            logger.info("Login fields not found. Assuming already logged in or page structure is different.")
            WebDriverWait(driver, 60).until(
                EC.presence_of_element_located((By.CLASS_NAME, 'question-view'))
            )
            logger.info("Question view confirmed.")

        # Main question loop
        while True:
            if process_single_question(driver, wait):
                break # Script stops if SmartScore 100 is reached
            time.sleep(1)

    except Exception as e:
        logger.error(f"An unexpected error occurred during the session: {e}")

    finally:
        if driver:
            logger.info("Session concluding. Closing browser.")
            driver.quit()


# --- 5. MAIN EXECUTION ---

if __name__ == "__main__":

    # Run Colab setup before anything else
    initialize_colab_environment()

    try:
        logger.info(f"--- IXL Auto-Solver v{__version__} ---")

        # Initialize Gemini Client
        genai.configure(api_key=GEMINI_API_KEY)
        GEMINI_CLIENT = genai.GenerativeModel(model_name=GEMINI_MODEL)

        ixl_course_url = input("Enter the IXL course URL: ").strip()

        if not ixl_course_url.startswith('http'):
            logger.error("Invalid URL format. Please enter a full URL.")
        else:
            fetch_and_process_ixl(ixl_course_url)

    except KeyboardInterrupt:
        logger.info("Script manually interrupted by user (Ctrl+C).")
    except Exception as e:
        logger.critical(f"A critical error occurred: {e}")