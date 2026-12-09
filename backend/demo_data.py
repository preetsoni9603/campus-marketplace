import random
import struct
import zlib

ITEMS = [
    ("Calculus: Early Transcendentals", "Stewart calculus textbook, 8th edition. Some highlighting, no missing pages.", "Books", 45, "textbook"),
    ("University Physics textbook", "Young and Freedman physics textbook, volume 1, used for PHYS 1610.", "Books", 50, "textbook"),
    ("Organic Chemistry textbook", "Klein organic chemistry textbook with solutions manual.", "Books", 60, "textbook"),
    ("Intro to Psychology textbook", "Psychology textbook for PSY 1010, clean copy.", "Books", 30, "textbook"),
    ("Microeconomics textbook", "Mankiw principles of microeconomics textbook, 9th edition.", "Books", 35, "textbook"),
    ("TI-84 Plus graphing calculator", "TI-84 graphing calculator for math and statistics classes. New batteries.", "Electronics", 70, "calculator"),
    ("TI-30XS scientific calculator", "Scientific calculator allowed on most exams.", "Electronics", 12, "calculator"),
    ("Casio graphing calculator", "Casio fx-9750 graphing calculator, works great for calculus.", "Electronics", 40, "calculator"),
    ("Dell laptop 15 inch", "Dell Inspiron laptop, 8GB RAM, 256GB SSD, charger included.", "Electronics", 280, "laptop"),
    ("MacBook Air laptop", "MacBook Air M1 laptop, 2020, battery in good shape.", "Electronics", 550, "laptop"),
    ("Lenovo ThinkPad laptop", "ThinkPad laptop for coding, 16GB RAM.", "Electronics", 320, "laptop"),
    ("Sony noise cancelling headphones", "Sony WH-1000XM4 wireless headphones, great for studying in the library.", "Electronics", 150, "headphones"),
    ("JBL wireless earbuds", "JBL wireless earbuds with charging case.", "Electronics", 35, "headphones"),
    ("Wooden study desk", "Small wooden study desk that fits in a dorm room.", "Furniture", 40, "desk"),
    ("Rolling desk chair", "Rolling office desk chair with adjustable height.", "Furniture", 25, "desk"),
    ("Folding desk", "Folding desk for small apartments, easy to move.", "Furniture", 20, "desk"),
    ("LED desk lamp", "LED desk lamp with three brightness levels and USB port.", "Furniture", 15, "lamp"),
    ("Floor lamp", "Tall floor lamp with warm light bulb.", "Dorm & Decor", 18, "lamp"),
    ("Clip-on reading lamp", "Clip-on lamp for bunk beds and reading.", "Dorm & Decor", 8, "lamp"),
    ("Mini fridge 3.1 cu ft", "Mini fridge with small freezer, fits under a dorm desk.", "Appliances", 60, "fridge"),
    ("Compact mini fridge", "Compact mini fridge, quiet, pick up near Grand Hall.", "Appliances", 45, "fridge"),
    ("Microwave 700 watt", "Small microwave oven, perfect for dorm cooking.", "Appliances", 30, "microwave"),
    ("Microwave with turntable", "Microwave with turntable and timer.", "Appliances", 35, "microwave"),
    ("Keurig coffee maker", "Single cup coffee maker, includes a few pods.", "Kitchen", 25, "coffee"),
    ("French press coffee", "Glass French press for coffee, 34 oz.", "Kitchen", 12, "coffee"),
    ("Cooking pots and pans set", "Set of pots and pans for an apartment kitchen.", "Kitchen", 30, "kitchen"),
    ("Plates and bowls set", "Plates, bowls and mugs for four people.", "Kitchen", 15, "kitchen"),
    ("SLU Billikens hoodie", "Navy SLU Billikens hoodie, size medium.", "Clothing", 25, "clothing"),
    ("Winter jacket", "Warm winter jacket for St. Louis winters, size large.", "Clothing", 40, "clothing"),
    ("Road bike", "Road bike with medium frame, new tires last spring.", "Sports & Outdoors", 120, "bike"),
    ("Mountain bike", "Mountain bike with front suspension and bike lock.", "Sports & Outdoors", 140, "bike"),
    ("Bike helmet", "Bike helmet, adjustable size, barely used.", "Sports & Outdoors", 15, "bike"),
    ("Yoga mat", "Thick yoga mat with carrying strap.", "Sports & Outdoors", 10, "fitness"),
    ("Adjustable dumbbells", "Pair of adjustable dumbbells, 5 to 25 pounds.", "Sports & Outdoors", 60, "fitness"),
    ("Twin XL bed sheets", "Twin XL bed sheets that fit dorm beds.", "Dorm & Decor", 12, "bedding"),
    ("Mattress topper twin XL", "Memory foam mattress topper for a twin XL dorm bed.", "Dorm & Decor", 25, "bedding"),
]

