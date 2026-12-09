"""Invented names for the demo business (R-062; rule 6).

Every name here was made up for this project, and checked by reading
against well-known brands and places; a test cannot do that check, so a
change here is reviewed for it (R-062). The business is a coffee
roaster and wholesaler that sells to cafés, bakeries and offices, and buys
green coffee, packaging and equipment. Addresses use invented towns and
e-mail addresses use the reserved ``.example`` domain, so none can reach
anyone.
"""

# Customers: an invented first word and a kind of business.
CUSTOMER_WORDS = (
    "Brindlewood",
    "Quillfern",
    "Marrowgate",
    "Tessalind",
    "Oakhollow",
    "Pellucid",
    "Saffrel",
    "Vantwick",
    "Corriander",
    "Mistlebrook",
    "Juniveil",
    "Halvering",
)
CUSTOMER_KINDS = ("Café", "Bakery", "Kitchen", "Espresso Bar", "Offices", "Deli")

# Suppliers: what they sell decides their name.
SUPPLIERS = (
    ("Altiveda Green Coffee Traders", "green coffee"),
    ("Rondelay Bean Importers", "green coffee"),
    ("Kestrow Highland Growers Cooperative", "green coffee"),
    ("Northgate Packaging Works", "packaging"),
    ("Pemberlin Paper & Pouch", "packaging"),
    ("Corvane Brewing Equipment", "equipment"),
    ("Silvermead Dairy Supply", "milk"),
    ("Tollvane Freight & Storage", "services"),
)

# Products: (name, internal reference, unit cost in cents, unit price in cents).
PRODUCTS = (
    ("House Blend, 1 kg", "HB-1000", 1450, 2600),
    ("House Blend, 250 g", "HB-0250", 410, 790),
    ("Lanternwick Espresso, 1 kg", "LE-1000", 1620, 2900),
    ("Lanternwick Espresso, 250 g", "LE-0250", 450, 850),
    ("Altiveda Single Origin, 1 kg", "AS-1000", 1980, 3500),
    ("Kestrow Highland, 1 kg", "KH-1000", 2100, 3700),
    ("Decaf, water process, 1 kg", "DW-1000", 1750, 3100),
    ("Cold Brew Concentrate, 1 l", "CB-1000", 520, 1100),
    ("Filter Papers, box of 100", "FP-0100", 180, 450),
    ("Takeaway Cups, sleeve of 50", "TC-0050", 320, 690),
    ("Oat Drink, case of 6", "OD-0006", 980, 1590),
    ("Barista Training, half day", "BT-0001", 0, 18000),
)

# Invented towns, each with a country Odoo knows by code.
TOWNS = (
    ("Marrow Bay", "NL"),
    ("Linden Ferry", "BE"),
    ("Upper Tessel", "DE"),
    ("Corrin Vale", "FR"),
    ("Saltmere", "NL"),
    ("Hollowen Cross", "IE"),
)

# Internal references of the products that are services, not goods.
SERVICES = frozenset({"BT-0001"})
