"""Draws schedule.png: the plan by course week."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "Liberation Serif"
ROWS = [
    ("Requirements, design, PoC, backend core", 1, 4, "#8EA9DB"),
    ("Browser core scenario (BL-02, 06, 14)", 5, 5, "#D9E2F3"),
    ("Catalogue and profile pages, reviews UI (BL-09, 10, 18)", 5, 6, "#D9E2F3"),
    ("Profile API, complaints (BL-05, 07, 19)", 6, 6, "#D9E2F3"),
    ("Moderation, deployment, privacy, layout (BL-20 to 23)", 7, 7, "#D9E2F3"),
    ("Load test and driver sessions (BL-25, 26)", 8, 8, "#D9E2F3"),
    ("Acceptance suite and fixes (BL-24)", 8, 9, "#D9E2F3"),
    ("Documentation and final package (BL-27)", 8, 10, "#D9E2F3"),
    ("Reserve, 12 hours", 5, 10, "white"),
]
MILESTONES = [(3, "checkpoint"), (4, "PA2"), (5, "Midterm"), (6, "PA3"), (8, "PA4"), (10, "Endterm")]

fig, ax = plt.subplots(figsize=(7.8, 3.5))
for i, (_, first, last, color) in enumerate(ROWS):
    ax.barh(i, last - first + 1, left=first - 0.5, height=0.55, color=color, edgecolor="#808080",
            ls="--" if color == "white" else "-")
ax.set_yticks(range(len(ROWS)), [row[0] for row in ROWS], fontsize=10)
ax.invert_yaxis()
ax.set_xticks(range(1, 11))
ax.set_xlim(0.5, 10.5)
ax.set_xlabel("Course week", fontsize=10)
for week, name in MILESTONES:
    ax.axvline(week + 0.5, color="#444444", lw=0.8, ls=":")
    ax.text(week + 0.45, -0.75, name, ha="right", fontsize=9)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
fig.savefig("schedule.png", dpi=200, bbox_inches="tight", pad_inches=0.05)
