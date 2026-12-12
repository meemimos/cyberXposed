# Organisation logo sources

Every file in this folder must be listed here with the official page it came from.
Rules (checked by `scripts/validate.py`):

- Source: the organisation's own website, brand or media kit, or the logo shown on its Wikipedia article
  (Wikimedia Commons or English Wikipedia). Never a third-party logo site.
- Self-hosted here; never hotlinked.
- SVG preferred; otherwise PNG or WebP at 128×128. Maximum 10 KB.
- Only for confirmed incidents. Records with `"unverified": true` keep the generated initials.
- Logos are trademarks of their owners, used only to identify the organisation (see the footer disclaimer).

Add a logo with `python3 scripts/add_logo.py "<Organisation>" <official-image-url> <source-page-url>`,
or add an entry to `data/logo-sources.json` and push: the **Fetch logos** workflow downloads it, links it and rebuilds.
Locally: `pip install pillow cairosvg && python3 scripts/fetch_logos.py`.

| File | Organisation | Source page | Licence |
|---|---|---|---|
| 3cx-desktop-app.webp | 3CX Desktop App (3CX) | https://en.wikipedia.org/wiki/File:3cx_logo.svg | Public domain |
| airtasker.webp | Airtasker | https://en.wikipedia.org/wiki/File:Airtasker-logo.svg | Public domain |
| attorney-general-s-department.webp | Attorney-General's Department (Family Dispute Resolution Register) | https://en.wikipedia.org/wiki/File:AGD_Logo_(Australia).png | Fair use (non-free) |
| australia-post.webp | Australia Post | https://en.wikipedia.org/wiki/File:Australia_Post_logo.svg | Public domain |
| boost-juice.webp | Boost Juice (Retail Zoo) | https://en.wikipedia.org/wiki/File:Boost_Juice_logo.svg | Public domain |
| bunnings.webp | Bunnings (Wesfarmers) | https://en.wikipedia.org/wiki/File:Bunnings_logo.svg | Fair use (non-free) |
| co-op.webp | Co-op (Co-operative Group) | https://en.wikipedia.org/wiki/File:The_Co-Operative_clover_leaf_logo.svg | Public domain |
| coles.webp | Coles | https://en.wikipedia.org/wiki/File:Coles_logo.svg | Public domain |
| crown-resorts.webp | Crown Resorts | https://en.wikipedia.org/wiki/File:Crown_Resorts_logo.svg | Fair use (non-free) |
| cs-energy.webp | CS Energy | https://en.wikipedia.org/wiki/File:Cs_energy_logo.jpg | Fair use (non-free) |
| dan-murphy-s.webp | Dan Murphy's (Endeavour Group) | https://en.wikipedia.org/wiki/File:Dan-murphy's-brand.png | Fair use (non-free) |
| david-jones.webp | David Jones | https://en.wikipedia.org/wiki/File:David_Jones_Limited_Logo.svg | Public domain |
| doordash.webp | DoorDash (Global / AU) | https://en.wikipedia.org/wiki/File:DoorDash_Logo.svg | Public domain |
| dp-world-australia.webp | DP World Australia | https://en.wikipedia.org/wiki/File:DP_World_2021_logo.svg | Public domain |
| dymocks.webp | Dymocks | https://en.wikipedia.org/wiki/File:Dymocks_Booksellers_Logo.png | Fair use (non-free) |
| flight-centre.webp | Flight Centre Travel Group | https://en.wikipedia.org/wiki/File:Flight_Centre_company_logo_(Non-free).png | Fair use (non-free) |
| hwl-ebsworth.webp | HWL Ebsworth | https://en.wikipedia.org/wiki/File:New_HWL_Ebsworth_Logo.png | Public domain |
| iinet.webp | iiNet | https://en.wikipedia.org/wiki/File:iiNet_Logo.svg | Public domain |
| jaguar-land-rover.webp | Jaguar Land Rover | https://en.wikipedia.org/wiki/File:JLR_logo_2023.svg | Public domain |
| kaseya-vsa.webp | Kaseya VSA (REvil ransomware via MSPs) | https://en.wikipedia.org/wiki/File:Kaseya_logo_(2026).png | CC BY 4.0 |
| latitude-financial.webp | Latitude Financial Services | https://en.wikipedia.org/wiki/File:Latitude_Financial_Services_Logo.png | Fair use (non-free) |
| log4j-log4shell.webp | Log4j / Log4Shell (Apache) | https://en.wikipedia.org/wiki/File:Apache_Log4j_Logo.png | Apache License 2.0 |
| marks-spencer.webp | Marks & Spencer | https://en.wikipedia.org/wiki/File:M&S_logo.svg | Public domain |
| medibank.webp | Medibank | https://en.wikipedia.org/wiki/File:Medibank_logo_2013.svg | Fair use (non-free) |
| moveit-transfer.webp | MOVEit Transfer (Progress Software) | https://en.wikipedia.org/wiki/File:Progress_Software_logo.svg | Public domain |
| mydeal.webp | MyDeal (Woolworths Group) | https://en.wikipedia.org/wiki/File:Mydeal-logo.png | CC0 |
| nab.webp | NAB | https://en.wikipedia.org/wiki/File:National_Australia_Bank.svg | Public domain |
| nine-entertainment.webp | Nine Entertainment | https://en.wikipedia.org/wiki/File:Nine_Entertainment_logo_(2025).png | Fair use (non-free) |
| nissan-oceania.webp | Nissan Oceania | https://en.wikipedia.org/wiki/File:Nissan_Motor_Corporation_2020_logo.svg | Public domain |
| nova-scotia-power.webp | Nova Scotia Power | https://en.wikipedia.org/wiki/File:Nova_Scotia_Power_Emera.png | Fair use (non-free) |
| nsw-online-registry.webp | NSW Online Registry (Department of Communities and Justice) | https://en.wikipedia.org/wiki/File:NSW_Department_of_Communities_and_Justice_logo.png | Fair use (non-free) |
| optus.webp | Optus | https://en.wikipedia.org/wiki/File:Optus_logo.svg | Public domain |
| origin-energy.webp | Origin Energy | https://en.wikipedia.org/wiki/File:Origin_Energy_logo.svg | Fair use (non-free) |
| packagist.webp | Packagist (PHP / Composer packages) | https://en.wikipedia.org/wiki/File:Logo-composer-transparent.png | MIT |
| pizza-hut-australia.webp | Pizza Hut Australia | https://en.wikipedia.org/wiki/File:Pizza_Hut_(2019).svg | Public domain |
| qantas.webp | Qantas | https://en.wikipedia.org/wiki/File:Qantas_Airways_logo_2016.svg | Fair use (non-free) |
| regional-australia-bank.webp | Regional Australia Bank | https://en.wikipedia.org/wiki/File:Regional_australia_bank-logo-2017.png | Public domain |
| salesloft.webp | Salesloft Drift / Salesforce (UNC6395) | https://en.wikipedia.org/wiki/File:Salesloft-new-logo.png | CC BY 4.0 |
| snowflake.webp | Snowflake customer accounts (UNC5537) | https://en.wikipedia.org/wiki/File:Snowflake_Logo.svg | Public domain |
| telstra.webp | Telstra (third-party rewards supplier) | https://en.wikipedia.org/wiki/File:Telstra_logo.svg | Public domain |
| the-iconic.webp | THE ICONIC | https://en.wikipedia.org/wiki/File:The_Iconic_logo.svg | Fair use (non-free) |
| ticketek.webp | Ticketek | https://en.wikipedia.org/wiki/File:Ticketek_Logo_Blue_on_White_-_2014.png | Fair use (non-free) |
| university-of-notre-dame-australia.webp | University of Notre Dame Australia | https://en.wikipedia.org/wiki/File:The_University_of_Notre_Dame_Australia_Logo.svg | Fair use (non-free) |
| village-roadshow-theme-parks.webp | Village Roadshow Theme Parks (accesso) | https://en.wikipedia.org/wiki/File:Village_Roadshow_Theme_Parks_logo.png | Fair use (non-free) |
| western-sydney-university.webp | Western Sydney University | https://en.wikipedia.org/wiki/File:Logo_of_Western_Sydney_University.png | Fair use (non-free) |
| westjet.webp | WestJet | https://en.wikipedia.org/wiki/File:WestJetLogo2018.svg | Public domain |
| woolworths.webp | Woolworths | https://en.wikipedia.org/wiki/File:Woolworths_Group_logo_2022.svg | Fair use (non-free) |
