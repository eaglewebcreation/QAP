#!/usr/bin/env python3
"""Quality Asphalt Paving site generator.

Run from anywhere:  python3 -I _build/build.py
It writes the finished site into the repo root (index.html, page folders, assets/,
sitemap.xml, robots.txt, llms.txt, .htaccess, 404.html).

Everything SEO lives in this file: SITE (business facts), PAGES (per-page title,
description, H1, schema) and the schema helpers. See _build/SEO-LAUNCH.md for the
launch checklist. Lines marked TODO need an answer from the client.
"""
import hashlib
import html
import json
import os
import re
import shutil
from datetime import date

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ---------------------------------------------------------------------------
# Switches for launch
# ---------------------------------------------------------------------------
PREVIEW = False  # this branch is the live version for qap-inc.com; main stays the preview. LAUNCH: set False -> drops noindex, preview banner, robots Disallow; form goes live
BASE_URL = "https://qap-inc.com"  # one main address, no www (what the old site and Google use)
# Off until Hostinger has issued qap-inc.com's security certificate (it can only do that after the domain points
# to it), so the site opens on http in those first minutes. Then set True, rebuild and push.
FORCE_HTTPS = True  # certificate active since Dec 29, 2026
FORM_TO = "landon@qap-inc.com"  # Landon, Dec 15: send all quotes here
# Talon, Dec 29: use FormSubmit (mail from the website's own server landed in spam). site.js sends the form; this
# address is only the way through for a visitor without JavaScript. The first send from qap-inc.com makes FormSubmit
# email FORM_TO an activation link, and nothing is delivered until it's clicked. The preview sends nothing.
FORM_ACTION = "#estimate" if PREVIEW else f"https://formsubmit.co/{FORM_TO}"

