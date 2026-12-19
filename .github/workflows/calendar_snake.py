from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import os
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs and "data-level" in attrs:
            self.days[date.fromisoformat(attrs["data-date"])] = int(attrs["data-level"])


def make_route(cells):
    remaining = {point for point, (_, level) in cells.items() if level}
    route = [(0, 0)]
    eaten = {}
    while remaining:
        x, y = route[-1]
        target = min(remaining, key=lambda p: (abs(p[0]-x) + abs(p[1]-y), p))
        while (x, y) != target:
            if x != target[0]:
                x += 1 if target[0] > x else -1
            else:
                y += 1 if target[1] > y else -1
            route.append((x, y))
        eaten[target] = len(route) - 1
        remaining.remove(target)
    return route, eaten


def render(cells, route, eaten, palette, snake, filename):
    columns = max(x for x, _ in cells) + 1
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                     viewBox=f"-48 -8 {columns * 16 + 56} 128")
    ET.SubElement(svg, "title").text = "Atividade no calendário público do GitHub"
    trail = [(-3, 0), (-2, 0), (-1, 0)] + route + [route[-1]] * 6
    steps = len(trail) - 4
    timing = dict(dur=f"{max(8, steps * 0.13):.2f}s", repeatCount="indefinite")
    for (x, y), (day, level) in cells.items():
        rect = ET.SubElement(svg, "rect", x=str(x*16), y=str(y*16), width="12",
                             height="12", rx="2", fill=palette[level],
                             attrib={"data-date": str(day), "data-level": str(level)})
        if level:
            t = (eaten[x, y] + 1) / steps
            ET.SubElement(rect, "animate", attributeName="fill", calcMode="discrete",
                          values=f"{palette[level]};{palette[0]};{palette[0]}",
                          keyTimes=f"0;{t:.6f};1", **timing)
    for offset in range(4):
        part = ET.SubElement(svg, "rect", width="12", height="12", rx="4", fill=snake)
        positions = trail[offset:offset + steps + 1]
        ET.SubElement(part, "animateTransform", attributeName="transform", type="translate",
                      values=";".join(f"{16*x} {16*y}" for x, y in positions), **timing)
    ET.ElementTree(svg).write(filename, encoding="utf-8")


owner = os.environ["GITHUB_REPOSITORY_OWNER"]
request = Request(f"https://github.com/users/{owner}/contributions", headers={"User-Agent": "profile-calendar"})
calendar = Calendar()
with urlopen(request, timeout=30) as response:
    calendar.feed(response.read().decode())
days = sorted(calendar.days)
if len(days) < 350 or (days[-1] - days[0]).days + 1 != len(days):
    raise ValueError("Calendário público incompleto")
start = days[0] - timedelta(days=(days[0].weekday() + 1) % 7)
cells = {divmod((day-start).days, 7): (day, calendar.days[day]) for day in days}
route, eaten = make_route(cells)
Path("dist").mkdir(exist_ok=True)
render(cells, route, eaten, ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
       "#b7791f", "dist/github-snake.svg")
render(cells, route, eaten, ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
       "#f2c14e", "dist/github-snake-dark.svg")
print(f"{len(eaten)} dias ativos entre {days[0]} e {days[-1]}")
