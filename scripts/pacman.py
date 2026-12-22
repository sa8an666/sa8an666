"""Draw the last year of GitHub contributions as a Pac-Man board (standard library only).

Usage: GITHUB_TOKEN=... python scripts/pacman.py <github-login>
Writes assets/pacman.svg (53 weeks) and assets/pacman-phone.svg (26 weeks).
"""
import json, os, sys, urllib.request

INK, CREAM, YELLOW = "#171412", "#FFF4DF", "#FFB627"
LEVELS = {"FIRST_QUARTILE": "#3F6124", "SECOND_QUARTILE": "#5C8A35", "THIRD_QUARTILE": "#74B043", "FOURTH_QUARTILE": "#8BD450"}
GHOSTS = ["#FF6B4A", "#79AEFF", "#C9A7FF", CREAM]
STEP, SPEED, OFF = 15, 190, 110  # px per cell, px per second, px run off each side

def fetch(login):
    q = "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{weeks{contributionDays{weekday contributionLevel}}}}}}"
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"l": login}}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json", "User-Agent": "profile-pacman"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GitHub API error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]

def draw(weeks, width, shift=3.0):
    n = len(weeks); x0 = (width - (n - 1) * STEP) / 2; y0 = 36; height = y0 * 2 + 6 * STEP
    left, right = -OFF, width + OFF
    # one row after another, alternating direction; row changes happen out of sight
    pts, d = [(left, y0, 0)], 0
    for row in range(7):
        d += right - left; x = right if row % 2 == 0 else left
        pts.append((x, y0 + row * STEP, d))
        if row < 6:
            d += STEP; pts.append((x, y0 + (row + 1) * STEP, d))
    total = d; T = total / SPEED
    run = "".join(f"{100*p/total:.3f}%{{transform:translate({x:.0f}px,{y}px)}}" for x, y, p in pts)
    row_len = right - left + STEP
    face = "".join(f"{100*r*row_len/total:.3f}%{{transform:scaleX({1 if r % 2 == 0 else -1})}}" for r in range(7)) + "100%{transform:scaleX(1)}"
    css = (f"@keyframes run{{{run}}}@keyframes face{{{face}}}@keyframes eat{{0%,16%{{opacity:0}}20%,100%{{opacity:1}}}}"
           ".u{transform:rotate(-36deg)}.d{transform:rotate(36deg)}@keyframes up{50%{transform:rotate(-3deg)}}@keyframes dn{50%{transform:rotate(3deg)}}"
           f".r{{animation:run {T:.2f}s linear infinite}}.f{{animation:face {T:.2f}s step-end infinite}}.e{{animation:eat {T:.2f}s linear infinite}}"
           ".u{animation:up .28s linear infinite}.d{animation:dn .28s linear infinite}"
           "@media(prefers-reduced-motion:reduce){*{animation:none!important}}")
    food = []
    for i, w in enumerate(weeks):
        for day in w["contributionDays"]:
            row = day["weekday"]; x, y = x0 + i * STEP, y0 + row * STEP
            c = LEVELS.get(day["contributionLevel"])
            along = (x - left) if row % 2 == 0 else (right - x)
            t = (row * row_len + along) / SPEED
            delay = f'class="e" style="animation-delay:{t - T - shift:.2f}s"'
            food.append(f'<rect {delay} x="{x-5.5:.1f}" y="{y-5.5}" width="11" height="11" rx="2.5" fill="{c}"/>' if c else f'<circle {delay} cx="{x:.1f}" cy="{y}" r="1.8"/>')
    def mover(lag, inner, rest):
        return f'<g class="r" style="animation-delay:{lag / SPEED - T - shift:.2f}s" transform="translate({rest} {y0})">{inner}</g>'
    ghosts = "".join(mover(30 + 21 * k, f'<path d="M-8 8V-1A8 8 0 0 1 8-1V8L5.300 5 2.700 8 0 5-2.700 8-5.300 5Z" fill="{c}" stroke="{INK}" stroke-width="1.500"/><circle cx="-3" cy="-1" r="2.200" fill="#fff" stroke="{INK}" stroke-width=".6"/><circle cx="3" cy="-1" r="2.200" fill="#fff" stroke="{INK}" stroke-width=".6"/><circle cx="-3" cy="-1" r="1" fill="{INK}"/><circle cx="3" cy="-1" r="1" fill="{INK}"/>', 80 - 21 * k) for k, c in enumerate(GHOSTS))
    pac = mover(0, f'<circle r="10.500" fill="{INK}"/><g class="f" fill="{YELLOW}"><path class="u" d="M-9.500 .4A9.500 9.500 0 0 1 9.500 .4Z"/><path class="d" d="M-9.500-.4A9.500 9.500 0 0 0 9.500-.4Z"/></g>', 110)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img"><title>Pac-Man and four ghosts eating a GitHub contribution graph</title><style>{css}</style>'
            f'<defs><clipPath id="b"><rect x="8" y="8" width="{width-16}" height="{height-16}" rx="12"/></clipPath></defs><rect width="{width}" height="{height}" rx="18" fill="{INK}"/><rect x="8" y="8" width="{width-16}" height="{height-16}" rx="12" fill="none" stroke="#79AEFF" stroke-width="2.500"/>'
            f'<g clip-path="url(#b)"><g fill="#8A7D70">{"".join(food)}</g>{ghosts}{pac}</g></svg>')

if __name__ == "__main__":
    weeks = fetch(sys.argv[1])
    for name, w, width in (("pacman", weeks, 880), ("pacman-phone", weeks[-26:], 420)):
        with open(f"assets/{name}.svg", "w", encoding="utf8") as f:
            f.write(draw(w, width))