SITE = {
    "name": "Quality Asphalt Paving",
    "legal": "Quality Asphalt Paving, Inc.",
    "tagline": "For the road ahead.",
    "phone": "(307) 587-7283",
    "phone_vanity": "(307) 587-PAVE",
    "tel": "+13075877283",
    "since": 1997,
    # Landon, Dec 15: keep 7 to 5. Office line only; his cell stays off the site.
    "hours_text": "Monday to Friday, 7 am to 5 pm",
    "hours_schema": {"days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "07:00:00", "closes": "17:00:00"},
    # Landon, Dec 15: shop address, OK to show.
    "street": "172 Blackburn St. Unit A",
    "city": "Cody",
    "region": "WY",
    "zip": "82414",
    "show_address": True,
    "geo": (44.53964, -109.04239),  # US Census geocoder, for the shop address
    "google_reviews": "https://share.google/ezcEVABEkiIx5KYkc",
    "same_as": [
        "https://www.instagram.com/qualityasphaltpaving/",
        "https://www.linkedin.com/company/quality-asphalt-paving-inc./",
        "https://www.facebook.com/167919516592416",  # hidden data only, never in page copy
        "https://business.codychamber.org/list/member/quality-asphalt-paving-inc-6354",
    ],
}

TOWNS = [
    # slug, name, photo. Riverton and Lander are growth areas (Talon, Dec 15): write them
    # as "we serve this area", never as past jobs there.
    ("cody", "Cody", "roller-mountain-road"),
    ("powell", "Powell", "strip-mall-lot"),
    ("lovell", "Lovell", "forest-drive"),
    # Landon, Dec 28: added Worland, Ten Sleep, Thermopolis and Greybull/Basin. Ten Sleep (about 250
    # people) is a section on the Worland page, not a thin page of its own.
    ("greybull-basin", "Greybull and Basin", "commercial-lot-rolling"),
    ("worland", "Worland", "shop-lot-new"),
    ("thermopolis", "Thermopolis", "clinic-lot-roller"),
    ("riverton", "Riverton", "dealer-lot-trucks"),
    ("lander", "Lander", "gate-driveway"),
]

# Town pages are hidden (Talon, Dec 28: QAP doesn't want to pay for the extra pages). Their content stays in
# TOWNS and TOWN_COPY below. Set this to True and rebuild to bring the pages, their links and sitemap lines back.
SHOW_TOWN_PAGES = False

# Towns each page covers (schema), and the county grouping used in the footer, FAQ and llms.txt.
TOWN_CITIES = {"greybull-basin": ["Greybull", "Basin"], "worland": ["Worland", "Ten Sleep"]}
COUNTIES = [
    # county, [(link text, path)]
    ("Park County", [("Cody", "/asphalt-paving-cody-wy/"), ("Powell", "/asphalt-paving-powell-wy/")]),
    ("Big Horn County", [("Lovell", "/asphalt-paving-lovell-wy/"), ("Greybull and Basin", "/asphalt-paving-greybull-basin-wy/")]),
    ("Washakie County", [("Worland", "/asphalt-paving-worland-wy/"), ("Ten Sleep", "/asphalt-paving-worland-wy/#ten-sleep")]),
    ("Hot Springs County", [("Thermopolis", "/asphalt-paving-thermopolis-wy/")]),
    ("Fremont County", [("Riverton", "/asphalt-paving-riverton-wy/"), ("Lander", "/asphalt-paving-lander-wy/")]),
]

# ---------------------------------------------------------------------------
# Real reviews, word for word. Never invent one.
# ---------------------------------------------------------------------------
REVIEWS = [
    {
        "text": "Great Locally Owned Business! Wonderful Staff & Outstanding Work! Thank You Quality Asphalt Paving Inc.",
        "who": "Rocky Mountain Decals & Vinyl LLC",
        "where": "Google review",
        "stars": 5,
    },
    # TODO: add more 5-star reviews word for word as they come in.
]

# ---------------------------------------------------------------------------
# Services (the four main pages besides home)
# ---------------------------------------------------------------------------
SERVICES = [
    {
        "slug": "asphalt-driveways",
        "nav": "Driveways",
        "short": "Driveways & private roads",
        "title": "Asphalt Driveways in Cody, WY | Quality Asphalt Paving",
        "desc": "New asphalt driveways, private roads and gravel-to-asphalt conversions, with the base and drainage done first. Licensed and insured. Free estimates.",
        "h1": "Asphalt driveways and private roads",
        "kicker": "Residential paving",
        "photo": "gate-drive-wide",  # Talon's pick, Dec 28 (gate-driveway cropped above the cones)
        "gallery": ["mountain-home-drive", "log-home-drive", "forest-drive"],
        "card": "New driveways, long lanes and gravel-to-asphalt conversions.",
        "intro": [
            "A new asphalt driveway changes how a place looks and how it works every day. We pave new driveways, long ranch and cabin roads, and turn worn gravel drives into asphalt.",
            "Most driveway problems start under the surface, so every job starts with the base: grade, gravel and drainage. Then we pave, roll and leave a clean edge.",
        ],
        "includes": [
            ("New driveways", "Homes, shops and cabins, short or long."),
            ("Private roads and lanes", "Long drives and shared roads to rural property."),
            ("Gravel to asphalt", "We check your gravel base and pave over it when it's ready."),
            ("Aprons and turnarounds", "Where the drive meets the road, and room to turn a trailer."),
            ("Base and drainage", "Grading so water runs off the drive, not under it."),
            ("Repairs on older drives", "Patching and overlays when the base is still sound."),
        ],
        "faqs": [
            ("How soon can I drive on a new asphalt driveway?",
             "You can usually walk on it the next day and drive on it after a few days. It depends on the temperature, and many times you can drive on it the next day. We'll tell you what to expect for your job."),
            ("How long does it take to pave a driveway?",
             "Typically 1 to 2 days, depending on the size. We do the prep first, then pave."),
            ("How thick is a new asphalt driveway?",
             "When we build a driveway from the beginning, we put down 4 to 6 inches of base, then 3 inches of asphalt. On an existing asphalt or gravel drive, most of the time we shape the material that's there and pave on top."),
            ("Can you pave over my gravel driveway?",
             "Most of the time, yes. We shape the gravel that's there and pave on top. We check it during the free estimate and tell you if it needs more gravel or grading first."),
            ("How long does an asphalt driveway last?",
             "Up to about 20 years when it's well built and looked after, according to the Colorado Asphalt Pavement Association. Water under the surface, heavy loads and ignored cracks shorten that."),
            ("What decides the price of a driveway?",
             "Mostly the size, the condition of the base, how thick the asphalt needs to be, and the site itself: slope, access and distance. We look at it in person, and the estimate is free."),
            ("How does asphalt do in cold winters?",
             "It handles cold well as long as water can't sit under it. The damage starts when water gets into a crack, freezes and pushes the surface up, so good drainage and early patching matter most."),
            ("How do I take care of a new driveway?",
             "Keep heavy trucks off the edges, don't turn your wheels while the car is parked in the first weeks, and keep water moving off the surface. We go over it with you when the job is done."),
        ],
    },
    {
        "slug": "parking-lot-paving",
        "nav": "Parking Lots",
        "tab": "Commercial",  # menu tab only (Talon, Dec 28); everything else keeps "parking lot"
        "short": "Parking lots & commercial",
        "title": "Parking Lot Paving in Cody, WY | Quality Asphalt Paving",
        "desc": "Commercial asphalt paving: new parking lots, overlays on worn lots, drainage fixes and patching for shops, offices and dealerships. Free estimates.",
        "h1": "Parking lot and commercial paving",
        "kicker": "Commercial paving",
        "photo": "medical-campus-lot",  # Landon's photos, Dec 15
        "gallery": ["restaurant-lot-new", "gated-yard-road", "clinic-lot-roller"],
        "card": "New lots, overlays and drainage fixes for businesses.",
        "intro": [
            "Your parking lot is the first thing customers drive on. We pave new lots at new buildings and put new surfaces on worn ones, for shops, offices, clinics, churches and dealerships.",
            "Before we start, we walk the lot with you and plan which sections close when, so you know what to expect each day.",
        ],
        "includes": [
            ("New commercial lots", "Base, grade and paving at new buildings."),
            ("Overlays", "A new layer of asphalt over a lot with a solid base."),
            ("Drainage and grade fixes", "Low spots and standing water corrected before paving."),
            ("Patching and potholes", "Failed sections cut out and replaced."),
            ("Hauling and base work", "Gravel and recycled asphalt brought in and packed."),
            ("Shop and equipment yards", "Heavy-use areas around metal buildings and shops."),
            # Landon, Dec 15: striping, seal coating and crack sealing belong to another company they are buying. Keep them off this site.
        ],
        "faqs": [
            ("Can you pave our lot in sections so we can stay open?",
             "Yes. We can split the work so part of the lot stays usable. Every lot is different, so we go over the schedule with you before we start."),
            ("How long does it take to pave a parking lot?",
             "Typically 1 to 2 days. A new lot built from the ground up can take up to a couple of weeks."),
            ("What's the difference between an overlay and a new lot?",
             "An overlay puts a new layer of asphalt over a lot whose base is still solid. If the base has failed, it has to be fixed or replaced first. We'll tell you which one your lot needs."),
            ("Will asphalt hold up to heavy trucks and equipment?",
             "Yes, when it's built for them. Heavy loads need a deeper base and thicker asphalt than a car driveway, so tell us the heaviest thing that will use it."),
            ("Our lot holds water after a storm. Can that be fixed?",
             "Usually. Standing water means the grade is off or a spot has settled. We find the low area, correct it and repave so the water runs off."),
            ("Do you give written estimates for commercial jobs?",
             "Yes. Estimates are free, and we can put the scope of work and the price in writing. Every commercial job is different, so tell us what you need the estimate to cover."),
        ],
    },
    {
        "slug": "asphalt-repair",
        "nav": "Repair",
        "short": "Repair, patching & overlays",
        "title": "Asphalt Repair in Cody, WY | Quality Asphalt Paving",
        "desc": "Pothole repair, cut-and-patch of failed asphalt and overlays on worn surfaces for driveways, parking lots and private roads. Free estimates.",
        "h1": "Asphalt repair, patching and overlays",
        "kicker": "Repairs",
        "photo": "downtown-lot-overlay",
        "gallery": ["commercial-lot-rolling", "clinic-lot-roller", "roller-mountain-road"],
        "card": "Potholes, failed spots and worn surfaces put right.",
        "intro": [
            "Potholes and cracks grow with every freeze and thaw. We cut out failed spots, fix potholes and put new overlays on worn surfaces for homes, businesses and private roads.",
            "A patch only lasts if the problem underneath is fixed, so we look at what caused the damage before we pave over it.",
        ],
        "includes": [
            ("Pothole repair", "Holes cut square, filled and packed, not just topped off."),
            ("Cut and patch", "Soft or broken areas removed down to a solid base."),
            ("Overlays", "A new wearing surface on asphalt that is worn but stable."),
            ("Edges and aprons", "Crumbling edges and road connections rebuilt."),
            ("Water damage", "Repairs that also deal with where the water is coming from."),
        ],
        "faqs": [
            ("Should I patch, or do I need a whole new surface?",
             "If the trouble is in a few spots and the rest is solid, patching makes sense. If cracks run across most of the surface, an overlay or new pavement usually makes more sense. A patch usually costs more per square foot, but less overall than tearing out and replacing, because the area is small. An overlay is the cheapest way to pave, since it uses less asphalt than replacing it. We'll show you what we see."),
            ("When is the best time of year for asphalt repair?",
             "Asphalt goes down in warm weather, so our paving season typically runs from April to November. You can call any time of year to get on the schedule."),
            ("Do you take small patch jobs?",
             "Yes. We do small patch jobs as well as full driveways and parking lots. Tell us the size and location when you call."),
            ("Why do potholes keep coming back?",
             "Most come back because water got under the asphalt. A lasting repair removes the soft area, firms up the base and seals the edges of the patch."),
        ],
    },
    {
        "slug": "gravel-recycled-asphalt",
        "nav": "Gravel & Millings",
        "short": "Gravel & recycled asphalt",
        "title": "Gravel & Millings in Cody, WY | Quality Asphalt Paving",
        "desc": "We haul and install gravel and recycled asphalt millings for driveways, yards, lots and ranch roads. A firm, low-dust surface that costs less than paving.",
        "h1": "Gravel and recycled asphalt",
        "kicker": "Hauling and install",
        "photo": "crew-convoy-canyon",
        "gallery": ["roller-mountain-road", "commercial-lot-rolling", "shop-lot-new"],
        "card": "Gravel and millings hauled, spread and packed.",
        "intro": [
            "We haul and install gravel and recycled asphalt products. Recycled asphalt, also called millings, packs hard into a firm surface with less dust than gravel, for less than the cost of new asphalt.",
            "It works well on driveways, shop yards, equipment lots and ranch roads, and it makes a solid base if you decide to pave later.",
        ],
        "includes": [
            ("Gravel hauling and spreading", "Road base and gravel delivered and spread."),
            ("Recycled asphalt install", "Millings laid, graded and rolled tight."),
            ("Base for future paving", "Get a firm surface now and pave on it later."),
            ("Yards and equipment lots", "Surfaces that hold up to trucks and machinery."),
            ("Grading and compaction", "Shaped to drain and packed to stay put."),
        ],
        "faqs": [
            ("What is recycled asphalt?",
             "It's old asphalt that has been ground up. Once it's laid and packed, it binds back together into a firm surface that sheds water and makes less dust than gravel."),
            ("Which is better, gravel or recycled asphalt?",
             "It depends on the use. Both cost less per square foot than new asphalt. Recycled asphalt packs firmer and makes less dust, so it suits drives and yards that see daily traffic."),
            ("Is recycled asphalt a good step before paving?",
             "It can be. A packed recycled asphalt base gives you a solid surface to drive on now and a good base if you pave later."),
            ("Do you deliver material only, or install it too?",
             "We do both. We haul and install, and depending on the job we can deliver gravel or millings without installing it. Ask when you call for your estimate."),
        ],
    },
]

# Heading, click-to-open steps and price factors, links inside the text, and comparison tables (Talon, Dec 28: "make the changes").
# Cost wording is Landon's (Dec 29 email, approved by Talon). He doesn't rank gravel against recycled asphalt, or a patch's total against an overlay's.
DETAILS = {
    "asphalt-driveways": {
        "covers": "What our driveway paving covers",
        "steps_h": "How a driveway job goes",
        "steps": [
            ("Look and measure", "We walk the drive with you, check the base and see where the water goes. The estimate is free."),
            ("Shape the base", "We grade it and pack it, adding gravel or recycled asphalt where it's needed."),
            ("Pave and roll", "Hot asphalt goes down, gets rolled tight and is finished along the edges."),
            ("Walk it with you", "We go over the finished drive and tell you when to start driving on it."),
        ],
        "price": [
            ("Size", "Length and width set how much asphalt the job takes."),
            ("Base", "A packed gravel drive that drains well needs less work than soft ground."),
            ("Thickness", "Drives that carry trucks or trailers need more asphalt and a deeper base."),
            ("Site", "Slope, tight turns and distance from our shop all count."),
        ],
        "links": [("turn worn gravel drives into asphalt", "gravel-recycled-asphalt"), ("Patching and overlays", "asphalt-repair")],
    },
    "parking-lot-paving": {
        "covers": "What our commercial paving covers",
        "steps_h": "How a parking lot job goes",
        "steps": [
            ("Walk the lot", "We measure, look for soft spots and standing water, and talk through how you use the lot."),
            ("Plan the work", "If you need to stay open, we go over which sections close and when before work starts."),
            ("Fix the base and grade", "Failed areas come out, and low spots are corrected."),
            ("Pave and roll", "New asphalt goes down and gets rolled tight."),
        ],
        "price": [
            ("Overlay or new", "A lot with a solid base can often take an overlay. A failed base has to be rebuilt."),
            ("Traffic", "Delivery trucks and equipment need thicker asphalt than cars."),
            ("Drainage", "Correcting low spots adds grading work."),
            ("Sections", "Working around your business hours can add trips."),
        ],
        "links": [("Patching and potholes", "asphalt-repair"), ("Gravel and recycled asphalt", "gravel-recycled-asphalt")],
    },
    "asphalt-repair": {
        "covers": "What our asphalt repair covers",
        "steps_h": "How a repair goes",
        "steps": [
            ("Find the cause", "We check whether it's water, a soft base or age."),
            ("Cut it out", "The broken area comes out down to solid base."),
            ("Rebuild and patch", "We firm up the base, then fill and pack new asphalt level with the old."),
        ],
        "price": [
            ("Number of spots", "How many there are, and how far apart."),
            ("Depth", "How deep the damage goes."),
            ("Water", "Whether drainage has to be dealt with first."),
            ("Patch or overlay", "Whether an overlay would now make more sense than more patches."),
        ],
        "links": [("businesses", "parking-lot-paving"), ("private roads", "asphalt-driveways")],
        "table": {
            "h": "Patch, overlay or replace?",
            "joins": "Should I patch, or do I need a whole new surface?",  # the table goes under this question's answer
            "cols": ["Patch", "Overlay", "Replace"],
            "rows": [
                ("When it fits", ["A few bad spots, and the rest is solid", "The surface is worn, but the base is still solid", "The base has failed, or cracks run across most of it"]),
                ("What we do", ["Cut out and refill the bad areas", "Put a new layer of asphalt on top", "Take it out, rebuild the base and pave new"]),
                ("Cost", ["More per square foot, but usually less overall than replacing", "The cheapest way to pave, since it uses less asphalt", "Usually the highest overall"]),
            ],
        },
    },
    "gravel-recycled-asphalt": {
        "covers": "What our gravel and millings work covers",
        "steps_h": "How a gravel or millings job goes",
        "steps": [
            ("Pick the material", "We talk through what will drive on it and what you want to spend."),
            ("Shape the ground", "We grade it so it drains."),
            ("Haul, spread and roll", "The material comes in, gets spread and is rolled tight."),
        ],
        "price": [
            ("Area and depth", "These set how many loads it takes."),
            ("Distance", "How far we haul the material."),
            ("Grading", "How much shaping the ground needs first."),
        ],
        "links": [("equipment lots", "parking-lot-paving"), ("if you decide to pave later", "asphalt-driveways")],
        "table": {
            "h": "Gravel, recycled asphalt or new asphalt?",
            "a": "Gravel and recycled asphalt cost the least per square foot, and new asphalt costs more.",
            "cols": ["Gravel", "Recycled asphalt", "New asphalt"],
            "rows": [
                ("Cost per square foot", ["Lowest, along with recycled asphalt", "Lowest, along with gravel", "Higher"]),
                ("Surface", ["Loose", "Packs firm", "Smooth"]),
                ("Dust", ["The most", "Less than gravel", "Very little"]),
                ("Upkeep", ["Regrading as it ruts", "Occasional grading", "Patch cracks and holes early"]),
                ("Good for", ["Long lanes, yards, or a base for later", "Drives, yards and ranch roads", "Home drives and business lots"]),
            ],
        },
    },
}

GENERAL_FAQS = [
    ("Are estimates free?",
     "Yes. Estimates and project planning are free. Call (307) 587-7283 or send the estimate form and we'll set up a time to look at the job."),
    ("Do you do residential and commercial work?",
     "Yes. We pave driveways and private roads for homes and ranches, and parking lots and yards for businesses."),
    ("How long have you been in business?",
     "Quality Asphalt Paving is family owned and has been paving since 1997."),
    ("Are you licensed and insured?",
     "Yes. Quality Asphalt Paving is licensed and insured."),
    ("Do you offer a warranty?",
     "Yes. We offer a 1 year warranty on our work."),
    ("When do you pave, and how far ahead should I book?",
     "Our paving season typically runs from April to November. Jobs are usually booked first come, first served, so how far ahead you need to call varies."),
    ("Which towns do you serve?",
     "Our shop is in Cody. We serve Cody and Powell in Park County; Lovell, Greybull and Basin in Big Horn County; Worland and Ten Sleep in Washakie County; Thermopolis in Hot Springs County; and Riverton and Lander in Fremont County. If your town isn't listed, call and ask."),
    ("What are your office hours?",
     "Monday to Friday, 7 am to 5 pm. Leave a message or send the form after hours and we'll get back to you."),
    ("Do you haul gravel and recycled asphalt?",
     "Yes. We haul and install gravel and recycled asphalt products, on their own or as the base for new paving."),
    ("What information helps with an estimate?",
     "Where the job is, what you want done, and a rough size if you know it. Length times width in feet gives the square footage. Photos help too."),
]

# Town pages: unique copy per town (keep shared 5-word phrases under 25%).
TOWN_COPY = {
    "cody": {
        "intro": [
            "Cody is home base for Quality Asphalt Paving, so jobs here are close to the shop. We pave driveways, private roads and business lots in town and out on the rural roads around it.",
            "From a short drive off a residential street to a long lane up to a house with a view, we plan each job around the ground it sits on.",
        ],
        "faqs": [
            ("Can I get a free paving estimate in Cody?",
             "Yes. Call (307) 587-7283 or use the form below, and we'll come look at the job and talk through it with you."),
            ("Do you pave long rural drives outside Cody?",
             "Yes. Long private drives and lanes are a regular part of our work, including gravel drives turned into asphalt."),
            ("How early should I get on the schedule?",
             "The paving season fills up, so calling in late winter or early spring gives you the best chance at the dates you want."),  # TODO confirm
        ],
    },
    "powell": {
        "intro": [
            "Quality Asphalt Paving takes driveway, parking lot and repair work in Powell, from farm lanes and acreage drives to business lots near downtown.",
            "Flat ground still needs a plan for water, so we set the grade before any asphalt goes down.",
        ],
        "faqs": [
            ("Do you work on farm and acreage driveways around Powell?",
             "Yes. We pave and repair long driveways and lanes on farm and acreage property, and we can lay recycled asphalt where full paving isn't needed yet."),
            ("Can you put a new surface on a worn lot in Powell?",
             "If the base under the lot is still solid, an overlay is often the right fix. We check the lot first and tell you what it needs."),
            ("Who should I call to set up a Powell estimate?",
             "Call our office at (307) 587-7283 or send the estimate form on this page."),
        ],
    },
    "lovell": {
        "intro": [
            "We take paving and asphalt repair jobs in Lovell for homes, businesses and shop yards, along with hauling gravel and recycled asphalt.",
            "Smaller towns have plenty of older asphalt that only needs patching, so we'll tell you plainly whether a repair or new paving makes more sense.",
        ],
        "faqs": [
            ("Is Lovell too far for a small job?",
             "Call and tell us about it. Small patch jobs can often be scheduled alongside other work in the area."),  # TODO confirm
            ("Can you lay recycled asphalt on a shop yard in Lovell?",
             "Yes. Recycled asphalt makes a firm, low-dust yard for trucks and equipment and can be paved over later."),
            ("Do you patch potholes in parking lots?",
             "Yes. We cut out the failed area, fix the base and patch it so it holds up."),
        ],
    },
    "greybull-basin": {
        "intro": [
            "Greybull and Basin are neighbors on US 16/20, and we serve both. We pave driveways, shop yards, parking lots and private roads in either town and on the farms between them.",
            "Bentonite haulers, farm trucks and stock trailers put real weight on a yard or approach, so we plan the base around that traffic first.",
        ],
        "faqs": [
            ("Do you cover both Greybull and Basin?",
             "Yes, along with the rural property around them in Big Horn County. Send the address with your estimate request and we'll set up a visit."),
            ("What's a good surface for an equipment yard?",
             "It depends on the load and the budget. Gravel and recycled asphalt cost the least per square foot, recycled asphalt is firmer with less dust, and new asphalt is the smoothest and the easiest to plow."),
            ("Our approach is breaking up where trucks turn in. Can you repair it?",
             "Yes. Turning wheels are hard on edges, so we cut back to solid asphalt, rebuild the base in that spot and repave it."),
        ],
    },
    "worland": {
        "intro": [
            "We work in Worland and across Washakie County, paving home driveways, business lots, shop yards and farm lanes.",
            "This is farm country, and loaded beet trucks and tractors are hard on a thin surface. Tell us what will drive on it and we'll plan the base and the asphalt to match.",
        ],
        "extra": {
            "id": "ten-sleep",
            "h2": "Paving in Ten Sleep",
            "text": [
                "Ten Sleep is about 26 miles east of Worland on US 16, and we take jobs there too: driveways, ranch lanes and small business lots.",
                "For a long ranch lane, recycled asphalt is often a practical first step. It packs firm, keeps the dust down and can be paved over later. Call (307) 587-7283 with the location and a rough length to set up a free estimate.",
            ],
        },
        "faqs": [
            ("Can asphalt hold up to farm trucks and equipment?",
             "Yes, when it's built for them. Heavy loads need a deeper base and thicker asphalt than a car driveway, so tell us the heaviest thing that will use it."),
            ("Do you pave in Ten Sleep too?",
             "Yes. We take driveways, ranch lanes and business lots in Ten Sleep and along US 16 between there and Worland."),
            ("Our Worland lot holds water after a storm. Can that be fixed?",
             "Usually. Standing water means the grade is off or a spot has settled. We find the low area, correct it and repave so the water runs off."),
        ],
    },
    "thermopolis": {
        "intro": [
            "We pave and repair asphalt in Thermopolis and around Hot Springs County, from motel and shop parking lots to hillside driveways.",
            "Visitors come to the hot springs year round, so a business lot here rarely gets a quiet week. We can plan the work in sections and keep part of it open.",
        ],
        "faqs": [
            ("Can our motel or shop stay open while you pave?",
             "In most cases. We divide the lot so guests and customers still have parking, and we agree on the order with you ahead of time."),
            ("Will asphalt work on a sloped driveway in Thermopolis?",
             "Often. The slope, the drainage and the turn at the road all matter, so we look at the site in person before we give you a price."),
            ("Do you bring your own equipment to Thermopolis?",
             "Yes. Our shop is in Cody, WY 120 connects the two towns, and we haul our own trucks and paving equipment to the job."),
        ],
    },
    "riverton": {
        "intro": [
            "Quality Asphalt Paving takes asphalt work in Riverton for homeowners and businesses: new driveways, parking lots, overlays and repairs.",
            "Bigger commercial jobs and long rural drives are where a careful base and good drainage matter most, and that is where we start.",
        ],
        "faqs": [
            ("Do you take commercial paving jobs in Riverton?",
             "Yes. Call (307) 587-7283 to talk about your lot and set up a free estimate."),
            ("Can you turn my gravel driveway into asphalt?",
             "Usually. If the gravel is packed and drains well, it can serve as the base. We check it during the estimate."),
            ("What should I have ready before the estimate?",
             "The job location, what you'd like done and a rough size. Length times width in feet is plenty to start."),
        ],
    },
    "lander": {
        "intro": [
            "We pave and repair asphalt in Lander: home driveways, private roads into wooded and foothill lots, and business parking areas.",
            "Hillside drives need the grade and drainage set right before paving, so water runs off instead of cutting under the edges.",
        ],
        "faqs": [
            ("Can you pave a steep or winding driveway near Lander?",
             "Often, yes. Grade and drainage are the key on a slope, and we'll look at both during the free estimate."),
            ("Do you fix potholes and broken edges on private roads?",
             "Yes. We patch failed spots and rebuild crumbling edges on private and shared roads."),
            ("How do I get a quote for a job in Lander?",
             "Call (307) 587-7283 or fill out the estimate form below with the location and what you need."),
        ],
    },
}

# What each photo shows, for screen readers and image search. Only what is visible in the photo.
PHOTO_ALT = {
    "clinic-lot-roller": "Roller compacting a new asphalt parking lot in front of a two-story building",
    "commercial-lot-rolling": "Roller and crew member finishing new asphalt beside a tan shop building",
    "crew-convoy-canyon": "Dump truck and lowboy trailer hauling paving equipment through a canyon",
    "dealer-lot-trucks": "Wide lot of new asphalt with two dump trucks at the far side",
    "downtown-lot-overlay": "New asphalt overlay on a commercial lot, blocked off with traffic cones",
    "forest-drive": "Narrow asphalt driveway curving past tall pines on a wooded property",
    "gate-drive-wide": "New asphalt driveway through a log gate, curving up to a home and garage",
    "gate-driveway": "New asphalt driveway through a log gate, with traffic cones where it meets the road",
    "gated-yard-road": "New asphalt road through a chain-link gate into a yard with metal buildings",
    "log-home-drive": "Straight new asphalt driveway running up to a log home below a wooded hill",
    "medical-campus-lot": "New asphalt parking lot with curbed islands at a hospital",
    "mountain-home-drive": "Long asphalt driveway winding up a hillside to a log home, with mountains behind",
    "paver-crew-drive": "Two crew members beside a paver laying new asphalt on a tree-lined private road",
    "restaurant-lot-new": "New asphalt parking lot in front of a wood-sided restaurant",
    "roller-mountain-road": "Roller compacting new asphalt on a hillside road above a wide valley",
    "shop-lot-new": "New asphalt lot at a dark metal shop building, with a roller on the edge",
    "strip-mall-lot": "Finished asphalt parking lot at a row of storefronts below a rocky bluff",
}

# Real jobs, from Landon's email of Dec 28 2026. Sizes and tons are his rough figures. Town names are allowed here only.
JOBS = {
    # photo: (page, town, year or None, what it is, details)
    "mountain-home-drive": ("asphalt-driveways", "Wapiti", 2015, "Driveway in Wapiti, 2015", "About 14,000 sq ft, 3 inches of asphalt, roughly 250 tons."),
    "medical-campus-lot": ("parking-lot-paving", "Riverton", 2026, "Hospital parking lot in Riverton, 2026", "About 56,000 sq ft, 3 inches of asphalt, roughly 1,000 tons."),
    "downtown-lot-overlay": ("asphalt-repair", "Powell", None, "Parking lot overlay in Powell", "About 8,500 sq ft, 1.5 inches of new asphalt, roughly 90 tons."),
}
# Landon called this one "Driveway photo", which could be the log gate photo or the one it replaced. No photo tied to it until he says.
JOBS_NO_PHOTO = [
    ("asphalt-driveways", "Cody", 2023, "Driveway in Cody, 2023", "About 8,400 sq ft, 3 inches of asphalt, roughly 150 tons."),
]

WORK_REEL = [
    ("paver-crew-drive", "Crew paving a long tree-lined drive"),
    ("medical-campus-lot", "Hospital parking lot in Riverton, 2026: about 56,000 sq ft"),
    ("restaurant-lot-new", "Restaurant lot, freshly paved"),
    ("gated-yard-road", "New paving through a gated shop yard"),
    ("strip-mall-lot", "Commercial lot, freshly paved"),
    ("clinic-lot-roller", "Rolling a new lot at a new building"),
    ("gate-driveway", "Fresh driveway through the front gate"),
    ("shop-lot-new", "New paving at a metal shop building"),
    ("roller-mountain-road", "Private road through the valley"),
    ("dealer-lot-trucks", "Large overlay on a business lot"),
    ("forest-drive", "Paved drive through the pines"),
    ("commercial-lot-rolling", "Crew paving a shop lot"),
]

PROJECT_TYPES = [
    ("driveway", "New driveway or private road"),
    ("parking", "Parking lot or commercial"),
    ("repair", "Repair, patching or overlay"),
    ("gravel", "Gravel or recycled asphalt"),
    ("other", "Something else"),
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
E = html.escape
YEAR = date.today().year


# ---------------------------------------------------------------------------
# Always load the newest version: every style, script, picture and icon address
# carries ?v=<fingerprint of the file>, so a changed file gets a new address.
# Browsers may then keep those files for 30 days, while pages themselves are
# rechecked on every visit (see the Cache-Control rules in .htaccess below).
# ---------------------------------------------------------------------------
ASSET_REF = re.compile(
    r'(?<![\w.-])(/assets/[\w/.-]+\.(?:css|js|webp|jpg|png|svg|woff2)|/(?:favicon[\w-]*|apple-touch-icon)\.(?:svg|png))(?![\w?.])')
_FINGERPRINTS = {}


def fingerprint(ref):
    """Hash the hand-made source, not the re-encoded picture, so rebuilds on another machine keep the same address."""
    if ref not in _FINGERPRINTS:
        img = re.fullmatch(r"/assets/img/(.+)-\d+\.(?:webp|jpg)", ref)
        if img:
            src = os.path.join(HERE, "images", img.group(1) + ".jpg")
        elif re.match(r"/(favicon|apple-touch-icon)", ref):
            src = os.path.join(HERE, "logo", "qap-icon.svg")
        else:
            src = ROOT + ref
        with open(src, "rb") as f:
            _FINGERPRINTS[ref] = hashlib.sha256(f.read()).hexdigest()[:10]
    return _FINGERPRINTS[ref]


def versioned(text):
    return ASSET_REF.sub(lambda m: f"{m.group(1)}?v={fingerprint(m.group(1))}", text)


def url(path):
    return BASE_URL.rstrip("/") + path


def tel_link(cls="", label=None):
    return f'<a class="{cls}" href="tel:{SITE["tel"]}">{E(label or SITE["phone"])}</a>'


IMG_INFO = {}
HERO_PHOTO = "mountain-home-drive-hero"
OG_IMAGE = "/assets/og-image-roller.jpg"  # link preview picture (Talon's pick, Dec 28)


MANIFEST = os.path.join(HERE, "built-files.json")  # source fingerprint of every encoded picture and icon


def load_json(path):
    return json.load(open(path)) if os.path.exists(path) else {}


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


OG_ALT = "Quality Asphalt Paving logo beside a roller compacting new asphalt on a hillside road"


def build_images():
    """Encode only pictures whose source changed or whose file is missing, so a rebuild leaves the rest untouched."""
    src = os.path.join(HERE, "images")
    out = os.path.join(ROOT, "assets", "img")
    os.makedirs(out, exist_ok=True)
    old, new, keep = load_json(MANIFEST).get("img", {}), {}, set()
    for fn in sorted(os.listdir(src)):
        if not fn.endswith(".jpg"):
            continue
        name = fn[:-4]
        new[name] = sha(os.path.join(src, fn))
        fresh = old.get(name) == new[name]
        im = Image.open(os.path.join(src, fn)).convert("RGB")
        w, h = im.size
        hero = name == HERO_PHOTO  # the big photo: a 2400 wide copy too (once the file is that big), and lighter compression
        # 480 and 750 are for small spots and phones; bigger screens still pick the bigger files
        widths = sorted({min(w, 900), min(w, 1600)} | ({min(w, 2400)} if hero else {480}) | ({750} if w >= 900 else set()))
        made = []
        for tw in widths:
            th = round(h * tw / w)
            files = [os.path.join(out, f"{name}-{tw}.{x}") for x in ("webp", "jpg")]
            keep.update(files)
            made.append((tw, th))
            if fresh and all(os.path.exists(f) for f in files):
                continue
            r = im.resize((tw, th), Image.LANCZOS) if tw != w else im
            r.save(files[0], "WEBP", quality=(80 if tw > 1600 else 85) if hero else 80, method=6)
            r.save(files[1], "JPEG", quality=(82 if tw > 1600 else 86) if hero else 82, optimize=True, progressive=True)
        IMG_INFO[name] = made
    for fn in os.listdir(out):
        if os.path.join(out, fn) not in keep:
            os.remove(os.path.join(out, fn))
    return new


def pic(name, alt, cls="", sizes="100vw", eager=False):
    made = IMG_INFO[name]
    big_w, big_h = made[-1]
    base_w = next((w for w, _ in made if w >= 900), made[-1][0])  # plain address, also the one image search reads
    webp = ", ".join(f"/assets/img/{name}-{w}.webp {w}w" for w, _ in made)
    jpg = ", ".join(f"/assets/img/{name}-{w}.jpg {w}w" for w, _ in made)
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (f'<picture class="{cls}"><source type="image/webp" srcset="{webp}" sizes="{sizes}">'
            f'<img src="/assets/img/{name}-{base_w}.jpg" srcset="{jpg}" sizes="{sizes}" '
            f'width="{big_w}" height="{big_h}" alt="{E(alt)}" {load}></picture>')


def build_brand_assets():
    """Logos, icons and the link preview picture. Redrawn only when a logo or the preview photo changed."""
    a = os.path.join(ROOT, "assets")
    sources = [os.path.join(HERE, "logo", f) for f in sorted(os.listdir(os.path.join(HERE, "logo")))]
    sources.append(os.path.join(HERE, "images", "roller-mountain-road.jpg"))
    made = [os.path.join(ROOT, f) for f in ("favicon.svg", "favicon-64.png", "apple-touch-icon.png", "assets/icon-512.png", OG_IMAGE.lstrip("/"))]
    now = "-".join(sha(f) for f in sources)
    if load_json(MANIFEST).get("brand") == now and all(os.path.exists(f) for f in made):
        return now
    import cairosvg
    os.makedirs(os.path.join(a, "logo"), exist_ok=True)
    for fn in os.listdir(os.path.join(HERE, "logo")):
        shutil.copy(os.path.join(HERE, "logo", fn), os.path.join(a, "logo", fn))
    icon = os.path.join(HERE, "logo", "qap-icon.svg")
    shutil.copy(icon, os.path.join(ROOT, "favicon.svg"))
    for size, name in ((180, "apple-touch-icon.png"), (64, "favicon-64.png"), (512, "icon-512.png")):
        tmp = os.path.join("/tmp", "qap-" + name)
        cairosvg.svg2png(url=icon, write_to=tmp, output_height=int(size * 0.82))
        im = Image.open(tmp).convert("RGBA")
        bg = Image.new("RGBA", (size, size), (255, 255, 255, 255) if size != 64 else (0, 0, 0, 0))
        bg.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
        bg.save(os.path.join(ROOT if name != "icon-512.png" else a, name))
    # Social share image: photo with the full logo on a light panel.
    tmp = "/tmp/qap-logo-og.png"
    cairosvg.svg2png(url=os.path.join(HERE, "logo", "qap-logo-tag.svg"), write_to=tmp, output_width=470)
    logo = Image.open(tmp).convert("RGBA")
    photo = Image.open(os.path.join(HERE, "images", "roller-mountain-road.jpg")).convert("RGB")
    pw, ph = photo.size
    tw, th = 660, 630  # the photo sits beside the panel, never under it
    ch = ph * 0.95  # 95% of its height, centered across, 60% of the spare height off the top
    cw = ch * tw / th
    left, top = (pw - cw) / 2, (ph - ch) * 0.6
    photo = photo.resize((tw, th), Image.LANCZOS, box=(left, top, left + cw, top + ch))
    og = Image.new("RGBA", (1200, 630), (243, 242, 238, 255))
    og.paste(photo, (540, 0))
    og.paste(logo, (35, (630 - logo.height) // 2), logo)
    # Texting apps keep the old picture for an address they know, so a new picture needs a new file name.
    og.convert("RGB").save(os.path.join(ROOT, OG_IMAGE.lstrip("/")), quality=90, optimize=True)
    return now


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
BIZ_ID = url("/#business")


def town_ref(name, path, label=None):
    """A town as a link when the town pages are on, otherwise as plain text."""
    label = label or name
    return f'<a href="{path}">{label}</a>' if SHOW_TOWN_PAGES else label


SITE_ID = url("/#website")
WY = {"@type": "State", "name": "Wyoming"}


def cities(slug, name):
    return [{"@type": "City", "name": c, "containedInPlace": WY} for c in TOWN_CITIES.get(slug, [name])]


def all_cities():
    return [c for t, n, _ in TOWNS for c in cities(t, n)]


def county_area():
    return [{"@type": "AdministrativeArea", "name": f"{c}, Wyoming"} for c, _ in COUNTIES]


def service_area():
    return all_cities() + county_area()


def service_id(s):
    return url(f"/{s['slug']}/#service")


def business_schema():
    """The company, once per page under one @id, so every page and service points at the same business."""
    h, (lat, lng) = SITE["hours_schema"], SITE["geo"]
    s = {
        "@type": "GeneralContractor",
        "@id": BIZ_ID,
        "name": SITE["name"],
        "legalName": SITE["legal"],
        "slogan": SITE["tagline"],
        "url": url("/"),
        "logo": {"@type": "ImageObject", "@id": url("/#logo"), "url": url("/assets/icon-512.png"), "width": 512, "height": 512},
        "image": [url(OG_IMAGE), url(f"/assets/img/{HERO_PHOTO}-1600.jpg"), url("/assets/img/paver-crew-drive-1064.jpg")],
        "telephone": SITE["tel"],
        "foundingDate": str(SITE["since"]),
        "description": (f"Quality Asphalt Paving is a family-owned asphalt paving company based in {SITE['city']}, Wyoming, in business since {SITE['since']}. "
                        "It paves and repairs driveways, private roads and parking lots, and hauls and installs gravel and recycled asphalt. Licensed and insured, with free estimates."),
        "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": h["days"], "opens": h["opens"], "closes": h["closes"]}],
        "address": {"@type": "PostalAddress", "addressLocality": SITE["city"], "addressRegion": SITE["region"], "addressCountry": "US"},
        "areaServed": service_area(),
        "contactPoint": {"@type": "ContactPoint", "contactType": "Estimates", "telephone": SITE["tel"], "url": url("/#estimate"), "areaServed": "US-WY", "availableLanguage": "English"},
        "hasOfferCatalog": {"@type": "OfferCatalog", "name": "Asphalt paving services",
                            "itemListElement": [{"@type": "Offer", "itemOffered": {"@type": "Service", "@id": service_id(x), "name": x["short"], "url": url(f"/{x['slug']}/")}} for x in SERVICES]},
        "sameAs": SITE["same_as"],
        "knowsAbout": ["Asphalt paving", "Asphalt driveways", "Private road paving", "Parking lot paving", "Asphalt repair", "Pothole repair", "Asphalt overlays", "Recycled asphalt millings", "Gravel hauling"],
    }
    if SITE["show_address"]:
        s["address"].update({"streetAddress": SITE["street"], "postalCode": SITE["zip"]})
        s["geo"] = {"@type": "GeoCoordinates", "latitude": lat, "longitude": lng}
    return s


def website_schema():
    return {"@type": "WebSite", "@id": SITE_ID, "name": SITE["name"], "alternateName": ["QAP", SITE["legal"]],
            "url": url("/"), "inLanguage": "en-US", "publisher": {"@id": BIZ_ID}}


def page_schema(title, desc, path, image, about=None, crumb=True, kind="WebPage"):
    """dateModified is filled in by write(), from the day this page's words last changed."""
    s = {"@type": kind, "@id": url(path) + "#webpage", "url": url(path), "name": title, "description": desc,
         "isPartOf": {"@id": SITE_ID}, "about": {"@id": about or BIZ_ID}, "inLanguage": "en-US",
         "dateModified": "__MODIFIED__", "primaryImageOfPage": {"@type": "ImageObject", "url": url(image)}}
    if crumb:
        s["breadcrumb"] = {"@id": url(path) + "#breadcrumb"}
    return s


def breadcrumb_schema(trail):
    return {
        "@type": "BreadcrumbList",
        "@id": url(trail[-1][1]) + "#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": url(p)} for i, (n, p) in enumerate(trail)
        ],
    }