BOOKSTORE_ITEMS = [
    ("SLU Billikens crewneck sweatshirt", "Official SLU crewneck sweatshirt in navy. Sizes S to XL.", "Clothing", 45, 20, "clothing"),
    ("SLU coffee mug", "Ceramic 12 oz mug with the SLU logo.", "Kitchen", 12, 30, "coffee"),
    ("SLU spiral notebook", "College ruled spiral notebook with the SLU crest, 3 subjects.", "Other", 6, 50, "supplies"),
    ("TI-84 Plus CE graphing calculator", "New TI-84 Plus CE graphing calculator in the box.", "Electronics", 129, 8, "calculator"),
    ("SLU baseball cap", "Adjustable SLU Billikens baseball cap.", "Clothing", 22, 15, "clothing"),
    ("Lab goggles", "Safety goggles required for chemistry and biology labs.", "Other", 9, 40, "supplies"),
]

SELLERS = ["alex", "maya", "jordan", "priya", "sam", "chris"]

CONDITIONS = ["New", "Fair", "Fair", "Needs repair"]

COLORS = {
    "Books": ((200, 120, 40), (245, 205, 130)),
    "Electronics": ((40, 45, 60), (130, 140, 165)),
    "Furniture": ((120, 75, 50), (205, 160, 125)),
    "Dorm & Decor": ((200, 90, 120), (245, 190, 205)),
    "Appliances": ((150, 160, 175), (225, 232, 240)),
    "Kitchen": ((40, 120, 140), (150, 215, 220)),
    "Clothing": ((32, 44, 120), (95, 115, 200)),
    "Sports & Outdoors": ((35, 130, 90), (140, 210, 170)),
    "Other": ((110, 80, 160), (195, 175, 230)),
}


def make_photo(category, size=320):
    top, bottom = COLORS.get(category, COLORS["Other"])
    rows = []
    box_start, box_end = size // 3, size * 2 // 3
    for y in range(size):
        t = y / size
        color = bytes(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        if box_start <= y < box_end:
            white = bytes((255, 255, 255))
            row = color * box_start + white * (box_end - box_start) + color * (size - box_end)
        else:
            row = color * size
        rows.append(b"\x00" + row)
    raw = b"".join(rows)

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")


def many_listings(count, seed=7):
    picker = random.Random(seed)
    words = ["Used", "Like new", "Cheap", "Great", "Clean", "Barely used", "Spare", "Old"]
    listings = []
    for number in range(count):
        name, description, category, price, topic = ITEMS[number % len(ITEMS)]
        if number >= len(ITEMS):
            name = f"{picker.choice(words)} {name[0].lower()}{name[1:]}"
        listings.append({
            "name": name,
            "description": description,
            "category": category,
            "price": max(1, round(price * picker.uniform(0.7, 1.3))),
            "condition": picker.choice(CONDITIONS),
            "topic": topic,
            "seller": SELLERS[number % len(SELLERS)],
        })
    return listings
