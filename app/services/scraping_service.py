import os
import time
import re
import json
import urllib.robotparser
from urllib.parse import urljoin, urlparse
import tldextract

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import requests

IMPORTANT_KEYWORDS = [
    "about", "about-us", "who-we-are", "our-story", "overview", "company-info",
    "career", "careers", "job", "jobs", "join-us", "work-with-us", "vacancies", "hiring", "open-positions",
    "team", "leadership", "management", "our-people", "founder", "board-of-directors", "executives",
    "contact", "contact-us", "get-in-touch", "location", "locations", "office", "reach-us", "support",
    "service", "services", "solutions", "what-we-do", "offerings", "expertise", "capabilities",
    "product", "products", "platform", "tools", "software", "technology",
    "blog", "news", "insights", "articles", "media", "press", "resources", "updates",
    "case-studies", "clients", "portfolio", "testimonials", "projects", "customers", "partners",
    "events", "webinar", "seminar", "demo", "schedule", "book-demo", "conference",
    "docs", "documentation", "developer", "api"
]

MAX_LINKS_PER_SITE = 30

def is_allowed_by_robots(url):
    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    robots_url = urljoin(base, "/robots.txt")

    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(robots_url)
    try:
        rp.read()
    except:
        return True  # Assume allowed if robots.txt can't be fetched
    return rp.can_fetch("*", url)

def filter_links(base_url, all_links):
    filtered = set()
    for link in all_links:
        href = link.get("href")
        if not href:
            continue
        href = urljoin(base_url, href)
        text = href.lower()

        if any(keyword in text for keyword in IMPORTANT_KEYWORDS):
            filtered.add(href)

        if len(filtered) >= MAX_LINKS_PER_SITE:
            break

    return list(filtered)

def get_domain_name(url):
    ext = tldextract.extract(url)
    return f"{ext.domain}_{ext.suffix}"

def sanitize_filename(url):
    parsed = urlparse(url)
    path = parsed.path.replace("/", "_").strip("_")
    return path if path else "homepage"

def scrape_page_content(url):
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    driver = webdriver.Chrome(options=options)

    driver.get(url)
    time.sleep(2)
    html = driver.page_source
    driver.quit()

    soup = BeautifulSoup(html, "html.parser")
    for script in soup(["script", "style", "noscript"]):
        script.extract()

    text = soup.get_text(separator="\n", strip=True)
    return text

def scrape_company_site(base_url):
    print(f"\n🔍 Scraping: {base_url}")
    os.makedirs("company_pages", exist_ok=True)

    try:
        homepage_text = scrape_page_content(base_url)
        domain_folder = get_domain_name(base_url)
        folder_path = os.path.join("company_pages", domain_folder)
        os.makedirs(folder_path, exist_ok=True)

        # Save homepage
        homepage_file = os.path.join(folder_path, "homepage.txt")
        with open(homepage_file, "w", encoding="utf-8") as f:
            f.write(homepage_text)

        # Extract links from homepage
        soup = BeautifulSoup(homepage_text, "html.parser")
        page = requests.get(base_url)
        soup = BeautifulSoup(page.content, "html.parser")
        all_links = soup.find_all("a")

        filtered_links = filter_links(base_url, all_links)

        scraped_count = 0
        for link in filtered_links:
            if scraped_count >= 30:
                break

            if not is_allowed_by_robots(link):
                print(f"⛔ Skipping (robots.txt): {link}")
                continue

            try:
                content = scrape_page_content(link)
                filename = sanitize_filename(link)
                filepath = os.path.join(folder_path, f"{scraped_count+1:02d}_{filename}.txt")
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(content)
                print(f"✅ Saved: {link}")
                scraped_count += 1

            except Exception as e:
                print(f"❌ Failed scraping {link}: {e}")


    except Exception as e:
        print(f"❌ Error scraping {base_url}: {e}")


# === USAGE ===
company_urls = ["https://www.cognizant.com/in/en","https://www.zoho.com/" ,"https://www.amazon.in/",
        "https://www.hcltech.com/","https://www.ibm.com/", "https://dxc.com/us/en", "https://www.techmahindra.com/", "https://www.capgemini.com/",
        "https://hexaware.com/", "https://www.oracle.com/", "https://www.virtusa.com/", "https://atos.net/en/", "https://www.dell.com/en-in", 
        "https://www.mphasis.com/home.html", "https://www.freshworks.com/freshdesk/", "https://www.hpe.com/us/en/home.html", "https://kissflow.com/",
        "https://www.infosys.com/", "https://www.wipro.com/", "https://www.ltts.com/", "https://www.thoughtworks.com/", "https://www.altimetrik.com/",
        "http://photon.in/", "https://www.intellectdesign.com/", "https://www.ltimindtree.com/", "https://www.walmart.com/", "https://www.trimble.com/en"
        "https://www.3i-infotech.com/", "https://www.ideas2it.com/","https://www.incedoinc.com/", "https://www.chargebee.com/", "https://www.xoriant.com/",
        "https://www.logitech.com/en-in", "https://www.aziro.com/", "https://www.borngroup.com/", "https://hindujatech.com/", "https://www.inspirisys.com/",
        "https://www.birlasoft.com/", "https://www.spiderindia.com/", "https://www.way2smile.com/", "https://www.teamtweaks.com/", "https://pyramidionsolutions.com/",
        "https://www.happyfox.com/", "https://www.fourkites.com/", "https://www.contus.com/", "https://www.ramco.com/", "https://www.softsuave.com/"]

for url in company_urls:
    scrape_company_site(url)

print("\n✅ All Done.")
