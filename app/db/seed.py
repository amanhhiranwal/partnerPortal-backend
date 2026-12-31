"""Seed local development data taken from the Figma prototype.

Run:  python -m app.db.seed
Needs SEED_DEMO_PASSWORD in .env to create the demo partner login.
"""

from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import BlogPost, HeroSlide, NewsItem, Notification, Product, Representative, SpecSheet, User

STORAGE = Path(__file__).resolve().parents[2] / "storage"

REPRESENTATIVES = [
    dict(code="MSM00516", name="Mr Rakesh", role="Area sales manager", territory="North (Uttar Pradesh, Delhi NCR)", states=["Uttar Pradesh", "Delhi", "Haryana", "Uttarakhand", "Punjab", "Chandigarh"]),
    dict(code="MSM00231", name="Ms Anita Rao", role="Regional sales manager", territory="South (Karnataka, Tamil Nadu, Kerala)", states=["Karnataka", "Tamil Nadu", "Kerala", "Andhra Pradesh", "Telangana"]),
    dict(code="MSM00348", name="Mr Sanjay Patil", role="Area sales manager", territory="West (Maharashtra, Gujarat, Goa)", states=["Maharashtra", "Gujarat", "Goa", "Rajasthan", "Madhya Pradesh"]),
    dict(code="MSM00412", name="Mr Arindam Sen", role="Area sales manager", territory="East (West Bengal, Odisha, Bihar)", states=["West Bengal", "Odisha", "Bihar", "Jharkhand", "Assam"]),
]

PRODUCTS = [
    dict(slug="interactive-flat-panel-86-4k", sku="SG-IFP-86", name='Interactive Flat Panel 86" 4K', company="Synergy Global", category="Interactive Flat Panels", tagline="Android 13 · 20-point touch · OPS slot", image="/images/products/interactive-flat-panel.png", is_new=True),
    dict(slug="led-video-wall-p1-8-indoor", sku="SG-LED-P18", name="LED Video Wall P1.8 Indoor", company="Synergy Global", category="LED Video Walls", tagline="Seamless 4K canvas · front serviceable", image="/images/products/led-video-wall.png", is_new=True),
    dict(slug="dc-fast-charger-120kw", sku="SP-DCF-120", name="DC Fast Charger 120 kW", company="Synergy Power", category="EV Charging", tagline="Dual CCS2 · OCPP 1.6J · IP55", image="/images/products/dc-fast-charger.png", is_new=True),
    dict(slug="lithium-battery-cabinet-15kwh", sku="SP-LBC-015", name="Lithium Battery Cabinet 15 kWh", company="Synergy Power", category="Battery & Storage", tagline="LFP · 6000 cycles · rack mountable", image="/images/products/battery-cabinet.png", is_new=True),
    dict(slug="modular-ups-10-200-kva", sku="SP-UPS-200", name="Modular UPS 10–200 kVA", company="Synergy Power", category="UPS & Backup Power", tagline="Online double conversion · N+1 redundancy", image="/images/products/modular-ups-200kva.png", is_new=False),
    dict(slug="ac-wallbox-charger-7-4-kw", sku="SP-ACW-074", name="AC Wallbox Charger 7.4 kW", company="Synergy Power", category="EV Charging", tagline="Type 2 · app control · IP54", image="/images/products/ac-wallbox-7kw.png", is_new=False),
    dict(slug="online-tower-ups-6-20-kva", sku="SP-TUP-020", name="Online Tower UPS 6–20 kVA", company="Synergy Power", category="UPS & Backup Power", tagline="Pure sine wave · 3-phase input", image="/images/products/online-tower-ups-20kva.png", is_new=False),
    dict(slug="rack-battery-module-10-kwh", sku="SP-RBM-010", name="Rack Battery Module 10 kWh", company="Synergy Power", category="Battery & Storage", tagline='48 V LFP · 19" rack · stackable', image="/images/products/rack-battery-module-10kwh.png", is_new=False),
    dict(slug="solar-string-inverter-50-kw", sku="SP-SIV-050", name="Solar String Inverter 50 kW", company="Synergy Power", category="Solar & Renewables", tagline="4 MPPT · IP66 · 98.6% efficiency", image="/images/products/solar-string-inverter-50kw.png", is_new=False),
]

SPEC_SHEETS = [
    ("Synergy Global", 'Interactive Flat Panel 65/75/86" — Datasheet', 3.1),
    ("Synergy Global", "LED Video Wall P1.8 — Technical specs", 2.2),
    ("Synergy Global", "OPS PC i5 / i7 — Datasheet", 1.4),
    ("Synergy Power", "DC Fast Charger 60/120 kW — Datasheet", 2.4),
    ("Synergy Power", "Modular UPS 10–200 kVA — Brochure", 4.8),
    ("Synergy Power", "Lithium Battery Cabinet — Datasheet", 1.9),
]

