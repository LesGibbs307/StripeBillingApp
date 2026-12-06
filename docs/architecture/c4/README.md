# RepRise — C4 diagrams

These diagrams follow the [C4 model](https://c4model.com/): each level zooms in one step, every diagram has its own key, and every level shows the people who use RepRise, what they do and why.

Contents: [Level 1](#level-1--system-context) · [Level 2](#level-2--containers) · [Level 3](#level-3--components) · [Level 4](#level-4--code)

## Level 1 — System Context

![System Context](01-L1-system-context.png)

## Level 2 — Containers

![Containers](02-L2-containers.png)

## Level 3 — Components

### Backend API components (overview)

![Backend API components (overview)](03-L3-0-backend-components.png)

### Auth component

![Auth component](04-L3-1-auth.png)

### Account component

![Account component](05-L3-2-account.png)

### Financial component

![Financial component](06-L3-3-financial.png)

### Coaching component

![Coaching component](07-L3-4-coaching.png)

### Email component

![Email component](08-L3-5-email.png)

### Audit Log component

![Audit Log component](09-L3-6-audit-log.png)

## Level 4 — Code

### Auth code design

![Auth code design](10-L4-1-auth.png)

### Account code design

![Account code design](11-L4-2-account.png)

### Financial code design

![Financial code design](12-L4-3-financial.png)

### Coaching code design — trainer matching and sessions

![Coaching code design — trainer matching and sessions](13-L4-4a-coaching-matching-sessions.png)

### Coaching code design — programs, nutrition plans and progress

![Coaching code design — programs, nutrition plans and progress](13-L4-4b-coaching-programs-nutrition.png)

### Coaching code design — check-ins

![Coaching code design — check-ins](13-L4-4c-coaching-check-ins.png)

### Email code design

![Email code design](14-L4-5-email.png)

### Audit Log code design

![Audit Log code design](15-L4-6-audit-log.png)

## Regenerating the images

The images are generated from the files in [`source/`](source/): Graphviz lays out each diagram and `c4render.py` draws the C4 shapes. Requirements: Python 3 with `cairosvg` and `Pillow`, Graphviz (`dot`), and the Lato and DejaVu Sans Mono fonts. Run `python3 build.py` from `source/` to rebuild every image, or `python3 build.py L4` to rebuild only the matching ones.
