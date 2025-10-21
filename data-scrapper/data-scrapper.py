from playwright.sync_api import sync_playwright
import string
import time

# Define the special character
TODAY_ANSWER = "Issho"

def accept_consent_and_select_manga(page):
    """
    Clicks the consent button if present and selects 'I've read the last chapter of the manga' from the dropdown.
    """
    # --- Step 1: Click the consent button ---
    try:
        page.wait_for_selector('button.fc-button.fc-cta-consent.fc-primary-button', timeout=15000)
        page.click('button.fc-button.fc-cta-consent.fc-primary-button')
        print("✅ Consent button clicked.")
    except:
        print("⚠️ Consent button not found (maybe already accepted).")

    # --- Step 2: Select 'manga' from dropdown ---
    try:
        page.wait_for_selector("select", timeout=15000)
        page.select_option("select", value="manga")
        print("✅ Selected: I've read the last chapter of the manga")
    except:
        print("⚠️ Could not find or select the dropdown option.")

def scrape_character_names(page):
    """
    Loops through letters a-z in the search box and collects all unique character names.
    Returns a set of names.
    """
    input_selector = 'input[placeholder="Character name, alias, epithet ..."]'
    page.wait_for_selector(input_selector)

    all_names = set()

    for letter in string.ascii_lowercase:
        print(f"🔠 Scraping names for letter: {letter}")

        # Click on the input box to focus it
        page.click(input_selector)

        # Clear previous input
        page.fill(input_selector, "")
        page.fill(input_selector, letter)

        # Wait for dropdown items to appear
        try:
            page.wait_for_selector(".IZ-select__menu-items .IZ-select__item", state="attached", timeout=5000)
        except:
            print(f"⚠️ No items found for {letter}")
            continue

        # Extract names
        items = page.query_selector_all(".IZ-select__menu-items .IZ-select__item")
        for item in items:
            full_text = item.inner_text().strip()
            clean_name = full_text.split("Alias:")[0].strip()
            if clean_name:
                all_names.add(clean_name)


    # Sort names alphabetically first
    sorted_names = sorted(all_names)

    # Remove the special name if present and append at the end
    if TODAY_ANSWER in sorted_names:
        sorted_names.remove(TODAY_ANSWER)
    sorted_names.append(TODAY_ANSWER)

    # Print results
    print("\n✅ Unique character names found:")
    for name in sorted_names:
        print(name)

    print(f"\nTotal unique names: {len(all_names)}")

    return sorted_names

def input_all_names(page, names):
    """
    Inputs all names into the text box and presses the guess button for each.
    """
    input_selector = 'input[placeholder="Character name, alias, epithet ..."]'
    enter_button_selector = ".guess-button"

    # Ensure input box is ready
    page.wait_for_selector(input_selector)
    page.click(input_selector)

    for name in names:
        # Clear input box before typing
        page.fill(input_selector, "")
        # Type the name
        page.fill(input_selector, name)
        # Click the guess button
        page.click(enter_button_selector)
        print(f"✅ Entered and submitted: {name}")
        # Small delay between entries
        page.wait_for_timeout(800)  # 0.8 seconds

import csv

def parse_classic_answers_and_save_csv(page, names, csv_filename="classic_answers.csv"):
    """
    Parses all classic-answer divs and writes a CSV with columns:
    Name, Gender, Affiliation, Devil Fruit, Haki, Last Bounty, Height, Origin, First Arc
    """
    # Wait for the answers container to appear
    page.wait_for_selector(".classic-answer")

    answers = page.query_selector_all(".classic-answer")

    data_rows = []

    # Loop through each classic-answer and extract info
    for idx, answer in enumerate(answers):
        squares = answer.query_selector_all(".square-container .square-content")

        # Name
        if idx < len(names):
            name = names[idx]
        else:
            name = "Issho"  # fallback if last one

        # Gender
        gender_text = squares[1].inner_text().strip()
        gender = "M" if "Male" in gender_text else "F"

        # Affiliation, Devil Fruit, Last Bounty, Height, Origin, First Arc
        affiliation = squares[2].inner_text().strip()
        devil_fruit = squares[3].inner_text().strip()

        # Haki processing
        haki_div = squares[4]
        haki_images = haki_div.query_selector_all("img.haki-image")
        haki_str = ""
        for img in haki_images:
            src = img.get_attribute("src")
            if "data:image/png;base64," in src:
                continue  # ignore base64 (empty)
            elif "Conqueror" in src:
                haki_str += "C"
            elif "Observation" in src:
                haki_str += "O"
            elif "Armament" in src:
                haki_str += "A"

        last_bounty = squares[5].inner_text().strip()
        height = squares[6].inner_text().strip()
        origin = squares[7].inner_text().strip()
        first_arc = squares[8].inner_text().strip()

        data_rows.append([name, gender, affiliation, devil_fruit, haki_str,
                          last_bounty, height, origin, first_arc])

    # Write to CSV
    with open(csv_filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Name", "Gender", "Affiliation", "Devil Fruit", "Haki",
                         "Last Bounty", "Height", "Origin", "First Arc"])
        writer.writerows(data_rows)

    print(f"✅ CSV saved: {csv_filename}")



def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto("https://onepiecedle.net/classic", timeout=60000)

        # Step 1: Consent + select manga
        accept_consent_and_select_manga(page)

        # Step 2: Scrape character names
        character_names = scrape_character_names(page)

        # Example: input all names
        input_all_names(page, character_names)

        parse_classic_answers_and_save_csv(page, character_names, "database.csv")


        # Optional: keep browser open to view
        page.wait_for_timeout(1000)
        browser.close()


if __name__ == "__main__":
    main()