def questions(faqs):
    return [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a if t is None else (f"<p>{E(a)}</p>" if a else "") + plain_table(t)}}
            for q, a, t in ((*f, None)[:3] for f in faqs)]


def plain_table(t):
    """The comparison table without classes, for the hidden FAQ data. Same words, same order as on the page."""
    return ("<table><tr><th></th>" + "".join(f"<th>{E(c)}</th>" for c in t["cols"]) + "</tr>"
            + "".join(f"<tr><th>{E(n)}</th>" + "".join(f"<td>{E(v)}</td>" for v in vals) + "</tr>" for n, vals in t["rows"]) + "</table>")


def with_table(slug, faqs):
    """Talon, Dec 28: the comparison table is the answer to one closed question, last in that page's FAQ."""
    t = DETAILS[slug].get("table")
    if not t:
        return faqs
    q = t.get("joins", t["h"])
    answer = dict(faqs).get(q, t.get("a", ""))
    assert answer or "joins" not in t, f"{slug}: the question the table joins is gone"
    return [f for f in faqs if f[0] != q] + [(q, answer, t)]


def faq_schema(faqs, path):
    # Google stopped showing FAQ results in May 2026. Kept because it is still valid and other tools read it.
    return {"@type": "FAQPage", "@id": url(path) + "#faq", "isPartOf": {"@id": url(path) + "#webpage"}, "mainEntity": questions(faqs)}


