# Methodology: The Speed Safety Score

**Written for a non-technical reader** — a transport ministry official,
road safety policymaker, or Challenge reviewer who wants to understand
exactly how this tool reaches its conclusions, without needing to read
code.

---

## 1. The question we are answering

This Challenge asks a deceptively simple question: *is the speed limit on
this road the right speed limit?*

This is **not** the same as asking "are people speeding here." A road can
have a speed limit of 60 km/h, every single driver can obey it perfectly,
and the road can still be dangerous — for example, if that 60 km/h limit
runs directly past a primary school with no protected crossing.

Conversely, a road might technically have cars regularly travelling above
its posted limit, but if that road is a wide, well-engineered rural
highway with no pedestrians anywhere near it, that "speeding" is far less
dangerous than the school example above, and may even indicate the
*limit* — not the drivers — is set incorrectly low.

So instead of measuring compliance, we measure **appropriateness**.

---

## 2. The safety principle behind the score: "Safe System"

We anchor our model in the **Safe System approach** to road safety, which
is the methodology recommended by the World Health Organization, used in
the International Road Assessment Programme (iRAP) Star Rating system,
and referenced in ADB's own road safety work.

The core idea of Safe System is simple but powerful: **the human body can
only survive certain impact speeds, and those survivable speeds are
different depending on who is involved in the crash.**

| Type of collision | Widely cited survivable speed threshold |
|---|---|
| A vehicle strikes a pedestrian, cyclist, or motorbike rider | **~30 km/h** |
| A side-impact collision between two vehicles | **~50 km/h** |
| A head-on collision between two vehicles | **~70 km/h** |

These numbers come from decades of crash biomechanics research, not from
this Challenge or from our team — they are an internationally recognized
benchmark.

**The key insight our model uses:** the "right" speed limit for a road
isn't a single universal number. It depends entirely on *who is likely to
be on that road*. A rural highway with no foot traffic can safely
tolerate the head-on threshold of 70 km/h. A street outside a crowded
urban market, full of pedestrians and motorbikes, should realistically be
held to the pedestrian threshold of 30 km/h — even though both might be
classified as "arterial roads" on a map.

---

## 3. How we decide which threshold applies to each road

For every road segment, we calculate a **Vulnerable Road User (VRU)
Exposure Index**, a number from 0 (almost no pedestrians/cyclists/
motorbikes likely present) to 1 (very high presence of vulnerable road
users). It is built from four pieces of information:

- How densely populated the surrounding area is
- How close the segment is to the nearest school
- How close the segment is to the nearest market
- What share of the traffic mix is motorbikes/scooters (a group with
  much higher fatality risk per crash than car occupants)

If this exposure index is **high** (0.35 or above), we judge that
segment against the strictest, pedestrian-survivable threshold of
**30 km/h**. If it's **moderate** (0.15–0.35), we use the side-impact
threshold of **50 km/h**. If it's **low** (below 0.15), we use the more
permissive head-on threshold of **70 km/h**, since the road is unlikely
to have many pedestrians or cyclists at all.

This is the mechanism that lets the same model correctly treat a quiet
rural highway differently from a busy urban street, even if both have
similar pavement and lane width.

---

## 4. The four ingredients of the final score

The final Speed Safety Score (0–100, where higher means higher priority
for review) is built from four weighted ingredients:

### Ingredient 1 — Speed Alignment Gap (40% of the score)

This checks for two distinct problems at once:

- **Is the real, observed driving speed far above the posted limit?**
  If GPS data shows that most vehicles are travelling much faster than
  the sign says, this tells us drivers don't believe the limit reflects
  the road's true character. This is a common and well-documented
  phenomenon: speed limits that don't match a road's visual and physical
  design are routinely ignored, no matter how much they are enforced.

- **Is the posted limit (or actual driving speed) above the safe
  survivable threshold for the people who use this road?** This is the
  more safety-critical failure mode, since it means even a driver
  obeying the law could still cause a fatal or serious injury in a
  crash, simply because the limit itself was set too high for the
  context.

### Ingredient 2 — Vulnerable Road User Exposure (30% of the score)

The same VRU Exposure Index described above directly contributes to the
score, because high exposure to pedestrians/cyclists/motorbikes is itself
a risk factor, independent of the specific speed numbers — these are the
road users least protected in any crash.

### Ingredient 3 — Road Design Mismatch (20% of the score)

This flags situations where a road's *official classification* (e.g.
"local road," intended for low-speed local access) doesn't match how it
is *actually built and used* — for example, a "local road" with very
frequent intersections and side streets carrying highway-level traffic
volumes. This kind of mismatch often means the road's original design
intent has been overtaken by real-world growth, but the speed limit
hasn't been updated to reflect that.

