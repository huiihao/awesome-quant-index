import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
URL = (ROOT / "index.html").as_uri()
SHOTS = ROOT / "shots"
SHOTS.mkdir(exist_ok=True)

errors, console = [], []

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
    page.on("console", lambda m: console.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: errors.append(str(e)))

    page.goto(URL)
    page.wait_for_timeout(400)

    total = page.locator(".item").count()
    count_text = page.locator("#count").inner_text()
    sections = page.locator(".secbtn").count()
    chips = page.locator("#taglist .chip").count()
    summary = page.locator("#summary").inner_text()
    print("rendered items:", total)
    print("count label  :", count_text)
    print("sections     :", sections)
    print("tag chips    :", chips)
    print("summary      :", summary.replace("\n", " | "))

    page.screenshot(path=str(SHOTS / "01-home.png"))

    # 1) search
    page.fill("#q", "backtest")
    page.wait_for_timeout(300)
    n_search = page.locator(".item").count()
    print("search 'backtest' ->", n_search, "|", page.locator("#count").inner_text())

    # 2) section filter + tag filter
    page.fill("#q", "")
    page.wait_for_timeout(250)
    page.click('.secbtn[data-sec="Factor Analysis"]')
    page.wait_for_timeout(200)
    n_sec = page.locator(".item").count()
    page.screenshot(path=str(SHOTS / "02-section.png"))
    page.click('#taglist .chip[data-tag="Python"]')
    page.wait_for_timeout(200)
    n_facet = page.locator(".item").count()
    print("section Factor Analysis ->", n_sec, "| +Python ->", n_facet)
    print("hash:", page.evaluate("location.hash"))

    # 3) reload keeps state
    page.reload()
    page.wait_for_timeout(400)
    print("after reload same filter ->", page.locator(".item").count(),
          "| hash:", page.evaluate("location.hash"))

    # 4) clear + hide services + sort by name
    page.click("#clear")
    page.wait_for_timeout(200)
    before = page.locator(".item").count()
    page.check("#hidesvc")
    page.wait_for_timeout(200)
    after = page.locator(".item").count()
    print("hide services:", before, "->", after)

    page.uncheck("#hidesvc")
    page.select_option("#sort", "name")
    page.fill("#q", "garch")
    page.wait_for_timeout(300)
    names = page.locator(".item .name").all_inner_texts()[:6]
    print("sort=name + 'garch':", [n.strip() for n in names])
    page.screenshot(path=str(SHOTS / "03-garch.png"))

    # 5) expand a long description
    page.click("#clear")
    page.wait_for_timeout(250)
    exp = page.locator(".expand").first
    if exp.count():
        exp.click()
        page.wait_for_timeout(150)
        print("expand ok, open cards:", page.locator(".item.open").count())

    b.close()

print("page errors:", errors or "none")
print("console problems:", console or "none")