def service_schema(name, desc, path, area=None, image=None, includes=None):
    s = {
        "@type": "Service",
        "@id": url(path) + "#service",
        "name": name,
        "serviceType": name,
        "description": desc,
        "url": url(path),
        "provider": {"@id": BIZ_ID},
        "areaServed": area or county_area(),  # the towns are listed on the business itself
    }
    if image:
        s["image"] = url(image)
    if includes:
        s["hasOfferCatalog"] = {"@type": "OfferCatalog", "name": name, "itemListElement": [
            {"@type": "Offer", "itemOffered": {"@type": "Service", "name": a, "description": b}} for a, b in includes]}
    return s


def big_photo(name):
    """Address of a photo's largest copy up to 1600 wide, for hidden data."""
    return f"/assets/img/{name}-{max(w for w, _ in IMG_INFO[name] if w <= 1600)}.jpg"


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"


# ---------------------------------------------------------------------------
# Page shell
# ---------------------------------------------------------------------------
def head(title, desc, path, schemas, og_image=OG_IMAGE, slab=False):
    # fonts are on our own server (no waiting on Google's); the ones seen first load first
    fonts = ["public-sans", "archivo"] + (["roboto-slab"] if slab else [])
    preload = "".join(f'<link rel="preload" href="/assets/fonts/{f}.woff2" as="font" type="font/woff2" crossorigin>\n' for f in fonts)
    robots = "noindex, nofollow" if PREVIEW else "index, follow, max-image-preview:large"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url(path)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{E(SITE['name'])}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url(path)}">