HERO_SLIDES = [
    dict(
        variant="h1",
        headline="Welcome to the Synergy Global Partner Portal",
        subtitle="Connecting partners. Creating opportunities.",
        image_url="/images/hero/slide-1-energy-skyline.jpg",
    ),
    dict(
        variant="h2",
        headline="Innovation That Moves Business Forward.",
        subtitle="Explore next-generation energy and technology solutions designed to create impact, drive efficiency and unlock new possibilities.",
        image_url="/images/hero/slide-2-ev-station.jpg",
    ),
    dict(
        variant="h2",
        headline="Stronger Together. Growing Together.",
        subtitle="Build meaningful connections, strengthen partnerships and achieve more through a shared vision for success.",
        image_url="/images/hero/slide-3-partnership.jpg",
    ),
    dict(
        variant="h2",
        headline="Turning Opportunities Into Growth.",
        subtitle="Discover new business opportunities, access innovative solutions and expand your reach with the Synergy partner ecosystem.",
        image_url="/images/hero/slide-4-industrial-energy.jpg",
    ),
    dict(
        variant="h2",
        headline="Everything You Need. All in One Place.",
        subtitle="Access essential resources, product insights, marketing materials and dedicated support to make your partnership more rewarding.",
        image_url="/images/hero/slide-5-control-room.jpg",
    ),
]

NEWS = [
    dict(theme="dark", eyebrow="Built for what’s next", title="Powering your next big opportunity.", body="Discover partner-ready products, smarter tools and the support to help your business grow.", cta="Explore Products", cta_to="/app/products", image="/images/news/skyline.png"),
    dict(theme="light", eyebrow="Built for what’s next", title="Knowledge That Drives Progress", body="Discover insights and updates from across the global power and energy industry.", cta="Explore Blogs", cta_to="/app/blogs", image="/images/news/knowledge-progress.png"),
]

BLOGS = [
    dict(category="Industry insight", title="How interactive panels are reshaping smart classrooms", excerpt="What schools look for when they upgrade, and how to position the right bundle.", published=date(2026, 12, 8), read_minutes=4),
    dict(category="EV & energy", title="Selling EV charging to housing societies", excerpt="A partner playbook: site survey, load sanction and after-sales.", published=date(2026, 12, 2), read_minutes=6),
    dict(category="Partner story", title="How a Pune dealer doubled UPS revenue in a year", excerpt="Bundling batteries and AMC contracts with every installation.", published=date(2026, 11, 25), read_minutes=5),
]

NOTIFICATIONS = [
    ("Your partner application is approved", "You can now place orders and download price lists."),
    ("New spec sheets: EV Charging range", "Updated datasheets for 7.4 kW to 120 kW chargers."),
    ("Diwali partner offer is live", "Extra 4% margin on interactive flat panels till 31 Dec."),
]


def _tiny_pdf(title: str) -> bytes:
    """A minimal single-page PDF so the Download buttons work in development."""
    safe = title.replace("\\", "").replace("(", "[").replace(")", "]").encode("latin-1", "replace").decode("latin-1")
    stream = f"BT /F1 18 Tf 60 740 Td ({safe}) Tj ET\nBT /F1 11 Tf 60 710 Td (Placeholder datasheet - replace with the real PDF.) Tj ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def seed(db: Session) -> None:
    if db.scalar(select(Representative.id).limit(1)) is None:
        reps = [Representative(**r) for r in REPRESENTATIVES]
        db.add_all(reps)
        db.flush()
    rep = db.scalar(select(Representative).where(Representative.code == "MSM00516"))

    for p in PRODUCTS:
        existing_product = db.scalar(select(Product).where(Product.slug == p["slug"]))
        if existing_product is None:
            db.add(Product(**p))
        else:
            existing_product.sku = p["sku"]
            existing_product.name = p["name"]
            existing_product.company = p["company"]
            existing_product.category = p["category"]
            existing_product.tagline = p["tagline"]
            existing_product.image = p["image"]
            existing_product.is_new = p["is_new"]

    if db.scalar(select(SpecSheet.id).limit(1)) is None:
        (STORAGE / "specs").mkdir(parents=True, exist_ok=True)
        for i, (company, title, size) in enumerate(SPEC_SHEETS):
            name = f"spec-{i + 1}.pdf"
            target = STORAGE / "specs" / name
            if not target.exists():
                target.write_bytes(_tiny_pdf(title))
            db.add(SpecSheet(company=company, title=title, size_mb=size, file_path=f"specs/{name}", sort_order=i))

    if db.scalar(select(HeroSlide.id).limit(1)) is None:
        db.add_all([HeroSlide(sort_order=i, is_active=True, **s) for i, s in enumerate(HERO_SLIDES)])

    if db.scalar(select(NewsItem.id).limit(1)) is None:
        db.add_all([NewsItem(sort_order=i, **n) for i, n in enumerate(NEWS)])

    if db.scalar(select(BlogPost.id).limit(1)) is None:
        db.add_all([BlogPost(**b) for b in BLOGS])

    if db.scalar(select(Notification.id).limit(1)) is None:
        db.add_all([Notification(title=t, body=b) for t, b in NOTIFICATIONS])

    if settings.seed_demo_password:
        email = "gautam.k@makerspacemasters.com"
        if db.scalar(select(User.id).where(User.email == email)) is None:
            db.add(
                User(
                    email=email,
                    password_hash=hash_password(settings.seed_demo_password),
                    first_name="Gautam",
                    last_name="Kumar",
                    mobile="98110 22334",
                    designation="Proprietor",
                    company_name="Makerspace Masters",
                    partner_type="Distributor",
                    is_active=True,
                    representative_id=rep.id if rep else None,
                )
            )
    else:
        print("SEED_DEMO_PASSWORD is empty - skipping the demo partner login.")
    db.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        seed(session)
    print("Seed complete.")
