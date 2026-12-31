"""Public teaching service smoke tests. No sign-in, matches, uploads or media."""
import sys
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

MAIN = "https://alberttansinhon.com"
PAGES = "https://albertito-ai.github.io"
SCHOOL = "https://bert-faculties.travelingbert.chatgpt.site"
ARCADES = [MAIN + "/math-arcade/", PAGES + "/Albertito-AI/math-arcade/"]
TOOLS = PAGES + "/atlas-footnote-organiser/"
GAMES = ("forge", "lattice", "nim", "parity", "reversi", "sudoku")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def visit(page, url):
    response = page.goto(url, wait_until="domcontentloaded", timeout=30000)
    require(response and response.ok and urlsplit(page.url).netloc == urlsplit(url).netloc,
            "Expected a successful document on the selected host")


def fit(page):
    require(page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),
            "Horizontal scrolling at the test size")


def citations(page):
    visit(page, TOOLS)
    page.locator("#target").select_option("australian-guide-to-legal-citation:cite")
    page.locator("#raw").fill("Wrongs Act 1958 (Vic) ss 28F–G.")
    page.locator("#convert").click()
    expect(page.locator("#copy")).to_be_disabled()
    raw = "Unlawful Assemblies and Processions Act 1958 (Vic) ss 5–6, 10–12, 26–29."
    page.locator("#raw").fill(raw)
    page.locator("#convert").click()
    expect(page.locator("#citation")).to_have_text(raw.replace("26–29", "26–9"), timeout=12000)
    expect(page.locator("#copy")).to_be_enabled()
    fit(page)


def lessons(page):
    visit(page, SCHOOL + "/courses.html")
    links = page.locator('article a[href^="practice.html#"]')
    targets = links.evaluate_all("a => a.map(t => t.hash.slice(1))")
    require(len(set(targets)) == len(targets) >= 56, "Course practice links missing or duplicated")
    links.first.click()
    page.wait_for_selector("article:visible .check")
    require(set(page.locator("article").evaluate_all("a => a.map(t => t.id)")) == set(targets),
            "A course has lost its case")
    require(page.locator("article .tasks details").count() >= 210, "Lesson comparisons missing")
    case = page.locator("article:visible")
    expect(case).to_have_id(targets[0])
    results = []
    for option in case.locator(".option").all():
        option.click()
        case.locator(".check").click()
        reply = case.locator(".reply")
        results.append(reply.get_attribute("data-result"))
        require(len(reply.inner_text()) > 20, "An answer lacks feedback")
        case.locator(".clear").click()
    require(sorted(results) == ["correct", "wrong", "wrong"], "Ambiguous answers")
    fit(page)


def games(page, start):
    visit(page, start + "#games")
    expect(page.locator("a.game-card")).to_have_count(6)
    for game in GAMES:
        page.evaluate("game => location.hash = '#play/' + game + '/2/1'", game)
        page.locator("#game-board:not([aria-busy]) button").first.wait_for(state="attached")
        if game == "forge":
            expect(page.locator(".tf-tile[aria-label]")).to_have_count(4)
            page.locator('[data-action="hint"]').click()
            expect(page.locator('[data-action="hint"]')).to_have_text("More hint")
        if game == "sudoku":
            expect(page.locator(".sdk-cell[aria-label]")).to_have_count(81)
        expect(page.locator("#game-board")).not_to_contain_text("Try again")
        fit(page)
        page.evaluate("location.hash = '#games'")
        page.locator("a.game-card").first.wait_for()


def run(browser):
    failures = []
    for label, action, width in (
        ("Legal citations", citations, 1280), ("Courses", lessons, 390),
        ("Arcade", lambda p: games(p, ARCADES[0]), 390),
        ("Arcade mirror", lambda p: games(p, ARCADES[1]), 1280),
    ):
        context = browser.new_context(viewport={"width": width, "height": 850}, service_workers="block")
        try:
            page = context.new_page()
            page.set_default_timeout(12000)
            errors = []
            page.on("pageerror", lambda error: errors.append(type(error).__name__))
            def allow(route):
                request = route.request
                split = urlsplit(request.url)
                if (request.method == "GET" and split.scheme == "https"
                        and split.netloc in {urlsplit(h).netloc for h in (MAIN, SCHOOL, PAGES)}
                        and request.resource_type != "media"):
                    return route.continue_()
                return route.abort()
            page.route("**/*", allow)
            action(page)
            require(not errors, "Browser exception")
            print(label, "passed")
        except Exception as error:
            failures.append(label)
            print(label, type(error).__name__, file=sys.stderr)
        finally:
            context.close()
    return int(bool(failures))


if __name__ == "__main__":
    with sync_playwright() as tools:
        with tools.chromium.launch() as browser:
            sys.exit(run(browser))