<meta property="og:image" content="{url(og_image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:alt" content="{E(OG_ALT)}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image:alt" content="{E(OG_ALT)}">
<meta name="format-detection" content="telephone=no">
<meta name="theme-color" content="#F3F2EE">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-64.png" type="image/png" sizes="64x64">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
{preload}<link rel="stylesheet" href="/assets/site.css">
{ld({"@context": "https://schema.org", "@graph": schemas}) if schemas else ""}
</head>
"""


def nav_html(current):
    items = "".join(
        f'<li><a href="/{s["slug"]}/"{" aria-current=\"page\"" if current == s["slug"] else ""}>{E(s.get("tab", s["nav"]))}</a></li>'
        for s in SERVICES
    )
    items += f'<li><a href="/faq/"{" aria-current=\"page\"" if current == "faq" else ""}>FAQ</a></li>'
    banner = ('<div class="preview-bar">Preview site for Quality Asphalt Paving. Not live yet.</div>' if PREVIEW else "")
    return f"""<body>
<a class="skip" href="#main">Skip to content</a>
<div class="pave-rail" aria-hidden="true">
  <div class="pr-layer pr-mat"></div>
  <div class="pr-layer pr-done"></div>
  <div class="pr-crew">
    <!-- realistic overhead crew (roller, paver, dump truck), made with Higgsfield Dec 16 -->
    <picture><source type="image/webp" srcset="/assets/rail/paving-crew.webp"><img class="pr-img" src="/assets/rail/paving-crew.png" width="128" height="594" alt="" decoding="async"></picture>
  </div>
</div>
{banner}
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="/" aria-label="Quality Asphalt Paving home"><img src="/assets/logo/qap-logo.svg" alt="Quality Asphalt Paving" width="1104" height="427"></a>
    <nav class="main-nav" id="main-nav" aria-label="Main">
      <ul>{items}</ul>
    </nav>
    <div class="header-cta">
      <a class="header-phone" href="tel:{SITE['tel']}"><span class="sr-only">Call </span>{SITE['phone_vanity']}</a>
      <a class="btn btn-teal btn-sm" href="#estimate">Free estimate</a>
    </div>
    <button class="nav-toggle" aria-expanded="false" aria-controls="main-nav"><span></span><span></span><span></span><span class="sr-only">Menu</span></button>
  </div>
</header>
<main id="main">
"""


def estimate_section(preset=""):
    opts = "".join(
        f'<option value="{v}"{" selected" if v == preset else ""}>{E(l)}</option>' for v, l in PROJECT_TYPES
    )
    note = ('<p class="form-note" data-preview>This is a preview, so the form isn\'t connected yet. '
            f'Until launch, call <a href="tel:{SITE["tel"]}">{SITE["phone"]}</a>.</p>') if PREVIEW else ""
    hidden = "" if PREVIEW else (
        '<input type="hidden" name="_subject" value="Estimate request from the website">'
        '<input type="hidden" name="_template" value="table">'
        f'<input type="hidden" name="_next" value="{BASE_URL}/?sent=1#estimate">')
    return f"""
<section class="estimate" id="estimate" aria-labelledby="estimate-h">
  <div class="wrap estimate-grid">
    <div class="estimate-copy">
      <p class="kicker">Free estimates</p>
      <h2 id="estimate-h">Tell us about your project</h2>
      <p>Send a few details and we'll set up a time to look at the job. Estimates and project planning are free, and we offer a 1 year warranty on our work.</p>
      <div class="call-card">
        <span>Rather talk it through?</span>
        <a class="big-phone" href="tel:{SITE['tel']}">{SITE['phone_vanity']}</a>
        <span class="muted">{SITE['phone']} · {SITE['hours_text']}</span>
      </div>
    </div>
    <form class="estimate-form" action="{FORM_ACTION}" method="post" data-preview="{str(PREVIEW).lower()}">{hidden}
      <div class="field full">
        <label for="f-type">What kind of project?</label>
        <select id="f-type" name="project_type" required>{opts}</select>
      </div>
      <div class="field"><label for="f-name">Name</label><input id="f-name" name="name" autocomplete="name" required></div>
      <div class="field"><label for="f-phone">Phone</label><input id="f-phone" name="phone" type="tel" autocomplete="tel" required></div>
      <div class="field"><label for="f-email">Email <span class="opt">(optional)</span></label><input id="f-email" name="email" type="email" autocomplete="email"></div>
      <div class="field"><label for="f-loc">Job location</label><input id="f-loc" name="location" placeholder="Street address or nearest town" required></div>
      <fieldset class="field full sqft">
        <legend>Rough size <span class="opt">(optional)</span></legend>
        <div class="sqft-row">
          <label><span class="sr-only">Length in feet</span><input inputmode="numeric" name="length_ft" placeholder="Length" data-sq="l"></label>
          <span aria-hidden="true">×</span>
          <label><span class="sr-only">Width in feet</span><input inputmode="numeric" name="width_ft" placeholder="Width" data-sq="w"></label>
          <span class="sqft-out" aria-live="polite" data-sq-out>feet</span>
        </div>
      </fieldset>
      <div class="field full"><label for="f-msg">Anything else we should know?</label><textarea id="f-msg" name="message" rows="4" placeholder="Timeline, access, what's there now"></textarea></div>
      <div class="hp" aria-hidden="true"><label>Leave this empty<input name="_honey" tabindex="-1" autocomplete="off"></label></div>
      <div class="full form-foot">
        <button class="btn btn-teal" type="submit">Send my estimate request</button>
        <p class="form-note">We only use your details to answer your request.</p>
        {note}
        <p class="form-status" role="status" aria-live="polite"></p>
      </div>
    </form>
  </div>
</section>
"""


SOCIAL = [
    ("Google", "https://share.google/ezcEVABEkiIx5KYkc",
     '<path d="M21.6 12.23c0-.7-.06-1.37-.18-2.02H12v3.82h5.4a4.62 4.62 0 0 1-2 3.03v2.52h3.24c1.9-1.75 2.96-4.32 2.96-7.35z"/><path d="M12 22c2.7 0 4.97-.9 6.63-2.42l-3.24-2.52c-.9.6-2.04.96-3.39.96-2.6 0-4.81-1.76-5.6-4.12H3.06v2.6A10 10 0 0 0 12 22z"/><path d="M6.4 13.9a6 6 0 0 1 0-3.8V7.5H3.06a10 10 0 0 0 0 9z"/><path d="M12 5.98c1.47 0 2.79.5 3.83 1.5l2.87-2.87A9.6 9.6 0 0 0 12 2 10 10 0 0 0 3.06 7.5L6.4 10.1C7.19 7.74 9.4 5.98 12 5.98z"/>'),
    ("Facebook", "https://www.facebook.com/167919516592416",
     '<path d="M24 12.07C24 5.4 18.63 0 12 0S0 5.4 0 12.07C0 18.1 4.39 23.1 10.13 24v-8.44H7.08v-3.49h3.05V9.41c0-3.02 1.79-4.69 4.53-4.69 1.31 0 2.68.24 2.68.24v2.97h-1.51c-1.49 0-1.96.93-1.96 1.89v2.26h3.33l-.53 3.49h-2.8V24C19.61 23.1 24 18.1 24 12.07z"/>'),
    ("Instagram", "https://www.instagram.com/qualityasphaltpaving/",
     '<path d="M12 2.2c3.2 0 3.58 0 4.85.07 3.25.15 4.77 1.69 4.92 4.92.06 1.27.07 1.65.07 4.85s0 3.58-.07 4.85c-.15 3.23-1.66 4.77-4.92 4.92-1.27.06-1.65.07-4.85.07s-3.58 0-4.85-.07c-3.26-.15-4.77-1.7-4.92-4.92C2.17 15.58 2.16 15.2 2.16 12s0-3.58.07-4.85C2.38 3.92 3.9 2.38 7.15 2.23 8.42 2.17 8.8 2.16 12 2.16zM12 0C8.74 0 8.33 0 7.05.07 2.7.27.27 2.7.07 7.05 0 8.33 0 8.74 0 12s0 3.67.07 4.95c.2 4.36 2.62 6.78 6.98 6.98C8.33 24 8.74 24 12 24s3.67 0 4.95-.07c4.35-.2 6.78-2.62 6.98-6.98.06-1.28.07-1.69.07-4.95s0-3.67-.07-4.95C23.73 2.7 21.3.27 16.95.07 15.67 0 15.26 0 12 0zm0 5.84a6.16 6.16 0 1 0 0 12.32 6.16 6.16 0 0 0 0-12.32zM12 16a4 4 0 1 1 0-8 4 4 0 0 1 0 8zm6.4-11.85a1.44 1.44 0 1 0 0 2.88 1.44 1.44 0 0 0 0-2.88z"/>'),
    ("LinkedIn", "https://www.linkedin.com/company/quality-asphalt-paving-inc./home/",
     '<path d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/>'),
]


def footer_html():
    svc = "".join(f'<li><a href="/{s["slug"]}/">{E(s["short"])}</a></li>' for s in SERVICES)
    areas = "".join(
        f'<li><span>{c}</span><span>' + ", ".join(town_ref(n, p) for n, p in ts) + "</span></li>" for c, ts in COUNTIES)
    social = '<div class="footer-social">' + "".join(
        f'<a href="{u}" rel="noopener" target="_blank" aria-label="Quality Asphalt Paving on {n}"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">{d}</svg></a>'
        for n, u, d in SOCIAL) + '</div>'
    addr = (f'<p>{E(SITE["street"])}<br>{SITE["city"]}, {SITE["region"]} {SITE["zip"]}</p>' if SITE["show_address"] else "")
    return f"""