### Ingredient 4 — Traffic Mix Risk (10% of the score)

This measures how much vehicle speeds vary on the same stretch of road.
A road where some vehicles travel at 30 km/h and others at 70 km/h on the
same stretch is inherently riskier than a road where everyone travels at
a similar speed — even if the *average* speed is identical in both cases.
This is a well-established traffic safety principle independent of the
average speed itself.

---

## 5. Why these specific weights (40/30/20/10)?

These weights reflect a judgment call, made explicit and easy to revise:

- We weight the **Speed Alignment Gap highest (40%)** because it is the
  factor most directly and immediately actionable by a transport
  ministry — it points straight at "this specific limit number should be
  reviewed."
- **Vulnerable Road User Exposure (30%)** is weighted second-highest
  because protecting the most vulnerable road users is the central
  ethical and policy goal of speed management, and the Challenge brief
  explicitly highlights this population.
- **Road Design Mismatch (20%)** captures a slower-moving, more
  structural problem (road classification vs. reality) that may need
  infrastructure investment rather than just a sign change.
- **Traffic Mix Risk (10%)** is weighted lowest because, while real, it
  is the least direct contributor to the *specific* question this
  Challenge poses (is the limit itself wrong).

**These weights are intentionally easy to change.** They are stored as
four plain numbers in `src/02_speed_safety_score.py`, in the function
`compute_safety_score()`. If ADB's technical reviewers believe a
different weighting better reflects regional priorities, the model can be
re-run with new weights in seconds, with no need to retrain anything.

---

## 6. How we validate the model (and what its limits are)

There is no pre-existing, universally agreed "correct" speed limit for
any given road — that is the entire reason this Challenge exists. So we
cannot validate this model the way you'd validate, say, a weather
forecast against actual weather.

**What we did instead:** our synthetic data generator
(`01_generate_synthetic_data.py`) secretly tags each road segment with
whether it was deliberately constructed to be "aligned," "limit too low,"
or "limit too high." This tag is **never shown to the scoring model** —
it is only used afterward, by `03_evaluate_model.py`, to check whether
the model's score successfully tells these groups apart.

**Result on our synthetic test set:** segments we built to be misaligned
score meaningfully higher on average than segments we built to be
well-aligned, and the model's top-priority output (highest 100 scores)
contains a higher concentration of misaligned segments than you'd expect
by random chance. Full numeric results are printed by running
`03_evaluate_model.py`.

**What this does and does not prove:**
- It **does** show the model's internal logic behaves sensibly and
  consistently with how we designed it to behave.
- It does **not** prove the model will perform this well on real,
  messier ADB data, which will include measurement noise, missing
  values, and country-specific complexities our synthetic generator
  cannot fully anticipate.

**Recommended next validation step, once real data is available:** have
local road safety engineers review the top 20–30 highest-scoring
segments from real data and confirm, from their own field knowledge,
whether these genuinely look like known problem locations. If there is a
significant mismatch, the four weights described above should be the
first thing adjusted, since they were chosen as reasonable starting
assumptions, not as values fitted to any real outcome data.

---

## 7. Reading the map: what each color and number means

On the interactive map (`outputs/speed_safety_map.html`):

- **Dot color** = risk category (dark red = Critical, orange = High,
  yellow = Medium, green = Low)
- **Dot size** = also reflects priority — bigger dots are higher priority
- **Clicking a dot** shows: the segment's posted limit, the real-world
  85th percentile driving speed, which Safe System threshold applies to
  that location, the final score, and a one-sentence plain-language
  explanation of the main reason that segment was flagged

The "one-sentence explanation" is automatically generated by identifying
which of the four ingredients (Speed Alignment, VRU Exposure, Design
Mismatch, Traffic Mix) contributed the most to that specific segment's
score, and phrasing that reason in plain language. This is what makes the
tool usable by a non-technical reviewer without needing to interpret raw
numbers.

---

## 8. Scaling to other countries

Every input to this model — posted speed limits, observed driving speeds,
population density, school/market distance, traffic composition, road
classification — is a type of data that exists in some form in virtually
every country, even if collected through different systems locally. The
Safe System survivable speed thresholds (30/50/70 km/h) are international
constants, not values specific to any one country's roads.

This means the same pipeline, with the same four-ingredient structure,
can be re-run on a different country's data simply by feeding in that
country's equivalent datasets in the same column format — no
country-specific assumptions are hard-coded into the scoring logic
itself.
