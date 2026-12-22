"""Draws sequence.png: two simultaneous reviews for one request."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "Liberation Serif"
fig, ax = plt.subplots(figsize=(7.8, 4.2))
xs = {"A": 0.8, "B": 2.6, "api": 5.3, "db": 9.2}
names = {"A": "Browser tab A", "B": "Browser tab B", "api": "Reviews module", "db": "PostgreSQL"}
for key, x in xs.items():
    ax.text(x, 10.4, names[key], ha="center", va="center", fontsize=11,
            bbox=dict(boxstyle="square,pad=0.4", fc="#D9E2F3", ec="#808080"))
    ax.plot([x, x], [0.2, 10], color="#808080", lw=0.8, ls="--")
steps = [
    ("A", "api", "POST review", 9.3, "-"), ("B", "api", "POST review", 8.5, "-"),
    ("api", "db", "A: read request: owner, completed", 7.6, "-"),
    ("api", "db", "B: read request: owner, completed", 6.8, "-"),
    ("api", "db", "A: INSERT review", 5.9, "-"), ("api", "db", "B: INSERT review (waits for A)", 5.1, "-"),
    ("db", "api", "A: committed", 4.2, "--"), ("api", "A", "201 Created", 3.4, "--"),
    ("db", "api", "B: unique_violation", 2.5, "--"),
    ("api", "B", "409 review_already_exists", 1.6, "--"),
]
for start, end, text, y, style in steps:
    ax.annotate("", (xs[end], y), (xs[start], y),
                arrowprops=dict(arrowstyle="-|>", color="#444444", ls=style, lw=1, shrinkA=0, shrinkB=0))
    middle = 3.95 if {start, end} & {"A", "B"} else 7.25
    ax.text(middle, y + 0.12, text, ha="center", va="bottom", fontsize=10,
            bbox=dict(fc="white", ec="none", pad=0.6))
ax.set_xlim(0, 10); ax.set_ylim(0, 11); ax.axis("off")
fig.savefig("sequence.png", dpi=200, bbox_inches="tight", pad_inches=0.05)