</main>
<footer class="site-footer">
  <div class="footer-top">
    <div class="wrap footer-top-inner">
      <a href="/" class="footer-logo"><img src="/assets/logo/qap-logo-tag.svg" alt="Quality Asphalt Paving, For the road ahead." width="1125" height="486" loading="lazy"></a>
      <div class="footer-call">
        <p class="slab">Free estimates and project planning.</p>
        <a class="btn btn-dark" href="tel:{SITE['tel']}">Call {SITE['phone_vanity']}</a>
      </div>
    </div>
  </div>
  <div class="wrap footer-cols">
    <div><h2>Services</h2><ul>{svc}</ul></div>
    <div><h2>Areas we serve</h2><ul class="footer-areas">{areas}</ul></div>
    <div><h2>Company</h2><ul><li><a href="/faq/">FAQ</a></li><li><a href="/#estimate">Free estimate</a></li><li><a href="{SITE['google_reviews']}" rel="noopener" target="_blank">Google reviews</a></li></ul>{social}</div>
    <div><h2>Office hours</h2><p>{SITE['hours_text']}</p>{addr}</div>
  </div>
  <div class="wrap footer-trust">
    <p>{E(SITE['legal'])} · <a href="tel:{SITE['tel']}">{SITE['phone']}</a> · Family owned since {SITE['since']} · Licensed and insured</p>
    <p>© {YEAR} {E(SITE['legal'])} · <a href="https://eaglewebcreation.com" rel="noopener" target="_blank">Website by Eagle Web Creation</a></p>
  </div>
</footer>
<div class="mobile-bar">
  <a href="tel:{SITE['tel']}">Call</a>
  <a href="#estimate" class="mb-teal">Free estimate</a>
</div>
<script src="/assets/site.js" defer></script>
</body>
</html>
"""


LASTMOD_FILE = os.path.join(HERE, "lastmod.json")  # per page: fingerprint of its words, and the day they last changed
LASTMOD = load_json(LASTMOD_FILE)


def last_changed(path, content):
    """The day this page's title, description or main content last changed. Commit lastmod.json with the build."""
    words = "".join(re.findall(r"<title>.*?</title>|<meta name=\"description\"[^>]*>|<main.*?</main>", content, re.S))
    words = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(svg|script).*?</\1>", "", words, flags=re.S)))
    mark = hashlib.sha256(words.encode()).hexdigest()[:16]
    if LASTMOD.get(path, {}).get("mark") != mark:
        LASTMOD[path] = {"mark": mark, "date": date.today().isoformat()}
    return LASTMOD[path]["date"]


def write(path, content):
    if path != "/404.html":
        day = last_changed(path, content)
        content = content.replace("__MODIFIED__", day).replace("__UPDATED__", date.fromisoformat(day).strftime("%B %Y"))
    out = os.path.join(ROOT, path.strip("/"), "index.html") if path != "/404.html" else os.path.join(ROOT, "404.html")
    if path == "/":
        out = os.path.join(ROOT, "index.html")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write(versioned(content))


def faq_list(faqs, cls="faq-list"):
    items = "".join(
        f'<details class="faq-item"><summary><span>{E(q)}</span><i aria-hidden="true"></i></summary>{f"<p>{E(a)}</p>" if a else ""}{compare_table(t) if t else ""}</details>'
        for q, a, t in ((*f, None)[:3] for f in faqs)
    )
    return f'<div class="{cls}">{items}</div>'


def crumbs(trail):
    parts = []
    for i, (n, p) in enumerate(trail):
        if i == len(trail) - 1:
            parts.append(f'<span aria-current="page">{E(n)}</span>')
        else:
            parts.append(f'<a href="{p}">{E(n)}</a>')
    return '<nav class="crumbs" aria-label="Breadcrumb">' + '<span class="sep">/</span>'.join(parts) + "</nav>"


def reviews_block():
    slides = "".join(
        f"""<figure class="review-slide"><div class="stars" aria-label="{r['stars']} out of 5 stars">{'★' * r['stars']}</div>
<blockquote><p>{E(r['text'])}</p></blockquote><figcaption><strong>{E(r['who'])}</strong><span>{E(r['where'])}</span></figcaption></figure>"""
        for r in REVIEWS
    )
    multi = " is-multi" if len(REVIEWS) > 1 else ""
    return f"""
<section class="reviews" aria-labelledby="reviews-h">
  <div class="wrap reviews-inner">
    <div class="reviews-head">
      <p class="kicker">Reviews</p>
      <h2 id="reviews-h">What customers say</h2>
      <a class="text-link" href="{SITE['google_reviews']}" target="_blank" rel="noopener">Read our Google reviews</a>
    </div>
    <div class="review-carousel{multi}" data-carousel>
      <div class="review-track" data-track>{slides}</div>
      <div class="carousel-ctrl"><button type="button" data-prev aria-label="Previous review">←</button><button type="button" data-next aria-label="Next review">→</button></div>
    </div>
  </div>
</section>"""


def hero_road(name):
    """Winding road along the home hero photo. Drawn by _build/hero/make_road.py."""
    with open(os.path.join(HERE, "hero", f"road-{name}.svg")) as f:
        return f.read().strip()


def centerline():
    return '<div class="centerline" aria-hidden="true"></div>'


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def page_home():
    title = "Asphalt Paving in Cody, WY | Quality Asphalt Paving"
    desc = "Family-owned asphalt paving since 1997: driveways, private roads, parking lots, repairs, gravel and recycled asphalt. Licensed and insured. Free estimates."
    years = YEAR - SITE["since"]

    road_rows = ""
    for i, s in enumerate(SERVICES):
        side = "left" if i % 2 == 0 else "right"
        road_rows += f"""
      <article class="road-stop road-{side}">
        <a class="stop-photo" href="/{s['slug']}/" tabindex="-1" aria-hidden="true">{pic(s['photo'], PHOTO_ALT[s['photo']], sizes='(min-width: 900px) 40vw, 90vw')}</a>
        <div class="stop-text">
          <p class="stop-num">0{i + 1}</p>
          <h3><a href="/{s['slug']}/">{E(s['short'])}</a></h3>
          <p>{E(s['intro'][0])}</p>
          <a class="text-link" href="/{s['slug']}/">More about {E(s['nav'].lower())}</a>
        </div>
      </article>"""

    tiles = "".join(
        f'<button type="button" class="pick" data-pick="{v}"><span class="pick-num">0{i + 1}</span><span>{E(l)}</span></button>'
        for i, (v, l) in enumerate(PROJECT_TYPES)
    )
    reel = "".join(
        f'<figure class="reel-item">{pic(n, PHOTO_ALT[n], sizes="(min-width: 900px) 30vw, 80vw")}<figcaption{" data-job" if n in JOBS else ""}>{E(cap)}</figcaption></figure>'
        for n, cap in WORK_REEL
    )

    body = f"""
<section class="hero">
  <div class="hero-media">{pic(HERO_PHOTO, 'Long new asphalt driveway winding up to a log home with mountains behind it', sizes='(min-width: 901px) max(62vw, 930px), 100vw', eager=True)}{hero_road('desktop')}{hero_road('phone')}</div>
  <div class="wrap hero-inner">
    <div class="hero-copy">
      <h1><span class="hero-small">Asphalt paving and repair since {SITE['since']}</span> <span class="hero-big">For the <br>road ahead.</span></h1>
      <p class="hero-lead">Family-owned and operated, we pave and repair driveways, private roads and parking lots, and haul the gravel and recycled asphalt that form a strong foundation for lasting work.</p>
      <a class="hero-call" href="tel:{SITE['tel']}"><span class="hero-call-icon"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.6a1 1 0 0 1-.25 1z"/></svg></span><span class="hero-call-text"><small>Call for a free estimate</small> <strong>{SITE['phone_vanity']}</strong></span></a>
      <a class="hero-link" href="#estimate">Or request one online</a>
    </div>
  </div>
</section>
<div class="hero-line" aria-hidden="true"></div>

<section class="facts" aria-label="Quick facts">
  <div class="wrap facts-grid">
    <div class="fact"><strong><span class="fact-num" data-count="{years}">{years}</span> Years</strong><span>in business</span></div>
    <div class="fact"><strong>Free estimates</strong><span>and free project planning</span></div>
    <div class="fact"><strong>Homes &amp; businesses</strong><span>residential and commercial work</span></div>
  </div>
</section>

<section class="road-section" aria-labelledby="pave-h">
  <div class="wrap">
    <div class="section-head">
      <p class="kicker">What we do</p>
      <h2 id="pave-h">From the base up</h2>
      <p>Good asphalt starts with the ground under it. Whatever the job, we grade it, build the base and make sure water has somewhere to go before we pave.</p>
    </div>
    <div class="road-wrap" data-road>
      <svg class="road-svg" viewBox="0 0 100 1000" preserveAspectRatio="none" aria-hidden="true" focusable="false">
        <defs><mask id="road-mask" maskUnits="userSpaceOnUse" x="-50" y="-50" width="200" height="1100"><path class="road-draw-mask" pathLength="1" d="M50 0 C 95 120, 5 230, 50 340 S 95 560, 50 670 S 5 880, 50 1000"/></mask></defs>
        <path class="road-base" d="M50 0 C 95 120, 5 230, 50 340 S 95 560, 50 670 S 5 880, 50 1000"/>
        <g mask="url(#road-mask)">
          <path class="road-asphalt" d="M50 0 C 95 120, 5 230, 50 340 S 95 560, 50 670 S 5 880, 50 1000"/>
          <path class="road-stripe" d="M50 0 C 95 120, 5 230, 50 340 S 95 560, 50 670 S 5 880, 50 1000"/>
        </g>
      </svg>
      {road_rows}
    </div>
  </div>
</section>

<section class="picker" aria-labelledby="pick-h">
  <div class="wrap picker-inner">
    <div>
      <p class="kicker">Start here</p>
      <h2 id="pick-h">What are you planning?</h2>
      <p>Pick the closest match and we'll start your estimate request with it.</p>
    </div>
    <div class="pick-grid">{tiles}</div>
  </div>
</section>

<section class="work" aria-labelledby="work-h">
  <div class="wrap work-head">
    <div><p class="kicker">Recent work</p><h2 id="work-h">Jobs we've paved</h2></div>
    <div class="reel-ctrl"><button type="button" data-reel-prev aria-label="Scroll back">←</button><button type="button" data-reel-next aria-label="Scroll forward">→</button></div>
  </div>
  <div class="reel" data-reel tabindex="0" aria-label="Photos of recent paving jobs">{reel}</div>
</section>

<section class="steps-band" aria-labelledby="steps-h">
  <div class="wrap">
    <p class="kicker kicker-light">How a job goes</p>
    <h2 id="steps-h">Four steps, start to finish</h2>
    <ol class="steps">
      <li><span class="step-n">1</span><h3>Free estimate</h3><p>We look at the site, measure, and talk through what you want and what the ground needs.</p></li>
      <li><span class="step-n">2</span><h3>Grade and base</h3><p>We shape the grade for drainage and build a packed gravel base.</p></li>
      <li><span class="step-n">3</span><h3>Pave and roll</h3><p>Hot asphalt goes down and gets rolled tight, with clean edges and smooth joins.</p></li>
      <li><span class="step-n">4</span><h3>Walk-through</h3><p>We clean up, walk the finished job with you and go over when it's ready to use.</p></li>
    </ol>
  </div>
</section>

{reviews_block()}

<section class="about" aria-labelledby="about-h">
  <div class="wrap about-grid">
    <div class="about-photo">{pic('crew-convoy-canyon', 'Quality Asphalt Paving dump truck and equipment trailer on the highway', sizes='(min-width: 900px) 45vw, 100vw')}</div>
    <div>
      <p class="kicker">About us</p>
      <h2 id="about-h">Family owned since {SITE['since']}</h2>
      <p data-place>Quality Asphalt Paving is a family-owned company based in {SITE['city']}, Wyoming, paving for homeowners, ranches and businesses since {SITE['since']}. We take on small patch jobs and full parking lots, and we bring our own trucks and equipment to each one.</p>
      <p>When you call, we come look at the job, tell you plainly what the surface needs, and put together a plan and a free estimate.</p>
      <a class="text-link" href="/faq/">Common questions</a>
    </div>
  </div>
</section>

{centerline()}
{estimate_section()}
"""
    schemas = [business_schema(), website_schema(), page_schema(title, desc, "/", OG_IMAGE, crumb=False)]
    write("/", head(title, desc, "/", schemas, slab=True) + nav_html("home") + body + footer_html())


