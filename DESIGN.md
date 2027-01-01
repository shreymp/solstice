# Design

**Idea:** a paper chart on an instrument bench. One vertical time cursor runs through every trace, on every screen that has time in it. Whatever lies past it is unknown until you ask.

## Tokens (`app/css/app.css`)

| Role | Value | Rule |
|---|---|---|
| Paper, sheet, shade | `#f7f2e7`, `#fffdf7`, `#ede5d3` | Paper is the page. Sheet only for the decision panel and form fields. Shade means "hidden from you" |
| Ink, soft | `#1b2430`, `#565b62` | Ink for text, cursor and the one primary action |
| This circuit | `#b8500b` | Burnt orange, solid line. Never used for anything else on a chart |
| Neighbors | `#0f6a9c` | Blue, dashed where it can sit on top of orange |
| Sunlight | `#e0a100`, wash `#f3dca0` | Filled area when measured. **Dotted line when estimated** |
| Headings and big readings | Besley 600 to 700 | Proportional figures only. Its fixed-width zero draws too thin |
| Everything else | Public Sans | Fixed-width figures so numbers do not jump |

Type scale: 13, 16, 19, 24, 34, 46 px. Chart labels are never under 12 px.

## Rules

1. One primary button per screen. It is ink on paper, never colored.
2. Label lines directly. No legend box where a label fits.
3. No cards in grids. Sections are separated by rules and space. One bordered panel per screen at most: the decision.
4. No colored pass or fail badges. A finding is a sentence in the heading font.
5. A hidden value is hidden everywhere: chart, table, read-out, spoken text, export.
6. Axes do not move when values are revealed.
7. Motion only shows time moving. With reduced motion it jumps.
8. Every drag has a slider and arrow keys. Targets are 44 px.
9. Words are short and plain. Units are always printed.
