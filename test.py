import requests
from bs4 import BeautifulSoup
import asyncio
from playwright.async_api import async_playwright
import time

def scrape_espncricinfo():
    url = "https://www.espncricinfo.com/series/prudential-world-cup-1983-60832/india-vs-west-indies-final-65090/full-scorecard"  
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9',
        'Referer': 'https://www.google.com/',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }

    scraped_html_sections = []

    # --- Attempt fast scrape with requests ---
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status() # Raise an exception for HTTP errors
        soup = BeautifulSoup(response.text, 'html.parser')

        # Find India's and West Indies' score summaries
        score_summary_elements = soup.find_all('div', class_='ci-score-summary-detail')
        if len(score_summary_elements) >= 1:
            scraped_html_sections.append(str(score_summary_elements[0])) # India's score
        if len(score_summary_elements) >= 2:
            scraped_html_sections.append(str(score_summary_elements[1])) # West Indies' score

        # Find Indian bowling figures table (from West Indies' innings)
        all_scorecard_tables = soup.find_all('table', class_='ci-scorecard-table')
        if len(all_scorecard_tables) > 1:
            indian_bowling_table = all_scorecard_tables[1] # 0-indexed, so second is index 1
            scraped_html_sections.append(str(indian_bowling_table))

        # Find match result
        match_result_element = soup.find('div', class_='ci-match-status-summary')
        if match_result_element:
            scraped_html_sections.append(str(match_result_element))

        if len(scraped_html_sections) == 4: # All expected elements found
            return scraped_html_sections

    except (requests.exceptions.RequestException, IndexError):
        pass # Fallback to Playwright

    # --- Fallback to Playwright if requests failed or didn't find all elements ---
    async def playwright_scrape():
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.set_extra_http_headers(headers)

            try:
                await page.goto(url, wait_until='domcontentloaded', timeout=60000)

                # Wait for critical selectors to ensure content is loaded
                await page.wait_for_selector('div.ci-score-summary-detail', timeout=30000)
                await page.wait_for_selector('table.ci-scorecard-table', timeout=30000)
                await page.wait_for_selector('div.ci-match-status-summary', timeout=30000)

                playwright_sections = []

                # India's and West Indies' score summaries
                score_summary_divs_pw = await page.query_selector_all('div.ci-score-summary-detail')
                if len(score_summary_divs_pw) >= 1:
                    playwright_sections.append(await score_summary_divs_pw[0].evaluate('node => node.outerHTML'))
                if len(score_summary_divs_pw) >= 2:
                    playwright_sections.append(await score_summary_divs_pw[1].evaluate('node => node.outerHTML'))

                # Indian bowling figures table (second ci-scorecard-table)
                all_scorecard_tables_pw = await page.query_selector_all('table.ci-scorecard-table')
                if len(all_scorecard_tables_pw) > 1:
                    playwright_sections.append(await all_scorecard_tables_pw[1].evaluate('node => node.outerHTML'))

                # Match result
                match_result_pw = await page.query_selector('div.ci-match-status-summary')
                if match_result_pw:
                    playwright_sections.append(await match_result_pw.evaluate('node => node.outerHTML'))

                return playwright_sections

            except Exception as e:
                return []
            finally:
                await browser.close()

    return asyncio.run(playwright_scrape())