def linked(text, links, used):
    """Escape the text and turn the first match of each phrase into a link to that service page."""
    out = E(text)
    for phrase, slug in links:
        if phrase not in used and E(phrase) in out:
            out = out.replace(E(phrase), f'<a href="/{slug}/">{E(phrase)}</a>', 1)
            used.add(phrase)
    return out


def detail_panels(d):
    """Job steps and price factors: closed until clicked, but always in the page itself."""
    steps = "".join(f"<li><strong>{E(a)}</strong><span>{E(b)}</span></li>" for a, b in d["steps"])
    price = "".join(f"<li><strong>{E(a)}</strong><span>{E(b)}</span></li>" for a, b in d["price"])
    return (f'<div class="more-grid"><details class="faq-item more-item"><summary><h3>{E(d["steps_h"])}</h3><i aria-hidden="true"></i></summary><ol>{steps}</ol></details>'
            f'<details class="faq-item more-item"><summary><h3>What affects the price</h3><i aria-hidden="true"></i></summary><ul>{price}</ul></details></div>')


def compare_table(t):
    head_row = "".join(f'<th scope="col" role="columnheader">{E(c)}</th>' for c in t["cols"])
    rows = "".join(
        f'<tr role="row"><th scope="row" role="rowheader">{E(n)}</th>' + "".join(f'<td role="cell" data-label="{E(c)}">{E(v)}</td>' for c, v in zip(t["cols"], vals)) + "</tr>"
        for n, vals in t["rows"])
    return f'<table class="compare" role="table"><thead role="rowgroup"><tr role="row"><td role="cell"></td>{head_row}</tr></thead><tbody role="rowgroup">{rows}</tbody></table>'


def job_caption(photo):
    if photo not in JOBS:
        return ""
    _, _, _, what, details = JOBS[photo]
    return f'<figcaption class="job-note" data-job><strong>{E(what)}.</strong> {E(details)}</figcaption>'


def job_schema(photo):
    """A job photo with its caption and town, so the picture, the place and the company belong together."""
    _, town, _, what, details = JOBS[photo]
    return {"@type": "ImageObject", "@id": url(big_photo(photo)), "contentUrl": url(big_photo(photo)), "caption": f"{what}. {details}",
            "contentLocation": {"@type": "Place", "name": f"{town}, Wyoming"}, "creditText": SITE["name"], "creator": {"@id": BIZ_ID}}


def page_service(s):
    path = f"/{s['slug']}/"
    trail = [("Home", "/"), (s["short"], path)]
    d = DETAILS[s["slug"]]
    faqs = with_table(s["slug"], s["faqs"])
    used = set()
    intro = "".join(f'<p{" class=\"lead\"" if i == 0 else ""}>{linked(p, d["links"], used)}</p>' for i, p in enumerate(s["intro"]))
    inc = "".join(f'<li><strong>{linked(a, d["links"], used)}</strong><span>{linked(b, d["links"], used)}</span></li>' for a, b in s["includes"])
    assert len(used) == len(d["links"]), f"{path}: a link phrase isn't in the text"
    gal = "".join(f'<figure>{pic(n, PHOTO_ALT[n], sizes="(min-width: 900px) 30vw, 90vw")}{job_caption(n)}</figure>' for n in s["gallery"])
    more = "".join(f'<p class="job-note" data-job><strong>We also paved a {E(what[0].lower() + what[1:]).replace(', ', ' in ')}.</strong> {E(d)}</p>' for pg, _, _, what, d in JOBS_NO_PHOTO if pg == s["slug"])
    others = "".join(
        f'<a class="other-card" href="/{o["slug"]}/"><span>{E(o["short"])}</span><small>{E(o["card"])}</small></a>'
        for o in SERVICES if o is not s
    )
    preset = {"asphalt-driveways": "driveway", "parking-lot-paving": "parking", "asphalt-repair": "repair", "gravel-recycled-asphalt": "gravel"}[s["slug"]]
    body = f"""
<section class="page-head">
  <div class="wrap page-head-grid">
    <div class="page-head-copy">
      {crumbs(trail)}
      <p class="kicker">{E(s['kicker'])}</p>
      <h1>{E(s['h1'])}</h1>
      {intro}
      <div class="btn-row"><a class="btn btn-teal" href="#estimate">Get a free estimate</a><a class="btn btn-ghost" href="tel:{SITE['tel']}">Call {SITE['phone_vanity']}</a></div>
    </div>
    <figure class="page-head-media"><div class="page-head-photo">{pic(s['photo'], PHOTO_ALT[s['photo']], sizes='(min-width: 900px) 45vw, 100vw', eager=True)}</div>{job_caption(s['photo'])}</figure>
  </div>
</section>
{centerline()}
<section class="includes" aria-labelledby="inc-h">
  <div class="wrap">
    <h2 id="inc-h">{E(d["covers"])}</h2>
    <ul class="inc-grid">{inc}</ul>
    {detail_panels(d)}
  </div>
</section>
<section class="gallery" aria-label="Job photos"><div class="wrap gallery-grid">{gal}</div>{f'<div class="wrap">{more}</div>' if more else ''}</section>
<section class="svc-faq" aria-labelledby="sfaq-h">
  <div class="wrap faq-wrap">
    <div><p class="kicker">Questions</p><h2 id="sfaq-h">{E(s['short'])} FAQ</h2><a class="text-link" href="/faq/">All questions</a></div>
    {faq_list(faqs)}
  </div>
</section>
<section class="others" aria-labelledby="oth-h"><div class="wrap"><h2 id="oth-h">Other services</h2><div class="other-grid">{others}</div></div></section>
{estimate_section(preset)}
"""
    photo = big_photo(s["photo"])
    schemas = [business_schema(), website_schema(), page_schema(s["title"], s["desc"], path, photo, about=service_id(s)),
               service_schema(s["short"], s["desc"], path, image=photo, includes=s["includes"]), breadcrumb_schema(trail), faq_schema(faqs, path)]
    schemas += [job_schema(n) for n in [s["photo"]] + s["gallery"] if n in JOBS]
    write(path, head(s["title"], s["desc"], path, schemas, ) + nav_html(s["slug"]) + body + footer_html())


def page_town(slug, name, photo):
    path = f"/asphalt-paving-{slug}-wy/"
    c = TOWN_COPY[slug]
    trail = [("Home", "/"), ("FAQ", "/faq/"), (f"Asphalt paving in {name}, WY", path)]
    title = f"Asphalt Paving in {name}, WY | Quality Asphalt Paving"
    desc = f"Asphalt paving in {name}, WY: driveways, private roads, parking lots, repairs and recycled asphalt from a family-owned company. Free estimates."
    svc = "".join(
        f'<a class="other-card" href="/{s["slug"]}/"><span>{E(s["short"])}</span><small>{E(s["card"])}</small></a>' for s in SERVICES
    )
    near = "".join(f'<li><a href="/asphalt-paving-{t}-wy/">{n}, WY</a></li>' for t, n, _ in TOWNS if t != slug)
    x = c.get("extra")
    extra = (f'<section class="town-extra" id="{x["id"]}" aria-labelledby="{x["id"]}-h"><div class="wrap"><h2 id="{x["id"]}-h">{E(x["h2"])}</h2>'
             + "".join(f"<p>{E(p)}</p>" for p in x["text"]) + "</div></section>") if x else ""
    body = f"""
<section class="town-head">
  <div class="town-photo">{pic(photo, f'Asphalt paving job by Quality Asphalt Paving', sizes='100vw', eager=True)}</div>
  <div class="wrap town-head-inner">
    <div class="town-card">
      {crumbs(trail)}
      <h1>Asphalt paving in {name}, WY</h1>
      {''.join(f'<p>{E(p)}</p>' for p in c['intro'])}
      <div class="btn-row"><a class="btn btn-teal" href="#estimate">Free estimate</a><a class="btn btn-ghost" href="tel:{SITE['tel']}">{SITE['phone']}</a></div>
    </div>
  </div>
</section>
<section class="others" aria-labelledby="tsvc-h"><div class="wrap"><h2 id="tsvc-h">Services in {name}</h2><div class="other-grid four">{svc}</div></div></section>
<!-- TODO (after approval): add local detail for {name}: neighborhoods, past jobs here, photos from local jobs. -->
{extra}
<section class="svc-faq" aria-labelledby="tfaq-h">
  <div class="wrap faq-wrap">
    <div><p class="kicker">Questions</p><h2 id="tfaq-h">Paving in {name}: questions</h2>
      <h3 class="near-h">Other towns we serve</h3><ul class="near">{near}</ul></div>
    {faq_list(c['faqs'])}
  </div>
</section>
{estimate_section()}
"""
    area = cities(slug, name)
    schemas = [business_schema(), website_schema(), page_schema(title, desc, path, big_photo(photo)),
               service_schema(f"Asphalt paving in {name}, WY", desc, path, area), breadcrumb_schema(trail), faq_schema(c["faqs"], path)]
    write(path, head(title, desc, path, schemas) + nav_html("town") + body + footer_html())


def page_faq():
    path = "/faq/"
    trail = [("Home", "/"), ("FAQ", path)]
    title = "Asphalt Paving FAQ | Quality Asphalt Paving"
    desc = "Answers about asphalt driveways, parking lots, repairs, recycled asphalt, free estimates and the towns Quality Asphalt Paving serves."
    groups = [("General", GENERAL_FAQS)] + [(s["short"], s["faqs"]) for s in SERVICES]
    all_faqs = [qa for _, g in groups for qa in g]
    sections = "".join(
        f'<div class="faq-group"><h2>{E(n)}</h2>{faq_list(g)}</div>' for n, g in groups
    )
    towns = "".join(
        f'<h3>{c}</h3><ul class="town-links">' + "".join(f'<li>{town_ref(n, p, f"<span>{n}</span>")}</li>' for n, p in ts) + "</ul>"
        for c, ts in COUNTIES)
    body = f"""
<section class="faq-head">
  <div class="wrap">
    {crumbs(trail)}
    <h1>Questions about asphalt paving</h1>
    <p class="lead">Straight answers about driveways, parking lots, repairs and recycled asphalt. If yours isn't here, call {tel_link('', SITE['phone'])}.</p>
    <p class="muted">Last updated __UPDATED__.</p>
  </div>
</section>
<section class="faq-body">
  <div class="wrap faq-layout">
    <div>{sections}</div>
    <aside class="towns-box" aria-labelledby="towns-h">
      <h2 id="towns-h">Areas we serve</h2>
      {towns}
    </aside>
  </div>
</section>
{estimate_section()}
"""
    schemas = [business_schema(), website_schema(), page_schema(title, desc, path, OG_IMAGE), breadcrumb_schema(trail), faq_schema(all_faqs, path)]
    write(path, head(title, desc, path, schemas) + nav_html("faq") + body + footer_html())


def page_404():
    cards = "".join(f'<a class="other-card" href="/{s["slug"]}/"><span>{E(s["short"])}</span><small>{E(s["card"])}</small></a>' for s in SERVICES)
    body = f"""
<section class="nf">
  <div class="wrap nf-inner">
    <p class="kicker">Page not found</p>
    <h1>This road doesn't go through</h1>
    <p class="lead">The page you're looking for isn't here. Try one of these, or call us.</p>
    <div class="btn-row"><a class="btn btn-teal" href="/">Back to home</a><a class="btn btn-ghost" href="tel:{SITE['tel']}">Call {SITE['phone_vanity']}</a></div>
    <div class="other-grid four">{cards}<a class="other-card" href="/faq/"><span>FAQ</span><small>Answers and the towns we serve.</small></a></div>
  </div>
</section>
"""
    h = head("Page not found | Quality Asphalt Paving", "This page could not be found.", "/404.html", []).replace(
        '<meta name="robots" content="index, follow, max-image-preview:large">', '<meta name="robots" content="noindex, follow">')
    # this page has no estimate form, so its estimate buttons go to the one on the home page
    write("/404.html", (h + nav_html("404") + body + footer_html()).replace('href="#estimate"', 'href="/#estimate"'))


def all_paths():
    paths = ["/"] + [f"/{s['slug']}/" for s in SERVICES] + ["/faq/"]
    if SHOW_TOWN_PAGES:
        paths += [f"/asphalt-paving-{t}-wy/" for t, _, _ in TOWNS]
    return paths


def md_table(t):
    return (f"\n\n{t['h']}\n\n" + (t["a"] + "\n\n" if "a" in t else "") + "|  | " + " | ".join(t["cols"]) + " |\n|" + "---|" * (len(t["cols"]) + 1) + "\n"
            + "\n".join(f"| {n} | " + " | ".join(v) + " |" for n, v in t["rows"]))


def write_meta_files():
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p in all_paths():
        sm.append(f"  <url><loc>{url(p)}</loc><lastmod>{LASTMOD[p]['date']}</lastmod></url>")
    sm.append("</urlset>")
    open(os.path.join(ROOT, "sitemap.xml"), "w").write("\n".join(sm) + "\n")

    if PREVIEW:
        robots = "# Preview site: keep out of search until launch.\nUser-agent: *\nDisallow: /\n"
    else:
        robots = f"User-agent: *\nAllow: /\n\nSitemap: {url('/sitemap.xml')}\n"
    open(os.path.join(ROOT, "robots.txt"), "w").write(robots)

    town_lines = "\n".join(f"- {c}: " + ", ".join(f"[{n}, WY]({url(p)})" if SHOW_TOWN_PAGES else f"{n}, WY" for n, p in ts) for c, ts in COUNTIES)
    svc_detail = "\n\n".join(
        f"### [{x['short']}]({url('/' + x['slug'] + '/')})\n" + " ".join(x["intro"]) + "\n" + "\n".join(f"- {n}: {d}" for n, d in x["includes"])
        + f"\n\n{DETAILS[x['slug']]['steps_h']}:\n" + "\n".join(f"{i}. {a}: {b}" for i, (a, b) in enumerate(DETAILS[x["slug"]]["steps"], 1))
        + "\n\nWhat affects the price:\n" + "\n".join(f"- {a}: {b}" for a, b in DETAILS[x["slug"]]["price"])
        + (md_table(DETAILS[x["slug"]]["table"]) if "table" in DETAILS[x["slug"]] else "") for x in SERVICES)
    qa = "\n\n".join(f"**{q}**\n{a}" for q, a in GENERAL_FAQS + [f for x in SERVICES for f in x["faqs"]])
    jobs = "\n".join(f"- {j[3]}: {j[4]}" for j in list(JOBS.values()) + JOBS_NO_PHOTO)
    updated = max(v["date"] for k, v in LASTMOD.items() if k in all_paths())
    llms = f"""# {SITE['name']}

> {SITE['name']} is a family-owned asphalt paving company based in {SITE['city']}, Wyoming, in business since {SITE['since']}. It paves and repairs driveways, private roads and parking lots for homes and businesses, and hauls and installs gravel and recycled asphalt (millings). Licensed and insured. Estimates and project planning are free.

- Legal name: {SITE['legal']}
- Phone: {SITE['phone']} (also written {SITE['phone_vanity']})
- Address: {SITE['street']}, {SITE['city']}, {SITE['region']} {SITE['zip']}
- Office hours: {SITE['hours_text']}
- Paving season: typically April to November
- Warranty: 1 year
- Free estimates: call, or send the form at {url('/#estimate')}
- Last updated: {updated}

## Services

{svc_detail}

## Areas served
{town_lines}

## Jobs we've paved

{jobs}

## Questions and answers

{qa}

## More
- [FAQ]({url('/faq/')})
"""
    open(os.path.join(ROOT, "llms.txt"), "w").write(llms)

    noindex = '  Header set X-Robots-Tag "noindex, nofollow"\n' if PREVIEW else ""
    towns_off = "" if SHOW_TOWN_PAGES else """
# Town pages are hidden: send their old addresses to the towns list on the FAQ page (302, so they can come back)
RewriteRule ^asphalt-paving-[a-z-]+-wy(/|$) /faq/#towns-h [R=302,L,NE]
"""
    host = BASE_URL.split("//")[1]
    one_host = "" if PREVIEW else f"""# One main address: www goes straight to {host}
RewriteCond %{{HTTP_HOST}} ^www\\.{re.escape(host)}$ [NC]
RewriteRule ^ {"https" if FORCE_HTTPS else "%{REQUEST_SCHEME}"}://{host}%{{REQUEST_URI}} [L,R={"301" if FORCE_HTTPS else "302"}]
"""
    to_https = """RewriteCond %{HTTPS} off
RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]
""" if FORCE_HTTPS else ""
    # The old GoDaddy site was one page (checked Dec 29: its sitemap, menu and links), so only "/" was ever listed.
    # Its sitemap file moves for good; the usual page names are forwarded too in case someone saved or guessed one.
    old_site = "" if PREVIEW else """
# Old site: forward its sitemap, and common page names, to the matching new page
RewriteRule ^sitemap\\.website\\.xml$ /sitemap.xml [R=301,L]
RewriteRule ^(?:home|about|about-us|gallery|photo-gallery|photos|services|m|f)/?$ / [R=301,L,NC]
RewriteRule ^(?:contact|contact-us|quote|get-a-quote|estimate)/?$ /#estimate [R=301,L,NC,NE]
RewriteRule ^(?:driveways)/?$ /asphalt-driveways/ [R=301,L,NC]
RewriteRule ^(?:parking-lots|commercial)/?$ /parking-lot-paving/ [R=301,L,NC]
RewriteRule ^(?:repair|patching)/?$ /asphalt-repair/ [R=301,L,NC]
RewriteRule ^(?:gravel)/?$ /gravel-recycled-asphalt/ [R=301,L,NC]
"""
    ht = f"""# Generated by _build/build.py
Options -Indexes
DirectoryIndex index.html
ErrorDocument 404 /404.html

RewriteEngine On
# The security certificate check has to reach its own file, whatever the rules below say
RewriteRule ^\\.well-known/ - [L]
{one_host}{to_https}
# One address per page: /page/index.html goes to /page/
RewriteCond %{{THE_REQUEST}} \\s/+(?:[^?\\s]*/)?index\\.html[?\\s]
RewriteRule ^(.*/)?index\\.html$ /$1 [R=301,L]
{old_site}{towns_off}
# Keep build files and notes private
RewriteRule ^_build(/|$) - [F,L]
RewriteRule (^|/)\\. - [F,L]
<FilesMatch "\\.(md|py)$">
  Require all denied
</FilesMatch>

<IfModule mod_headers.c>
{noindex}  Header set X-Content-Type-Options "nosniff"
  Header set Referrer-Policy "strict-origin-when-cross-origin"
  # Pages (and anything not listed below): ask the server for the newest version on every visit
  Header set Cache-Control "no-cache"
  # Styles, scripts, pictures and icons: safe to keep, because build.py gives a changed file a new ?v= address
  <FilesMatch "\\.(webp|jpg|png|svg|css|js|woff2)$">
    Header set Cache-Control "public, max-age=2592000"
  </FilesMatch>
</IfModule>
"""
    open(os.path.join(ROOT, ".htaccess"), "w").write(ht)



def main():
    a = os.path.join(ROOT, "assets")
    os.makedirs(a, exist_ok=True)
    built = {"img": build_images(), "brand": build_brand_assets()}
    with open(MANIFEST, "w") as f:
        json.dump(built, f, indent=1, sort_keys=True)
    shutil.copy(os.path.join(HERE, "site.css"), os.path.join(a, "site.css"))
    shutil.copy(os.path.join(HERE, "site.js"), os.path.join(a, "site.js"))
    for d in ("rail", "fonts"):
        shutil.rmtree(os.path.join(a, d), ignore_errors=True)
        shutil.copytree(os.path.join(HERE, d), os.path.join(a, d), ignore=shutil.ignore_patterns("*.txt"))
    css = os.path.join(a, "site.css")  # after the pictures it points to are in place
    with open(css) as f:
        styles = versioned(f.read())
    with open(css, "w") as f:
        f.write(styles)
    page_home()
    for s in SERVICES:
        page_service(s)
    for t in TOWNS:
        if SHOW_TOWN_PAGES:
            page_town(*t)
        else:
            shutil.rmtree(os.path.join(ROOT, f"asphalt-paving-{t[0]}-wy"), ignore_errors=True)
    page_faq()
    page_404()
    write_meta_files()
    with open(LASTMOD_FILE, "w") as f:
        json.dump(LASTMOD, f, indent=1, sort_keys=True)
    print("Built", len(all_paths()) + 1, "pages into", ROOT)


if __name__ == "__main__":
    main()
